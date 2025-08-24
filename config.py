import os
from datetime import datetime

# =============================================================================
# KITE CONNECT API CONFIGURATION
# =============================================================================

# Your Kite Connect API Credentials
API_KEY = "fy01zc9dq7dlks84"
API_SECRET = "vl3i44foo7pwucxtgzfbhorhjk7ywnxp"

# Access Token (generated from request token)
# Successfully authenticated for user: Deepak Kumar Singh (WM2399)
ACCESS_TOKEN = "SShNgyMfZ0WBd3B6UCeuV2k9FkEM2p6B"

# Request Token (from the redirect URL - for reference)
REQUEST_TOKEN = "NYs6ArLJJRZWvESPYJ6bypgQrxJ47yJl"

# =============================================================================
# ZERODHA LOGIN CREDENTIALS (For Automation)
# ⚠️  WARNING: Store securely - these provide full account access
# =============================================================================

# Zerodha Login Credentials
ZERODHA_USER_ID = "WM2399"
ZERODHA_PASSWORD = "Ab123456!"
ZERODHA_TOTP_SECRET = "KU2AUQQDOACEF4HCWEW5GDVALYFARX6F"

# Login Configuration
ZERODHA_LOGIN_URL = "https://kite.zerodha.com/connect/login"
ZERODHA_BASE_URL = "https://kite.zerodha.com"

# =============================================================================
# SERVER CONFIGURATION
# =============================================================================

# Flask Server Settings
SERVER_HOST = "0.0.0.0"  # Accept connections from any IP
SERVER_PORT = 5000        # Port for the web dashboard
DEBUG_MODE = False        # Set to True for development

# WebSocket Configuration
SOCKETIO_CORS_ORIGINS = "*"  # Allow CORS for all origins
SOCKETIO_ASYNC_MODE = "eventlet"  # Async mode for SocketIO

# =============================================================================
# TRADING CONFIGURATION
# =============================================================================

# Stocks/Instruments to Monitor
SYMBOLS_TO_MONITOR = [
    # Large Cap Stocks
    "RELIANCE",     # Reliance Industries
    "TCS",          # Tata Consultancy Services
    "INFY",         # Infosys
    "HDFC",         # HDFC Ltd
    "HDFCBANK",     # HDFC Bank
    "ICICIBANK",    # ICICI Bank
    "KOTAKBANK",    # Kotak Mahindra Bank
    "WIPRO",        # Wipro
    "BHARTIARTL",   # Bharti Airtel
    "ITC",          # ITC Ltd
    
    # Add more symbols as needed
    # "SBIN",       # State Bank of India
    # "LT",         # Larsen & Toubro
    # "ASIANPAINT", # Asian Paints
    # "MARUTI",     # Maruti Suzuki
]

# Exchange Settings
PRIMARY_EXCHANGE = "NSE"      # National Stock Exchange
SECONDARY_EXCHANGE = "BSE"    # Bombay Stock Exchange (if needed)

# Data Refresh Intervals (in seconds)
REAL_TIME_UPDATE_INTERVAL = 30     # Real-time data updates every 30 seconds
TECHNICAL_INDICATOR_INTERVAL = 60   # Basic indicators update every minute

# Historical Data Settings
HISTORICAL_DATA_DAYS = 30          # Days of historical data to fetch
CANDLE_INTERVAL = "day"           # Default candle interval (minute, 5minute, day, etc.)

# =============================================================================
# DASHBOARD CONFIGURATION
# =============================================================================

# Dashboard Settings
DASHBOARD_TITLE = "Simple Trading Dashboard"
DASHBOARD_REFRESH_RATE = 30000    # Milliseconds between updates (30 seconds)
CHART_DATA_POINTS = 50           # Number of data points in charts

# Alerts and Notifications
ENABLE_SOUND_ALERTS = True        # Enable sound notifications
ENABLE_EMAIL_ALERTS = False       # Email alerts (requires email config)
ENABLE_SMS_ALERTS = False         # SMS alerts (requires SMS service config)

# Chart Configuration
CHART_THEMES = {
    "primary_color": "#00d2ff",
    "secondary_color": "#3a7bd5", 
    "success_color": "#00ff88",
    "danger_color": "#ff4757",
    "warning_color": "#ffa502",
    "background_color": "rgba(255,255,255,0.05)"
}

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

# Logging Settings
LOG_LEVEL = "INFO"                # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "logs/trading_dashboard.log"
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB max log file size
LOG_BACKUP_COUNT = 5              # Keep 5 backup log files

# Log Categories
ENABLE_API_LOGGING = True         # Log API calls
ENABLE_TRADING_LOGGING = True     # Log trading activities
ENABLE_ERROR_LOGGING = True       # Log errors and exceptions

# =============================================================================
# DATABASE CONFIGURATION (Optional)
# =============================================================================

# Database Settings (for data persistence - optional)
DATABASE_ENABLED = False          # Enable database storage
DATABASE_TYPE = "sqlite"          # sqlite, postgresql, mysql
DATABASE_URL = "sqlite:///trading_data.db"
DATABASE_POOL_SIZE = 10
DATABASE_ECHO = False             # Echo SQL queries (for debugging)

# =============================================================================
# SECURITY CONFIGURATION
# =============================================================================

# Security Settings
SECRET_KEY = "your-super-secret-key-change-this-in-production"
SESSION_TIMEOUT = 3600            # Session timeout in seconds
RATE_LIMIT_ENABLED = True         # Enable rate limiting
RATE_LIMIT_PER_MINUTE = 60        # API calls per minute per IP

# CORS Settings
CORS_ORIGINS = ["http://localhost:5000", "http://127.0.0.1:5000"]

# =============================================================================
# PRODUCTION CONFIGURATION
# =============================================================================

# Production Settings (set these for production deployment)
PRODUCTION_MODE = False
SSL_ENABLED = False
SSL_CERT_PATH = "certs/cert.pem"
SSL_KEY_PATH = "certs/key.pem"

# Performance Settings
WORKER_PROCESSES = 1              # Number of worker processes
WORKER_THREADS = 4                # Threads per worker
WORKER_TIMEOUT = 30               # Worker timeout in seconds

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_log_directory():
    """Ensure log directory exists"""
    log_dir = os.path.dirname(LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    return log_dir

def is_market_open():
    """Check if market is currently open (9:15 AM to 3:30 PM IST)"""
    from datetime import datetime, time
    import pytz
    
    ist = pytz.timezone('Asia/Kolkata')
    now = datetime.now(ist)
    current_time = now.time()
    
    # Market hours: 9:15 AM to 3:30 PM IST
    market_open = time(9, 15)
    market_close = time(15, 30)
    
    # Check if it's a weekday (Monday = 0, Sunday = 6)
    is_weekday = now.weekday() < 5
    
    return is_weekday and market_open <= current_time <= market_close

def validate_config():
    """Validate configuration settings"""
    errors = []
    
    if not API_KEY:
        errors.append("API_KEY is required")
    
    if not API_SECRET:
        errors.append("API_SECRET is required")
    
    if not ACCESS_TOKEN:
        errors.append("ACCESS_TOKEN is required - run auth_token_generator.py first")
    
    if not SYMBOLS_TO_MONITOR:
        errors.append("At least one symbol must be configured in SYMBOLS_TO_MONITOR")
    
    return errors

# =============================================================================
# CONFIGURATION VALIDATION
# =============================================================================

if __name__ == "__main__":
    print("🔧 Validating Configuration...")
    print("=" * 50)
    
    errors = validate_config()
    
    if errors:
        print("❌ Configuration Errors:")
        for error in errors:
            print(f"   • {error}")
    else:
        print("✅ Configuration is valid!")
        
    print(f"📊 Monitoring {len(SYMBOLS_TO_MONITOR)} symbols")
    print(f"🕐 Market Status: {'Open' if is_market_open() else 'Closed'}")
    print(f"📁 Log Directory: {get_log_directory()}")
    print("=" * 50)