from base import Exchange, Trade, Order, Product, Msg, Rest
from typing import List, Dict
import numpy as np

class PlayerAlgorithm:
    """
    Main trading algorithm class that implements the player's trading strategy.
    
    This class handles all trading decisions, order management, and market analysis
    for a single trading bot in the exchange simulation.
    """
    
    def __init__(self, products: List[Product]):
        """
        Initialize the trading algorithm with available products and basic configuration.
        
        Args:
            products: List of all tradeable products available in the current round
        """
        self.products = products        # A list of all tradeable products in the current round
        self.name = "PlayerAlgorithm"   # The name representing your bot in the trade logs  
        self.timestamp_num = 0          # Counter to track the number of timestamps completed
        self.bids = []
        self.asks = []
        self.order_book_data = []  # Store complete order book data for visualization
        
        # ==================== TUNABLE PARAMETERS ====================
        # Strategy toggles
        self.ENABLE_WHALE_STRATEGY = True
        self.ENABLE_MARKET_MAKING = False
        
        # Whale Strategy Parameters
        self.WHALE_VOLUME_THRESHOLD = 1000  # Volume threshold to detect whale activity
        self.WHALE_POSITION_LIMIT = 200     # Maximum position size for whale strategy
        self.WHALE_NEUTRALIZE_STEPS = 200    # N timesteps for position neutralization
        self.WHALE_FAR_THRESHOLD = 60       # x: distance from 0 to consider "far"
        self.WHALE_CLOSE_THRESHOLD = 30     # y: distance from 0 to consider "close"
        
        # Market Making Parameters
        self.MARKET_MAKING_ORDER_SIZE = 10  # Order size for bids and asks
        self.MARKET_MAKING_POSITION_LIMIT = 50  # Position limit for market making
        self.MARKET_MAKING_SPREAD_PERCENT = 0.1  # x% spread around market maker prices
        self.MARKET_MAKING_MAX_ORDER_SIZE = 21   # Maximum order size to continue market making
        
        # Position tracking
        self.current_position = 0  # Current position (positive = long, negative = short)
        self.active_orders = {}    # Track active orders by order_id
        self.position_history = [] # Track position over time for rolling average
        
        # Whale strategy state
        self.whale_detected = False
        self.whale_direction = None  # "buy" or "sell"
        self.whale_start_timestamp = None
        self.whale_neutralize_countdown = 0
        
        # Market making state
        self.market_making_active = True

    def send_messages(self, book: Dict[str, Dict[str, List[Rest]]]) -> List[Msg]:
        """
        Main trading logic method that analyzes the order book and generates trading decisions.
        
        This method is called on each trading cycle and should implement your core trading strategy.
        It analyzes the current market state and returns a list of messages to send to the exchange.
        
        Args:
            book: Complete order book structure organized as:
                  {ticker: {Bid: [resting_orders], Ask: [resting_orders]}}
                  - ticker: Product identifier (e.g., "UEC")
                  - Bid: List of resting buy orders (descending price order - highest bid first)
                  - Ask: List of resting sell orders (ascending price order - lowest ask first)
                  - resting_orders: List of Rest objects representing pending orders
        
        Returns:
            List[Msg]: List of messages to send to the exchange (orders, cancellations, etc.)
        """
        messages = []
        
        # Store order book data for analysis
        self._store_order_book_data(book)
        
        # Check if we're at the end of the simulation (neutralize position)
        if self.timestamp_num >= 19999:
            messages.extend(self._neutralize_position(book))
            self.timestamp_num += 1
            return messages
        
        # Calculate current market metrics
        total_volume, whale_volume = self._calculate_total_volume(book)
        mid_price = self._calculate_mid_price(book)
        
        # Update position history for rolling average
        self.position_history.append(self.current_position)
        if len(self.position_history) > self.WHALE_NEUTRALIZE_STEPS:
            self.position_history.pop(0)
        
        # Whale Strategy
        if self.ENABLE_WHALE_STRATEGY:
            whale_messages = self._execute_whale_strategy(book, total_volume, whale_volume, mid_price)
            messages.extend(whale_messages)
        
        # Market Making Strategy (only if whale strategy is not active)
        if self.ENABLE_MARKET_MAKING and not self.whale_detected:
            market_making_messages = self._execute_market_making_strategy(book)
            messages.extend(market_making_messages)
        
        self.timestamp_num += 1
        return messages

    def _calculate_total_volume(self, book: Dict[str, Dict[str, List[Rest]]]) -> int:
        """Calculate total volume in the order book."""
        total_volume = 0
        whale_volume = 0
        for ticker in book:
            for side in ['Bids', 'Asks']:
                for order in book[ticker][side]:
                    total_volume += order.size
                    # Track whale volume specifically
                    if order.bot_name == 'whale':
                        whale_volume += order.size
        return total_volume, whale_volume
    
    def _calculate_mid_price(self, book: Dict[str, Dict[str, List[Rest]]]) -> float:
        """Calculate mid price from best bid and ask."""
        best_bid = book["UEC"]["Bids"][0].price if book["UEC"]["Bids"] else None
        best_ask = book["UEC"]["Asks"][0].price if book["UEC"]["Asks"] else None
        
        if best_bid and best_ask:
            return (best_bid + best_ask) / 2
        elif best_bid:
            return best_bid
        elif best_ask:
            return best_ask
        else:
            return 1000  # Default mid price if no orders
    
    def _execute_whale_strategy(self, book: Dict[str, Dict[str, List[Rest]]], total_volume: int, whale_volume: int, mid_price: float) -> List[Msg]:
        """Execute the whale strategy."""
        messages = []
        
        # Check for whale detection - detect based on whale volume specifically
        if whale_volume > self.WHALE_VOLUME_THRESHOLD and not self.whale_detected:
            self.whale_detected = True
            self.whale_start_timestamp = self.timestamp_num
            
            # Determine whale direction based on whale orders specifically
            whale_bid_volume = sum(order.size for order in book["UEC"]["Bids"] if order.bot_name == 'whale')
            whale_ask_volume = sum(order.size for order in book["UEC"]["Asks"] if order.bot_name == 'whale')
            
            if whale_bid_volume > whale_ask_volume:
                self.whale_direction = "buy"
            else:
                self.whale_direction = "sell"
            
            # Print whale detection information
            print(f"🐋 WHALE DETECTED! Timestamp: {self.timestamp_num}, Whale Volume: {whale_volume}, Direction: {self.whale_direction}")
            print(f"   Whale Bid Volume: {whale_bid_volume}, Whale Ask Volume: {whale_ask_volume}, Threshold: {self.WHALE_VOLUME_THRESHOLD}")
            
            # Cancel all existing orders
            messages.extend(self._cancel_all_orders())
            
            # Place whale orders
            whale_messages = self._place_whale_orders(book, mid_price)
            messages.extend(whale_messages)
        
        # Check for position neutralization
        elif self.whale_detected:
            if self._should_neutralize_whale_position():
                messages.extend(self._neutralize_whale_position(book))
                self.whale_detected = False
                self.whale_direction = None
                self.whale_start_timestamp = None
                self.whale_neutralize_countdown = 0
            # Also reset whale detection if whale volume drops below threshold (allows detecting multiple whales)
            elif whale_volume < self.WHALE_VOLUME_THRESHOLD * 0.5:  # Reset when whale volume drops to 50% of threshold
                print(f"🔄 Whale volume dropped to {whale_volume}, resetting detection for new whales")
                self.whale_detected = False
                self.whale_direction = None
                self.whale_start_timestamp = None
                self.whale_neutralize_countdown = 0
        
        return messages
    
    def _should_neutralize_whale_position(self) -> bool:
        """Check if whale position should be neutralized based on rolling average."""
        if len(self.position_history) < self.WHALE_NEUTRALIZE_STEPS:
            return False
        
        # Calculate short-term rolling average
        recent_positions = self.position_history[-self.WHALE_NEUTRALIZE_STEPS:]
        rolling_avg = np.mean(recent_positions)
        
        # Check if position transitioned from far to close to 0
        if abs(rolling_avg) <= self.WHALE_CLOSE_THRESHOLD:
            # Check if it was previously far from 0
            earlier_positions = self.position_history[:-self.WHALE_NEUTRALIZE_STEPS]
            if earlier_positions and abs(np.mean(earlier_positions)) > self.WHALE_FAR_THRESHOLD:
                return True
        
        return False
    
    def _place_whale_orders(self, book: Dict[str, Dict[str, List[Rest]]], mid_price: float) -> List[Msg]:
        """Place orders for whale strategy."""
        messages = []
        
        if self.whale_direction == "buy":
            # Place aggressive buy orders - trade maximum position when whale detected
            max_buy_size = self.WHALE_POSITION_LIMIT - self.current_position
            if max_buy_size > 0:
                # Use the full available position size, not limited by MARKET_MAKING_ORDER_SIZE
                order_size = max_buy_size
                if order_size > 0:
                    # Place order slightly above best ask to be aggressive
                    best_ask = book["UEC"]["Asks"][0].price if book["UEC"]["Asks"] else mid_price + 1
                    price = round(best_ask + 0.1, 1)  # Ensure multiple of 0.1
                    order_msg = self.create_order("UEC", order_size, price, "Buy")
                    messages.append(order_msg)
                    print(f"   🚀 Placed MAX BUY order: {order_size} units at {price}")
        
        elif self.whale_direction == "sell":
            # Place aggressive sell orders - trade maximum position when whale detected
            max_sell_size = self.WHALE_POSITION_LIMIT + self.current_position
            if max_sell_size > 0:
                # Use the full available position size, not limited by MARKET_MAKING_ORDER_SIZE
                order_size = max_sell_size
                if order_size > 0:
                    # Place order slightly below best bid to be aggressive
                    best_bid = book["UEC"]["Bids"][0].price if book["UEC"]["Bids"] else mid_price - 1
                    price = round(best_bid - 0.1, 1)  # Ensure multiple of 0.1
                    order_msg = self.create_order("UEC", order_size, price, "Sell")
                    messages.append(order_msg)
                    print(f"   🚀 Placed MAX SELL order: {order_size} units at {price}")
        
        return messages
    
    def _execute_market_making_strategy(self, book: Dict[str, Dict[str, List[Rest]]]) -> List[Msg]:
        """Execute the market making strategy."""
        messages = []
        
        # Check if order sizes are acceptable for market making
        max_order_size = max(
            max((order.size for order in book["UEC"]["Bids"]), default=0),
            max((order.size for order in book["UEC"]["Asks"]), default=0)
        )
        
        if max_order_size >= self.MARKET_MAKING_MAX_ORDER_SIZE:
            # Cancel all orders and skip this timestamp
            messages.extend(self._cancel_all_orders())
            return messages
        
        # Cancel existing orders to replace with new ones
        messages.extend(self._cancel_all_orders())
        
        # Place market making orders
        market_making_orders = self._place_market_making_orders(book)
        messages.extend(market_making_orders)
        
        return messages
    
    def _place_market_making_orders(self, book: Dict[str, Dict[str, List[Rest]]]) -> List[Msg]:
        """Place market making orders."""
        messages = []
        
        best_bid = book["UEC"]["Bids"][0].price if book["UEC"]["Bids"] else 999
        best_ask = book["UEC"]["Asks"][0].price if book["UEC"]["Asks"] else 1001
        
        # Place bid order (slightly above best bid) - ensure we don't exceed position limit
        max_buy_size = self.MARKET_MAKING_POSITION_LIMIT - self.current_position
        if max_buy_size > 0:
            bid_price = round(best_bid + (best_bid * self.MARKET_MAKING_SPREAD_PERCENT / 100), 1)  # Ensure multiple of 0.1
            order_size = min(self.MARKET_MAKING_ORDER_SIZE, max_buy_size)
            if order_size > 0:
                bid_order = self.create_order("UEC", order_size, bid_price, "Buy")
                messages.append(bid_order)
        
        # Place ask order (slightly below best ask) - ensure we don't exceed position limit
        max_sell_size = self.MARKET_MAKING_POSITION_LIMIT + self.current_position
        if max_sell_size > 0:
            ask_price = round(best_ask - (best_ask * self.MARKET_MAKING_SPREAD_PERCENT / 100), 1)  # Ensure multiple of 0.1
            order_size = min(self.MARKET_MAKING_ORDER_SIZE, max_sell_size)
            if order_size > 0:
                ask_order = self.create_order("UEC", order_size, ask_price, "Sell")
                messages.append(ask_order)
        
        return messages
    
    def _cancel_all_orders(self) -> List[Msg]:
        """Cancel all active orders."""
        messages = []
        for order_id in list(self.active_orders.keys()):
            cancel_msg = self.remove_order(order_id)
            messages.append(cancel_msg)
            del self.active_orders[order_id]
        return messages
    
    def _neutralize_position(self, book: Dict[str, Dict[str, List[Rest]]]) -> List[Msg]:
        """Neutralize position at the end of simulation."""
        messages = []
        
        # Cancel all existing orders
        messages.extend(self._cancel_all_orders())
        
        # Place orders to neutralize position
        if self.current_position > 0:
            # We have a long position, need to sell
            neutralize_order = self.create_order("UEC", self.current_position, 999.0, "Sell")
            messages.append(neutralize_order)
        elif self.current_position < 0:
            # We have a short position, need to buy
            neutralize_order = self.create_order("UEC", abs(self.current_position), 1001.0, "Buy")
            messages.append(neutralize_order)
        
        return messages
    
    def _neutralize_whale_position(self, book: Dict[str, Dict[str, List[Rest]]]) -> List[Msg]:
        """Neutralize whale position when conditions are met."""
        messages = []
        
        # Cancel all existing orders
        messages.extend(self._cancel_all_orders())
        
        # Place orders to neutralize position
        if self.current_position > 0:
            # We have a long position, need to sell
            neutralize_order = self.create_order("UEC", self.current_position, 999.0, "Sell")
            messages.append(neutralize_order)
        elif self.current_position < 0:
            # We have a short position, need to buy
            neutralize_order = self.create_order("UEC", abs(self.current_position), 1001.0, "Buy")
            messages.append(neutralize_order)
        
        return messages

    def _store_order_book_data(self, book: Dict[str, Dict[str, List[Rest]]]) -> None:
        """Store order book data for analysis and visualization."""
        # Store bid and ask prices for visualization
        if book["UEC"]["Bids"]:
            order_bids_set = [order.price for order in book["UEC"]["Bids"]]
            self.bids.append(order_bids_set)
        else:
            self.bids.append([])

        if book["UEC"]["Asks"]:
            order_asks_set = [order.price for order in book["UEC"]["Asks"]]
            self.asks.append(order_asks_set)
        else:
            self.asks.append([])

        # Store complete order book data for visualization
        timestamp_data = {
            'timestamp': self.timestamp_num,
            'bids': [],
            'asks': []
        }
        
        # Store bid orders with full details
        if book["UEC"]["Bids"]:
            for rest_order in book["UEC"]["Bids"]:
                timestamp_data['bids'].append({
                    'price': rest_order.price,
                    'size': rest_order.size,
                    'order_id': rest_order.order_id,
                    'bot_name': rest_order.bot_name,
                    'ticker': rest_order.ticker,
                    'aggness': rest_order.aggness
                })
        
        # Store ask orders with full details
        if book["UEC"]["Asks"]:
            for rest_order in book["UEC"]["Asks"]:
                timestamp_data['asks'].append({
                    'price': rest_order.price,
                    'size': rest_order.size,
                    'order_id': rest_order.order_id,
                    'bot_name': rest_order.bot_name,
                    'ticker': rest_order.ticker,
                    'aggness': rest_order.aggness
                })
        
        self.order_book_data.append(timestamp_data)

    def create_order(self, ticker: str, size: int, price: float, direction: str) -> Msg:
        """
        Creates a new order message for the exchange.
        
        This helper method constructs an Order object with the specified parameters
        and wraps it in a Msg object for transmission to the exchange.
        
        Args:
            ticker: Product symbol to trade (e.g., "UEC", "AAPL")
            size: Number of units to trade (positive integer)
            price: Price per unit (float)
            direction: Trade direction - "Buy" or "Sell"
        
        Returns:
            Msg: Message object containing the order for the exchange
        
        Note:
            Automatically assigns a unique order ID and increments the internal counter
        """
        order_idx = self.idx
        new_order = Order(ticker=ticker, price=price, size=size, order_id=order_idx,
                          agg_dir=direction, bot_name=self.name)
        new_message = Msg("ORDER", new_order)
        
        # Track the order
        self.active_orders[order_idx] = {
            'ticker': ticker,
            'size': size,
            'price': price,
            'direction': direction
        }
        
        self.idx += 1
        return new_message

    def remove_order(self, order_idx):
        """
        Creates a message to cancel/remove an existing order.
        
        Args:
            order_idx: The unique ID of the order to cancel
        
        Returns:
            Msg: Message object requesting order cancellation
        """
        new_message = Msg("REMOVE", order_idx)
        return new_message

    def set_idx(self, idx: int) -> None:
        """
        Sets the starting order ID for the current trading session.
        
        Each order requires a unique integer ID to track it through the system.
        You are responsible for generating these IDs, ensuring they are unique
        and fall within the valid range provided by the exchange.
        
        Args:
            idx: Starting order ID for this trading session
        
        Note:
            - Valid ID range: [idx, idx + 999999]
            - Each order ID must be unique within this range
            - Recommended approach: start with `idx` and increment by 1 for each order
            - This function initializes `self.idx` to the starting ID for the session
        """
        self.idx = idx

    def process_trades(self, trades: List[Trade]) -> None:
        """
        Processes completed trades and updates internal state accordingly.
        
        This method is called after each bot turn with a list of all trades
        that occurred. Use this to:
        - Track your trading performance
        - Update position information
        - Analyze market activity
        - etc.
        
        Args:
            trades: List of Trade objects representing all completed trades in the most recent bot turn
        
        Note:
            - Bot names are anonymized except for your own
            - Order IDs are hidden except for your own
        """
        for trade in trades:
            # Check if this bot participated in the trade (either as aggressor or resting order)
            if trade.agg_bot == self.name or trade.rest_bot == self.name:
                # Update position based on trade
                if trade.agg_bot == self.name:
                    # We were the aggressor
                    if trade.agg_dir == "Buy":
                        self.current_position += trade.size
                    else:  # Sell
                        self.current_position -= trade.size
                else:
                    # We were the resting order
                    if trade.agg_dir == "Buy":
                        self.current_position -= trade.size
                    else:  # Sell
                        self.current_position += trade.size
                
                # Remove the order from active orders if it was fully filled
                if trade.agg_bot == self.name and trade.agg_order_id in self.active_orders:
                    del self.active_orders[trade.agg_order_id]
                if trade.rest_bot == self.name and trade.rest_order_id in self.active_orders:
                    del self.active_orders[trade.rest_order_id]
                
                print(f"Trade executed! Position: {self.current_position}")
