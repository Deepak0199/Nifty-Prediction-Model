class MarketDataStore:
    def __init__(self):
        self.price_history = {}  # symbol: [{price, timestamp}]
        
    def add_price_tick(self, symbol, data):
        # Store price with timestamp
        
    def get_history(self, symbol, days=14):
        # Return historical prices for technical analysis
        
    def save_to_file(self):
        # Persist data to disk