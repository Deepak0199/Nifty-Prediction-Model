class ContinuousDataCollector:
    def __init__(self, kite_api, data_store):
        self.api = kite_api
        self.store = data_store
        
    def collect_market_data(self):
        # Fetch stocks + indices
        # Store in time-series format
        # Handle API errors gracefully
        
    def start_background_collection(self):
        # Run every 30 seconds in background