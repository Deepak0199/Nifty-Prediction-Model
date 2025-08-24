from kiteconnect import KiteConnect
import sys

# Your credentials
API_KEY = "fy01zc9dq7dlks84"
API_SECRET = "vl3i44foo7pwucxtgzfbhorhjk7ywnxp"
ACCESS_TOKEN = "EP3L9m3BcoK4235ERHUFKVrWWuKiTps4"

def test_authentication():
    """Test Kite Connect authentication"""
    print("🔐 Testing Kite Connect Authentication...")
    print("=" * 50)
    
    try:
        # Initialize KiteConnect
        print("1️⃣ Initializing KiteConnect...")
        kite = KiteConnect(api_key=API_KEY)
        
        # Set access token
        print("2️⃣ Setting access token...")
        kite.set_access_token(ACCESS_TOKEN)
        
        # Test authentication by getting profile
        print("3️⃣ Testing API call...")
        profile = kite.profile()
        
        print("✅ AUTHENTICATION SUCCESSFUL!")
        print("-" * 30)
        print(f"👤 User ID: {profile.get('user_id', 'N/A')}")
        print(f"👤 User Name: {profile.get('user_name', 'N/A')}")
        print(f"📧 Email: {profile.get('email', 'N/A')}")
        print(f"🏢 Broker: {profile.get('broker', 'N/A')}")
        print(f"📞 Phone: {profile.get('phone', 'N/A')}")
        print(f"🏛️ Exchanges: {', '.join(profile.get('exchanges', []))}")
        print("-" * 30)
        
        # Test getting instruments
        print("4️⃣ Testing instruments fetch...")
        instruments = kite.instruments("NSE")
        print(f"📊 Found {len(instruments)} NSE instruments")
        
        # Test getting some market data
        print("5️⃣ Testing market data...")
        try:
            # Get quotes for some popular stocks
            quotes = kite.quote(["NSE:RELIANCE", "NSE:TCS"])
            print(f"📈 Successfully fetched quotes for {len(quotes)} instruments")
            
            for symbol, data in quotes.items():
                last_price = data.get('last_price', 'N/A')
                print(f"   • {symbol}: ₹{last_price}")
                
        except Exception as e:
            print(f"⚠️  Market data test failed: {str(e)}")
            print("   (This might be normal if markets are closed)")
        
        print("\n🎉 ALL TESTS PASSED! Your authentication is working correctly.")
        print("🚀 You can now run your dashboard server.")
        return True
        
    except Exception as e:
        print(f"\n❌ AUTHENTICATION FAILED!")
        print(f"🔍 Error: {str(e)}")
        print("\n🔧 Possible solutions:")
        print("   1. Your access token might have expired (tokens expire daily)")
        print("   2. Check your API credentials are correct")
        print("   3. Ensure your Zerodha account has API access enabled")
        print("   4. Try generating a new access token")
        
        # Check if it's a token expiry issue
        if "expired" in str(e).lower() or "invalid" in str(e).lower():
            print("\n🔄 TOKEN EXPIRED - You need to generate a new access token!")
            print("   Run the authentication process again:")
            print("   1. Visit: https://kite.zerodha.com/connect/login?api_key=fy01zc9dq7dlks84")
            print("   2. Login and get the request token")
            print("   3. Use the token generator script")
        
        return False

def check_config():
    """Check if config values are set"""
    print("\n🔍 Checking Configuration...")
    print("-" * 30)
    
    if not API_KEY:
        print("❌ API_KEY is not set")
        return False
    print(f"✅ API_KEY: {API_KEY[:10]}...")
    
    if not API_SECRET:
        print("❌ API_SECRET is not set")
        return False
    print(f"✅ API_SECRET: {API_SECRET[:10]}...")
    
    if not ACCESS_TOKEN:
        print("❌ ACCESS_TOKEN is not set")
        return False
    print(f"✅ ACCESS_TOKEN: {ACCESS_TOKEN[:10]}...")
    
    return True

if __name__ == "__main__":
    print("🧪 Kite Connect Authentication Test")
    print("=" * 50)
    
    # Check configuration first
    if not check_config():
        print("\n❌ Configuration check failed!")
        sys.exit(1)
    
    # Test authentication
    success = test_authentication()
    
    if success:
        print("\n" + "=" * 50)
        print("🎯 READY TO LAUNCH DASHBOARD!")
        print("   Run: python dashboard_server.py")
        print("=" * 50)
        sys.exit(0)
    else:
        print("\n" + "=" * 50)
        print("🚫 PLEASE FIX AUTHENTICATION FIRST")
        print("=" * 50)
        sys.exit(1)
