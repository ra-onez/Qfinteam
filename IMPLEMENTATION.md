Implementation Strategy

Whale 
- Cancel all our other orders
- After we see a large amount of volume in the order book (indicating a whale)
- Indicator: volume is more that 1000
- Piggy back on that movement by trading in the same direction in the whale
- Trade full position untill the position limit of + or - 200
- How to neutralise position
    - After N timesteps where the short term rolling average transitions from being far (x away) away from 0 to close to 0 (y away), then sell settle position to 0, where y and x are tunable parameters.

Market Making
- If the order size is less than 21 do the following, otherwise cancel all orders for that timestamp and restart the next timestamp
- Ask x percent less than the market maker
- Bid x percent more than the market maker
- For example is the current higheset bid is 1000, bid 1001, if the current lowest ask is 1200, ask 1199.
- Every tick, have an order size of 10 for bids and 10 for asks
- Have a market making position limit of 50 units (in either bid or sell direction)

At the end neutralise your position on the second last tick, and then the final tick (19999 and 20000).

Make a toggle so that you can enable/disable each of the strategies such as market making and whale.

Make it very obvious where the tunable parameters are, and call them appropriate names.

Important Rules:
- Position limit must be within +- 200 always.
- You cannot place an order for anything with a size that could make you exceed your position limit.
- You must end on 0 position at 20,000 time stamps.

Implement the above strategy into your_algo.py
