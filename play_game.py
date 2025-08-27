import platform
import sys
import os

original_sys_path = sys.path.copy()

current_dir = os.path.dirname(os.path.abspath(__file__))
os_name = platform.system()

if os_name == "Linux":
    sys.path.insert(0, os.path.join(current_dir, "bin/linux_version"))
    from bin.linux_version.game_setup import run_game
elif os_name == "Windows":
    sys.path.insert(0, os.path.join(current_dir, "bin/windows_version"))
    from bin.windows_version.game_setup import run_game
elif os_name == "Darwin":
    sys.path.insert(0, os.path.join(current_dir, "bin/mac_version"))
    from bin.mac_version.game_setup import run_game
else:
    raise ValueError("Unsupported OS")

from base import Product

print("Imports Completed")

sys.path = original_sys_path

# ======================Do Not Change Anything above here====================

# The following variables represent the values we will use when assessing your bot
# You may change them for testing purposes
#   (e.g. you may reduce num_timestamps when testing so that you can run simulations faster)
#   (e.g. you may set fine to 0 to see if your strategy is first profiable without position penalties)

from your_algo import PlayerAlgorithm
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.offline as pyo
import json

uec = Product("UEC", mpv=0.1, pos_limit=200, fine=20)

products = [uec]

player_bot = PlayerAlgorithm(products)
num_timestamps = 20000  # Full simulation - reduce to 100 for testing
your_pnl = run_game(player_bot, num_timestamps, products)

print(f"Final PnL: {your_pnl}")

# Get the collected data
bids = player_bot.bids
asks = player_bot.asks

# Convert list of lists to DataFrame with proper handling
# Find the maximum length of any bid or ask list
max_bid_length = max(len(bid_list) for bid_list in bids) if bids else 0
max_ask_length = max(len(ask_list) for ask_list in asks) if asks else 0

# Pad shorter lists with None to make them all the same length
padded_bids = []
for bid_list in bids:
    padded_bid_list = bid_list + [None] * (max_bid_length - len(bid_list))
    padded_bids.append(padded_bid_list)

padded_asks = []
for ask_list in asks:
    padded_ask_list = ask_list + [None] * (max_ask_length - len(ask_list))
    padded_asks.append(padded_ask_list)

# Create DataFrame with padded data
df = pd.DataFrame({
    "Bids": padded_bids,
    "Asks": padded_asks
})
df.to_csv("prices.csv", index=False)

# Create interactive visualization
def create_interactive_orderbook_visualization(order_book_data):
    """
    Creates an interactive Plotly visualization of the order book with mid-price chart
    and order book details accessible via hover and slider.
    """
    
    # Calculate mid-prices and detect other bots
    timestamps = []
    mid_prices = []
    best_bids = []
    best_asks = []
    best_bid_sizes = []
    best_ask_sizes = []
    spreads = []
    other_bots_present = []
    
    for data in order_book_data:
        timestamps.append(data['timestamp'])
        
        # Get best bid and ask
        best_bid = data['bids'][0]['price'] if data['bids'] else None
        best_ask = data['asks'][0]['price'] if data['asks'] else None
        best_bid_size = data['bids'][0]['size'] if data['bids'] else None
        best_ask_size = data['asks'][0]['size'] if data['asks'] else None
        
        best_bids.append(best_bid)
        best_asks.append(best_ask)
        best_bid_sizes.append(best_bid_size)
        best_ask_sizes.append(best_ask_size)
        
        # Check for bots other than market_maker
        all_bots = set()
        for bid in data['bids']:
            all_bots.add(bid['bot_name'])
        for ask in data['asks']:
            all_bots.add(ask['bot_name'])
        
        # Check if any bot other than market_maker is present
        has_other_bots = any(bot != 'market_maker' for bot in all_bots)
        other_bots_present.append(has_other_bots)
        
        # Calculate mid-price
        if best_bid is not None and best_ask is not None:
            mid_price = (best_bid + best_ask) / 2
            spread = best_ask - best_bid
        elif best_bid is not None:
            mid_price = best_bid
            spread = None
        elif best_ask is not None:
            mid_price = best_ask
            spread = None
        else:
            mid_price = None
            spread = None
            
        mid_prices.append(mid_price)
        spreads.append(f"{spread:.2f}" if spread is not None else "N/A")
    
    # Create the main figure
    fig = go.Figure()
    
    # Add mid-price line
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=mid_prices,
            customdata=spreads,
            mode='lines',
            name='Mid-Price',
            line=dict(color='blue', width=2),
            hovertemplate='<b>Mid-Price:</b> %{y:.2f}<br>' +
                         '<b>Spread:</b> %{customdata}<br>' +
                         '<extra></extra>'
        )
    )
    
    # Add best bid and ask lines
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=best_bids,
            customdata=best_bid_sizes,
            mode='lines',
            name='Best Bid',
            line=dict(color='green', width=1),
            hovertemplate='<b>Best Bid:</b> %{y:.2f}<br>' +
                         '<b>Size:</b> %{customdata}<br>' +
                         '<extra></extra>'
        )
    )
    
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=best_asks,
            customdata=best_ask_sizes,
            mode='lines',
            name='Best Ask',
            line=dict(color='red', width=1),
            hovertemplate='<b>Best Ask:</b> %{y:.2f}<br>' +
                         '<b>Size:</b> %{customdata}<br>' +
                         '<extra></extra>'
        )
    )
    
    # Add indicator for other bots presence
    # Create a trace that shows markers when other bots are present
    other_bots_timestamps = [timestamps[i] for i in range(len(timestamps)) if other_bots_present[i]]
    other_bots_prices = [mid_prices[i] for i in range(len(timestamps)) if other_bots_present[i]]
    
    # Get bot names for each timestamp where other bots are present
    other_bots_info = []
    for i in range(len(timestamps)):
        if other_bots_present[i]:
            all_bots = set()
            for bid in order_book_data[i]['bids']:
                all_bots.add(bid['bot_name'])
            for ask in order_book_data[i]['asks']:
                all_bots.add(ask['bot_name'])
            
            # Filter out market_maker
            other_bot_names = [bot for bot in all_bots if bot != 'market_maker']
            other_bots_info.append(', '.join(other_bot_names))
    
    if other_bots_timestamps:  # Only add trace if there are other bots
        fig.add_trace(
            go.Scatter(
                x=other_bots_timestamps,
                y=other_bots_prices,
                customdata=other_bots_info,
                mode='markers',
                name='Other Bots Present',
                marker=dict(
                    symbol='diamond',
                    size=8,
                    color='orange',
                    line=dict(color='darkorange', width=2)
                ),
                hovertemplate='<b>Other Bots Active</b><br>' +
                             '<b>Mid-Price:</b> %{y:.2f}<br>' +
                             '<b>Bots:</b> %{customdata}<br>' +
                             '<extra></extra>'
            )
        )
    
    # Update layout
    fig.update_layout(
        title='Interactive Order Book Visualization',
        xaxis_title='Timestamp',
        yaxis_title='Price',
        height=800,
        hovermode='x unified',
        showlegend=True
    )
    

    
    # Add custom JavaScript for detailed order book information
    custom_js = """
    <script>
    function showOrderBookDetails(timestamp) {
        // This would be implemented with the actual order book data
        console.log('Showing order book for timestamp:', timestamp);
    }
    </script>
    """
    
    # Save as HTML with embedded data
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Interactive Order Book Visualization</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .controls {{ margin-bottom: 20px; }}
            .info {{ background-color: #f0f0f0; padding: 10px; border-radius: 5px; margin-bottom: 20px; }}
        </style>
    </head>
    <body>
        <h1>Interactive Order Book Visualization</h1>
        <div id="chart"></div>
        
        <!-- Timestamp Slider -->
        <div style="margin: 20px 0; padding: 15px; background-color: #f8f9fa; border-radius: 5px;">
            <label for="timestampSlider" style="font-weight: bold; display: block; margin-bottom: 10px;">
                Navigate Timestamps: <span id="currentTimestamp">0</span> / <span id="totalTimestamps">0</span>
            </label>
            <input type="range" id="timestampSlider" min="0" value="0" style="width: 100%; height: 20px;">
            <div style="margin-top: 10px; font-size: 12px; color: #666;">
                <span>Start: 0</span>
                <span style="float: right;">End: <span id="maxTimestamp">0</span></span>
            </div>
        </div>
        
        <div id="orderbook-details" style="margin-top: 20px; padding: 15px; border: 2px solid #007bff; border-radius: 5px; background-color: #f8f9fa;">
            <h3>Order Book Details - Timestamp: <span id="orderbook-timestamp">0</span></h3>
            <div id="orderbook-content">
                <p style="color: #666; font-style: italic;">Click on the chart or use the slider above to view order book details</p>
            </div>
        </div>
        
        <!-- Analysis Dashboard -->
        <div id="analysis-dashboard" style="margin-top: 30px; padding: 20px; border: 2px solid #28a745; border-radius: 8px; background-color: #f8fff9;">
            <h2 style="color: #28a745; margin-bottom: 20px;">Analysis Dashboard</h2>
            
            <!-- Aggressive Trades Section -->
            <div id="aggressive-trades-section" style="margin-bottom: 30px;">
                <h3 style="color: #495057; margin-bottom: 15px;">Most Aggressive Trades by Bot</h3>
                <div id="aggressive-trades-content">
                    <p style="color: #666; font-style: italic;">Loading aggressive trades analysis...</p>
                </div>
            </div>
            
            <!-- Future Analytics Sections -->
            <div style="border-top: 1px solid #dee2e6; padding-top: 20px;">
                <h3 style="color: #495057; margin-bottom: 15px;">Future Analytics</h3>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 15px;">
                    <div style="padding: 15px; background-color: #e9ecef; border-radius: 5px; border-left: 4px solid #007bff;">
                        <h4 style="margin: 0 0 10px 0; color: #007bff;">Volume Analysis</h4>
                        <p style="margin: 0; color: #666; font-size: 14px;">Coming soon: Trading volume patterns and analysis</p>
                    </div>
                    <div style="padding: 15px; background-color: #e9ecef; border-radius: 5px; border-left: 4px solid #dc3545;">
                        <h4 style="margin: 0 0 10px 0; color: #dc3545;">Price Impact</h4>
                        <p style="margin: 0; color: #666; font-size: 14px;">Coming soon: Price impact of trades and orders</p>
                    </div>
                    <div style="padding: 15px; background-color: #e9ecef; border-radius: 5px; border-left: 4px solid #ffc107;">
                        <h4 style="margin: 0 0 10px 0; color: #ffc107;">Market Efficiency</h4>
                        <p style="margin: 0; color: #666; font-size: 14px;">Coming soon: Market efficiency metrics and analysis</p>
                    </div>
                    <div style="padding: 15px; background-color: #e9ecef; border-radius: 5px; border-left: 4px solid #17a2b8;">
                        <h4 style="margin: 0 0 10px 0; color: #17a2b8;">Bot Performance</h4>
                        <p style="margin: 0; color: #666; font-size: 14px;">Coming soon: Individual bot performance comparison</p>
                    </div>
                </div>
            </div>
        </div>
        {custom_js}
        <script>
            var orderBookData = {json.dumps(order_book_data)};
            var currentTimestamp = 0;
            var maxTimestamp = orderBookData.length - 1;
            
            // Initialize slider
            document.getElementById('timestampSlider').max = maxTimestamp;
            document.getElementById('totalTimestamps').textContent = orderBookData.length;
            document.getElementById('maxTimestamp').textContent = maxTimestamp;
            
            // Plotly chart will be rendered here
            var data = {fig.to_json()};
            Plotly.newPlot('chart', data.data, data.layout, data.config);
            
            // Add click handler for detailed order book view
            document.getElementById('chart').on('plotly_click', function(data) {{
                var timestamp = data.points[0].x;
                updateSliderToTimestamp(timestamp);
                showDetailedOrderBook(timestamp);
            }});
            
            // Add slider event listener
            document.getElementById('timestampSlider').addEventListener('input', function() {{
                var timestamp = parseInt(this.value);
                currentTimestamp = timestamp;
                document.getElementById('currentTimestamp').textContent = timestamp;
                showDetailedOrderBook(timestamp);
            }});
            
            function updateSliderToTimestamp(timestamp) {{
                document.getElementById('timestampSlider').value = timestamp;
                document.getElementById('currentTimestamp').textContent = timestamp;
                currentTimestamp = timestamp;
            }}
            
            function showDetailedOrderBook(timestamp) {{
                var details = orderBookData[timestamp];
                if (!details) return;
                
                // Update timestamp display
                document.getElementById('orderbook-timestamp').textContent = timestamp;
                
                var html = '<div style="display: flex; gap: 20px;">';
                
                // Bids table
                html += '<div style="flex: 1;"><h5 style="color: #28a745;">Bids</h5><table border="1" style="width: 100%; border-collapse: collapse; background-color: white;">';
                html += '<tr style="background-color: #f8f9fa;"><th>Price</th><th>Size</th><th>Bot</th></tr>';
                if (details.bids.length > 0) {{
                    details.bids.forEach(function(bid) {{
                        html += '<tr><td>' + bid.price.toFixed(2) + '</td><td>' + bid.size + '</td><td>' + bid.bot_name + '</td></tr>';
                    }});
                }} else {{
                    html += '<tr><td colspan="3" style="text-align: center; color: #666;">No bids</td></tr>';
                }}
                html += '</table></div>';
                
                // Asks table
                html += '<div style="flex: 1;"><h5 style="color: #dc3545;">Asks</h5><table border="1" style="width: 100%; border-collapse: collapse; background-color: white;">';
                html += '<tr style="background-color: #f8f9fa;"><th>Price</th><th>Size</th><th>Bot</th></tr>';
                if (details.asks.length > 0) {{
                    details.asks.forEach(function(ask) {{
                        html += '<tr><td>' + ask.price.toFixed(2) + '</td><td>' + ask.size + '</td><td>' + ask.bot_name + '</td></tr>';
                    }});
                }} else {{
                    html += '<tr><td colspan="3" style="text-align: center; color: #666;">No asks</td></tr>';
                }}
                html += '</table></div>';
                
                html += '</div>';
                
                // Add summary information
                if (details.bids.length > 0 && details.asks.length > 0) {{
                    var bestBid = details.bids[0].price;
                    var bestAsk = details.asks[0].price;
                    var midPrice = (bestBid + bestAsk) / 2;
                    var spread = bestAsk - bestBid;
                    
                    html += '<div style="margin-top: 20px; padding: 15px; background-color: #e9ecef; border-radius: 5px;">';
                    html += '<h5>Market Summary</h5>';
                    html += '<div style="display: flex; gap: 40px; font-size: 14px;">';
                    html += '<div><strong>Best Bid:</strong> ' + bestBid.toFixed(2) + '</div>';
                    html += '<div><strong>Best Ask:</strong> ' + bestAsk.toFixed(2) + '</div>';
                    html += '<div><strong>Mid-Price:</strong> ' + midPrice.toFixed(2) + '</div>';
                    html += '<div><strong>Spread:</strong> ' + spread.toFixed(2) + '</div>';
                    html += '</div></div>';
                }}
                
                document.getElementById('orderbook-content').innerHTML = html;
            }}
            
            // Initialize with first timestamp
            showDetailedOrderBook(0);
            
            // Initialize analysis dashboard
            initializeAnalysisDashboard();
            
            function initializeAnalysisDashboard() {{
                analyzeAggressiveTrades();
            }}
            
            function analyzeAggressiveTrades() {{
                // Collect all orders from all timestamps
                var allOrders = [];
                var botStats = {{}};
                
                // Process all order book data
                orderBookData.forEach(function(timestampData, timestampIndex) {{
                    // Process bids
                    timestampData.bids.forEach(function(bid) {{
                        allOrders.push({{
                            timestamp: timestampIndex,
                            bot: bid.bot_name,
                            price: bid.price,
                            size: bid.size,
                            type: 'bid',
                            aggressiveness: bid.aggness
                        }});
                    }});
                    
                    // Process asks
                    timestampData.asks.forEach(function(ask) {{
                        allOrders.push({{
                            timestamp: timestampIndex,
                            bot: ask.bot_name,
                            price: ask.price,
                            size: ask.size,
                            type: 'ask',
                            aggressiveness: ask.aggness
                        }});
                    }});
                }});
                
                // Group orders by bot and find most aggressive trades
                allOrders.forEach(function(order) {{
                    if (!botStats[order.bot]) {{
                        botStats[order.bot] = {{
                            name: order.bot,
                            orders: [],
                            maxAggressiveness: 0,
                            mostAggressiveOrder: null
                        }};
                    }}
                    
                    botStats[order.bot].orders.push(order);
                    
                    // Track most aggressive order (highest absolute aggressiveness)
                    var absAggressiveness = Math.abs(order.aggressiveness);
                    if (absAggressiveness > botStats[order.bot].maxAggressiveness) {{
                        botStats[order.bot].maxAggressiveness = absAggressiveness;
                        botStats[order.bot].mostAggressiveOrder = order;
                    }}
                }});
                
                // Generate HTML for aggressive trades analysis
                var html = '';
                
                // Sort bots by their most aggressive trade
                var sortedBots = Object.values(botStats).sort(function(a, b) {{
                    return b.maxAggressiveness - a.maxAggressiveness;
                }});
                
                if (sortedBots.length > 0) {{
                    html += '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 15px;">';
                    
                    sortedBots.forEach(function(bot) {{
                        if (bot.mostAggressiveOrder) {{
                            var order = bot.mostAggressiveOrder;
                            var aggressivenessColor = order.aggressiveness > 0 ? '#28a745' : '#dc3545';
                            var orderType = order.type === 'bid' ? 'BUY' : 'SELL';
                            var orderTypeColor = order.type === 'bid' ? '#28a745' : '#dc3545';
                            
                            html += '<div style="padding: 15px; background-color: white; border-radius: 8px; border: 2px solid ' + aggressivenessColor + '; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">';
                            html += '<h4 style="margin: 0 0 10px 0; color: #495057;">';
                            html += bot.name;
                            html += '</h4>';
                            
                            html += '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; font-size: 14px;">';
                            html += '<div><strong>Order Type:</strong> <span style="color: ' + orderTypeColor + '; font-weight: bold;">' + orderType + '</span></div>';
                            html += '<div><strong>Price:</strong> ' + order.price.toFixed(2) + '</div>';
                            html += '<div><strong>Size:</strong> ' + order.size + '</div>';
                            html += '<div><strong>Timestamp:</strong> ' + order.timestamp + '</div>';
                            html += '</div>';
                            
                            html += '<div style="margin-top: 10px; padding: 8px; background-color: #f8f9fa; border-radius: 4px;">';
                            html += '<strong>Aggressiveness Score:</strong> <span style="color: ' + aggressivenessColor + '; font-weight: bold;">' + order.aggressiveness.toFixed(2) + '</span>';
                            html += '</div>';
                            
                            html += '<div style="margin-top: 8px; font-size: 12px; color: #666;">';
                            html += 'Total Orders: ' + bot.orders.length;
                            html += '</div>';
                            
                            html += '</div>';
                        }}
                    }});
                    
                    html += '</div>';
                }} else {{
                    html = '<p style="color: #666; font-style: italic;">No aggressive trades found in the data.</p>';
                }}
                
                document.getElementById('aggressive-trades-content').innerHTML = html;
            }}
        </script>
        
        <!-- Instructions Section -->
        <div class="info" style="margin-top: 30px; padding: 15px; background-color: #f0f0f0; border-radius: 5px;">
            <h3>Instructions:</h3>
            <ul>
                <li>Hover over the chart to see detailed price information</li>
                <li>Orange diamond markers indicate when other trading bots (not market_maker) are active</li>
                <li>Click on any point to see the complete order book at that timestamp</li>
                <li>Use the slider below to navigate through all timestamps</li>
                <li>Click and drag to zoom into specific time periods</li>
                <li>Double-click to reset the view</li>
            </ul>
        </div>
    </body>
    </html>
    """
    
    # Save the interactive HTML file
    with open('interactive_orderbook.html', 'w') as f:
        f.write(html_content)
    
    print("Interactive order book visualization saved as 'interactive_orderbook.html'")
    print("Open this file in your web browser to view the interactive chart")
    
    return fig

# Create the interactive visualization
order_book_data = player_bot.order_book_data
fig = create_interactive_orderbook_visualization(order_book_data)



print(f"Data collection complete:")
print(f"- Total timestamps: {len(bids)}")
print(f"- Order book data points: {len(player_bot.order_book_data)}")
print(f"- Interactive visualization created successfully!")


