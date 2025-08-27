# Interactive Order Book Visualization

This project now includes an interactive order book visualization that allows you to view the mid-price over time and explore detailed order book information at each timestamp.

## Features

### 📊 Interactive Chart
- **Mid-Price Line**: Blue line showing the mid-price (average of best bid and ask) over time
- **Best Bid/Ask Lines**: Green and red lines showing the best bid and ask prices
- **Order Book Levels**: Multiple levels of bids and asks displayed in the lower subplot
- **Hover Information**: Detailed price information when hovering over the chart

### 🎛️ Interactive Controls
- **Slider**: Control the number of order book levels displayed (1-10 levels)
- **Zoom**: Click and drag to zoom into specific time periods
- **Pan**: Click and drag to pan around the chart
- **Reset**: Double-click to reset the view

### 📋 Order Book Details
- **Click to View**: Click on any point in the chart to see the complete order book at that timestamp
- **Detailed Tables**: View all bids and asks with price, size, and bot information
- **Real-time Updates**: Order book details update based on your selection

## How to Use

### 1. Run the Simulation
```bash
python play_game.py
```

This will:
- Run the trading simulation with your algorithm
- Collect complete order book data at each timestamp
- Generate an interactive HTML visualization

### 2. View the Visualization
After the simulation completes, open the generated file:
```bash
open interactive_orderbook.html
```

Or simply double-click the `interactive_orderbook.html` file in your file explorer.

### 3. Test the Visualization (Optional)
To test the visualization without running the full simulation:
```bash
python test_visualization.py
```

This creates a test visualization with sample data.

## File Structure

- `play_game.py`: Main simulation runner with visualization generation
- `your_algo.py`: Your trading algorithm with enhanced data collection
- `interactive_orderbook.html`: Generated interactive visualization
- `test_visualization.py`: Test script for visualization functionality
- `requirements.txt`: Updated with Plotly dependency

## Data Collection

The visualization collects the following data at each timestamp:
- **Bid Orders**: Price, size, order ID, bot name, ticker, aggressiveness
- **Ask Orders**: Price, size, order ID, bot name, ticker, aggressiveness
- **Mid-Price**: Calculated as (best_bid + best_ask) / 2

## Customization

### Adjusting the Number of Timestamps
In `play_game.py`, modify:
```python
num_timestamps = 20000  # Change this value as needed
```

### Modifying the Visualization
The visualization function `create_interactive_orderbook_visualization()` in `play_game.py` can be customized to:
- Change colors and styling
- Add additional metrics
- Modify the layout
- Add more interactive features

## Requirements

Make sure you have the required dependencies:
```bash
pip install -r requirements.txt
```

The key new dependency is:
- `plotly>=5.0.0`: For interactive visualizations

## Troubleshooting

### Large Data Files
If the simulation generates very large data files:
1. Reduce `num_timestamps` for testing
2. The visualization automatically handles large datasets
3. Consider adding data sampling for very long simulations

### Browser Compatibility
The visualization works best in modern browsers:
- Chrome (recommended)
- Firefox
- Safari
- Edge

### Performance
For very large datasets (20,000+ timestamps):
- The HTML file may be large (several MB)
- Loading may take a few seconds
- Consider reducing the number of levels displayed

## Example Output

The visualization will show:
1. **Top Chart**: Mid-price, best bid, and best ask over time
2. **Bottom Chart**: Multiple order book levels
3. **Interactive Elements**: Slider, hover tooltips, click-to-view details
4. **Order Book Tables**: Detailed bid/ask information when clicking on the chart

This provides a comprehensive view of market dynamics and your trading algorithm's performance!
