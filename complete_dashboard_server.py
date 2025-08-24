#!/usr/bin/env python3

import os
import sys
import json
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

try:
    from flask import Flask, render_template, jsonify, request, send_from_directory
    from flask_socketio import SocketIO, emit
    from flask_cors import CORS
    from kiteconnect import KiteConnect
    import pandas as pd
    import numpy as np
    from config import API_KEY, API_SECRET, ACCESS_TOKEN
except ImportError as e:
    print(f"❌ Missing dependencies: {e}")
    print("📦 Install: pip install kiteconnect flask flask-socketio flask-cors pandas numpy")
    sys.exit(1)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('complete_dashboard.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CompleteTradingDashboard:
    """Complete Trading Dashboard with ALL features"""
    
    def __init__(self):
        logger.info("🚀 INITIALIZING COMPLETE TRADING DASHBOARD")
        
        # Flask setup
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'complete_trading_dashboard_2024'
        
        # CORS and SocketIO
        CORS(self.app)
        try:
            self.socketio = SocketIO(self.app, cors_allowed_origins="*")
            self.websocket_available = True
        except Exception as e:
            logger.warning(f"WebSocket disabled: {e}")
            self.websocket_available = False
        
        # Initialize core components
        self.is_authenticated = False
        self.kite = None
        self.user_info = {}
        self.instruments_cache = []
        self.watchlist = set()
        
        # Demo data
        self.demo_stocks = [
            {'symbol': 'RELIANCE', 'name': 'Reliance Industries Limited', 'exchange': 'NSE'},
            {'symbol': 'TCS', 'name': 'Tata Consultancy Services Limited', 'exchange': 'NSE'},
            {'symbol': 'INFY', 'name': 'Infosys Limited', 'exchange': 'NSE'},
            {'symbol': 'HDFCBANK', 'name': 'HDFC Bank Limited', 'exchange': 'NSE'},
            {'symbol': 'ICICIBANK', 'name': 'ICICI Bank Limited', 'exchange': 'NSE'},
            {'symbol': 'KOTAKBANK', 'name': 'Kotak Mahindra Bank Limited', 'exchange': 'NSE'},
            {'symbol': 'WIPRO', 'name': 'Wipro Limited', 'exchange': 'NSE'},
            {'symbol': 'BHARTIARTL', 'name': 'Bharti Airtel Limited', 'exchange': 'NSE'},
            {'symbol': 'ITC', 'name': 'ITC Limited', 'exchange': 'NSE'},
            {'symbol': 'SBIN', 'name': 'State Bank of India', 'exchange': 'NSE'},
            {'symbol': 'LT', 'name': 'Larsen & Toubro Limited', 'exchange': 'NSE'},
            {'symbol': 'ASIANPAINT', 'name': 'Asian Paints Limited', 'exchange': 'NSE'},
            {'symbol': 'MARUTI', 'name': 'Maruti Suzuki India Limited', 'exchange': 'NSE'},
            {'symbol': 'HINDUNILVR', 'name': 'Hindustan Unilever Limited', 'exchange': 'NSE'},
            {'symbol': 'BAJFINANCE', 'name': 'Bajaj Finance Limited', 'exchange': 'NSE'}
        ]
        
        self._initialize_kite()
        self._load_instruments()
        self._setup_routes()
        
        if self.websocket_available:
            self._setup_websocket_handlers()
        
        logger.info("✅ Complete Trading Dashboard initialized")
    
    def _initialize_kite(self):
        """Initialize Kite Connect"""
        try:
            self.kite = KiteConnect(api_key=API_KEY)
            
            if ACCESS_TOKEN:
                self.kite.set_access_token(ACCESS_TOKEN)
                profile = self.kite.profile()
                self.user_info = profile
                self.is_authenticated = True
                logger.info(f"✅ Authenticated as {profile.get('user_name', 'Unknown')}")
            else:
                logger.info("🎭 Demo mode - no ACCESS_TOKEN")
                
        except Exception as e:
            logger.error(f"❌ Kite Connect error: {e}")
            self.is_authenticated = False
    
    def _load_instruments(self):
        """Load instruments for search"""
        try:
            if self.is_authenticated:
                logger.info("📊 Loading instruments from Kite API...")
                nse_instruments = self.kite.instruments("NSE")
                bse_instruments = self.kite.instruments("BSE")
                self.instruments_cache = nse_instruments + bse_instruments
                logger.info(f"✅ Loaded {len(self.instruments_cache)} instruments")
            else:
                logger.info("🎭 Using demo instruments")
                self.instruments_cache = self.demo_stocks
        except Exception as e:
            logger.error(f"❌ Error loading instruments: {e}")
            self.instruments_cache = self.demo_stocks
    
    def _setup_routes(self):
        """Setup all Flask routes"""
        
        @self.app.route('/')
        def dashboard():
            """Serve the main dashboard"""
            return send_from_directory('.', 'trading_dashboard.html')
        
        @self.app.route('/api/health')
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'authenticated': self.is_authenticated,
                'instruments_loaded': len(self.instruments_cache),
                'watchlist_size': len(self.watchlist)
            })
        
        @self.app.route('/api/status')
        def get_status():
            """System status"""
            return jsonify({
                'status': 'active',
                'mode': 'LIVE' if self.is_authenticated else 'DEMO',
                'authenticated': self.is_authenticated,
                'user': self.user_info.get('user_name', 'Demo User') if self.is_authenticated else 'Demo User',
                'features': ['Market Indices', 'Stock Search', 'Watchlist', 'Technical Signals'],
                'timestamp': datetime.now().isoformat()
            })
        
        @self.app.route('/api/search-stocks')
        def search_stocks():
            """Search stocks endpoint"""
            query = request.args.get('q', '').strip().upper()
            
            if len(query) < 2:
                return jsonify({
                    'status': 'error',
                    'message': 'Query too short',
                    'data': []
                })
            
            try:
                results = []
                
                # Search through instruments
                for instrument in self.instruments_cache:
                    symbol = instrument.get('tradingsymbol', '') or instrument.get('symbol', '')
                    name = instrument.get('name', '')
                    exchange = instrument.get('exchange', 'NSE')
                    
                    if (query in symbol.upper() or 
                        query in name.upper()):
                        results.append({
                            'symbol': symbol,
                            'name': name,
                            'exchange': exchange,
                            'instrument_type': instrument.get('instrument_type', 'EQ')
                        })
                
                # Limit results
                results = results[:20]
                
                logger.info(f"🔍 Search '{query}' found {len(results)} results")
                
                return jsonify({
                    'status': 'success',
                    'data': results,
                    'count': len(results),
                    'query': query
                })
                
            except Exception as e:
                logger.error(f"❌ Search error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Search failed: {str(e)}',
                    'data': []
                }), 500
        
        @self.app.route('/api/watchlist/add', methods=['POST'])
        def add_to_watchlist():
            """Add stock to watchlist"""
            try:
                data = request.get_json()
                symbol = data.get('symbol', '').upper()
                exchange = data.get('exchange', 'NSE').upper()
                
                if not symbol:
                    return jsonify({
                        'status': 'error',
                        'message': 'Symbol is required'
                    }), 400
                
                # Add to watchlist
                watchlist_key = f"{exchange}:{symbol}"
                self.watchlist.add(watchlist_key)
                
                logger.info(f"➕ Added {watchlist_key} to watchlist")
                
                return jsonify({
                    'status': 'success',
                    'message': f'Added {symbol} to watchlist',
                    'watchlist_size': len(self.watchlist)
                })
                
            except Exception as e:
                logger.error(f"❌ Watchlist add error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Failed to add to watchlist: {str(e)}'
                }), 500
        
        @self.app.route('/api/watchlist')
        def get_watchlist():
            """Get current watchlist"""
            return jsonify({
                'status': 'success',
                'data': list(self.watchlist),
                'count': len(self.watchlist)
            })
        
        @self.app.route('/api/indices')
        def get_indices():
            """Get market indices"""
            try:
                indices_data = []
                
                if self.is_authenticated:
                    try:
                        # Try to get real indices data
                        indices_symbols = ['NSE:NIFTY 50', 'NSE:NIFTY BANK', 'NSE:NIFTY IT', 'BSE:SENSEX']
                        quotes = self.kite.quote(indices_symbols)
                        
                        index_mappings = {
                            'NSE:NIFTY 50': {'name': 'NIFTY 50', 'display_name': 'NIFTY 50', 'sector': 'Broad Market'},
                            'NSE:NIFTY BANK': {'name': 'NIFTY BANK', 'display_name': 'BANK NIFTY', 'sector': 'Banking'},
                            'NSE:NIFTY IT': {'name': 'NIFTY IT', 'display_name': 'NIFTY IT', 'sector': 'Technology'},
                            'BSE:SENSEX': {'name': 'SENSEX', 'display_name': 'SENSEX', 'sector': 'Broad Market'}
                        }
                        
                        for symbol_key, quote in quotes.items():
                            if quote:
                                mapping = index_mappings.get(symbol_key, {})
                                last_price = float(quote.get('last_price', 0))
                                ohlc = quote.get('ohlc', {})
                                previous_close = float(ohlc.get('close', last_price))
                                
                                change = last_price - previous_close if previous_close > 0 else 0
                                change_percent = (change / previous_close * 100) if previous_close > 0 else 0
                                
                                indices_data.append({
                                    'name': mapping.get('name', symbol_key),
                                    'display_name': mapping.get('display_name', symbol_key),
                                    'sector': mapping.get('sector', 'Market'),
                                    'last_price': last_price,
                                    'value': last_price,
                                    'change': round(change, 2),
                                    'change_percent': round(change_percent, 2),
                                    'volume': quote.get('volume', 0),
                                    'last_update': datetime.now().isoformat(),
                                    'market_status': 'LIVE'
                                })
                    
                    except Exception as e:
                        logger.error(f"❌ Error fetching live indices: {e}")
                        indices_data = self._get_demo_indices()
                        
                else:
                    indices_data = self._get_demo_indices()
                
                return jsonify({
                    'status': 'success',
                    'data': indices_data,
                    'count': len(indices_data),
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"❌ Indices endpoint error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Error fetching indices: {str(e)}',
                    'data': self._get_demo_indices()
                }), 500
        
        @self.app.route('/api/technical-signals')
        def get_technical_signals():
            """Get technical trading signals"""
            try:
                signals = self._generate_demo_signals()
                
                return jsonify({
                    'status': 'success',
                    'data': signals,
                    'count': len(signals),
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"❌ Technical signals error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Error generating signals: {str(e)}',
                    'data': []
                }), 500
        
        @self.app.route('/api/comprehensive-refresh')
        def comprehensive_refresh():
            """Refresh all data"""
            try:
                # Reload instruments if authenticated
                if self.is_authenticated:
                    self._load_instruments()
                
                return jsonify({
                    'status': 'success',
                    'message': 'Data refreshed successfully',
                    'timestamp': datetime.now().isoformat(),
                    'instruments_loaded': len(self.instruments_cache),
                    'watchlist_size': len(self.watchlist)
                })
                
            except Exception as e:
                logger.error(f"❌ Refresh error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Refresh failed: {str(e)}'
                }), 500
        
        logger.info("✅ All Flask routes configured")
    
    def _get_demo_indices(self):
        """Generate demo indices data"""
        return [
            {
                'name': 'NIFTY 50',
                'display_name': 'NIFTY 50',
                'sector': 'Broad Market',
                'last_price': 24636.45 + np.random.uniform(-50, 50),
                'value': 24636.45,
                'change': np.random.uniform(-30, 30),
                'change_percent': np.random.uniform(-0.3, 0.3),
                'volume': 0,
                'last_update': datetime.now().isoformat(),
                'market_status': 'DEMO'
            },
            {
                'name': 'NIFTY BANK',
                'display_name': 'BANK NIFTY',
                'sector': 'Banking',
                'last_price': 53344.23 + np.random.uniform(-100, 100),
                'value': 53344.23,
                'change': np.random.uniform(-80, 80),
                'change_percent': np.random.uniform(-0.2, 0.2),
                'volume': 0,
                'last_update': datetime.now().isoformat(),
                'market_status': 'DEMO'
            },
            {
                'name': 'NIFTY IT',
                'display_name': 'NIFTY IT',
                'sector': 'Technology',
                'last_price': 42150.67 + np.random.uniform(-75, 75),
                'value': 42150.67,
                'change': np.random.uniform(-60, 60),
                'change_percent': np.random.uniform(-0.25, 0.25),
                'volume': 0,
                'last_update': datetime.now().isoformat(),
                'market_status': 'DEMO'
            },
            {
                'name': 'SENSEX',
                'display_name': 'SENSEX',
                'sector': 'Broad Market',
                'last_price': 81086.78 + np.random.uniform(-100, 100),
                'value': 81086.78,
                'change': np.random.uniform(-75, 75),
                'change_percent': np.random.uniform(-0.2, 0.2),
                'volume': 0,
                'last_update': datetime.now().isoformat(),
                'market_status': 'DEMO'
            }
        ]
    
    def _generate_demo_signals(self):
        """Generate demo technical signals"""
        signals = []
        demo_symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK']
        
        for symbol in demo_symbols:
            signal_type = np.random.choice(['BUY', 'SELL', 'HOLD'], p=[0.4, 0.3, 0.3])
            confidence = np.random.uniform(60, 95)
            price = np.random.uniform(500, 3000)
            
            signals.append({
                'symbol': symbol,
                'signal': signal_type,
                'confidence': round(confidence, 1),
                'current_price': round(price, 2),
                'price': round(price, 2),
                'entry_price': round(price * (1 + np.random.uniform(-0.01, 0.01)), 2),
                'stop_loss': round(price * (1 - 0.02), 2) if signal_type == 'BUY' else round(price * (1 + 0.02), 2),
                'target': round(price * (1 + 0.04), 2) if signal_type == 'BUY' else round(price * (1 - 0.04), 2),
                'risk_reward_ratio': 2.0,
                'indicators': {
                    'rsi': {
                        'value': np.random.uniform(30, 70),
                        'status': 'NEUTRAL'
                    },
                    'macd': {
                        'macd': np.random.uniform(-5, 5),
                        'signal': np.random.uniform(-3, 3)
                    },
                    'adx': {
                        'adx': np.random.uniform(20, 40),
                        'trend_direction': 'UP' if signal_type == 'BUY' else 'DOWN',
                        'trend_strength': 'MODERATE'
                    },
                    'bollinger_bands': {
                        'position': np.random.uniform(0.2, 0.8)
                    }
                },
                'timestamp': datetime.now().isoformat()
            })
        
        return signals
    
    def _setup_websocket_handlers(self):
        """Setup WebSocket handlers"""
        @self.socketio.on('connect')
        def handle_connect():
            logger.info('🔗 Client connected')
            emit('status', {
                'authenticated': self.is_authenticated,
                'user': self.user_info.get('user_name', 'Demo User') if self.is_authenticated else 'Demo User',
                'mode': 'LIVE' if self.is_authenticated else 'DEMO'
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            logger.info('🔗 Client disconnected')
        
        @self.socketio.on('request_refresh')
        def handle_refresh():
            logger.info('🔄 WebSocket refresh requested')
            # Could emit updated data here
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Run the complete dashboard server"""
        try:
            print("\n" + "="*80)
            print("🎯 COMPLETE TRADING DASHBOARD SERVER")
            print("="*80)
            print(f"🌐 Dashboard URL: http://localhost:{port}")
            print(f"🔑 Authentication: {'✅ LIVE' if self.is_authenticated else '🎭 DEMO'}")
            print(f"🔍 Stock Search: ✅ Enabled")
            print(f"📊 Market Indices: ✅ Enabled") 
            print(f"📝 Watchlist: ✅ Enabled")
            print(f"🎯 Technical Signals: ✅ Enabled")
            print(f"📦 Instruments Cache: {len(self.instruments_cache)} items")
            
            print(f"\n📖 Available API Endpoints:")
            print(f"   GET  /api/health - Health check")
            print(f"   GET  /api/status - System status")
            print(f"   GET  /api/search-stocks?q=QUERY - Search stocks")
            print(f"   POST /api/watchlist/add - Add to watchlist")
            print(f"   GET  /api/watchlist - Get watchlist")
            print(f"   GET  /api/indices - Market indices")
            print(f"   GET  /api/technical-signals - Trading signals")
            print(f"   GET  /api/comprehensive-refresh - Refresh data")
            
            print(f"\n🚀 Starting server...")
            print("="*80)
            
            if self.websocket_available:
                self.socketio.run(self.app, host=host, port=port, debug=debug)
            else:
                self.app.run(host=host, port=port, debug=debug)
                
        except Exception as e:
            logger.error(f"❌ Server startup error: {e}")
            print(f"\n❌ CRITICAL ERROR: {e}")
            sys.exit(1)

def main():
    """Main entry point"""
    try:
        dashboard = CompleteTradingDashboard()
        dashboard.run(debug=False)
    except KeyboardInterrupt:
        print("\n🔴 Server stopped by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()