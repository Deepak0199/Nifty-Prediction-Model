from kiteconnect import KiteConnect
import json

# Your API credentials
API_KEY = "fy01zc9dq7dlks84"
API_SECRET = "vl3i44foo7pwucxtgzfbhorhjk7ywnxp"

# Request token from the redirect URL
REQUEST_TOKEN = "NYs6ArLJJRZWvESPYJ6bypgQrxJ47yJl"

def generate_access_token():
    """Generate access token using request token"""
    try:
        # Initialize KiteConnect
        kite = KiteConnect(api_key=API_KEY)
        
        print("🔑 Generating access token...")
        print(f"📝 Request Token: {REQUEST_TOKEN}")
        
        # Generate session data
        data = kite.generate_session(REQUEST_TOKEN, api_secret=API_SECRET)
        
        # Extract access token
        access_token = data["access_token"]
        user_id = data.get("user_id", "Unknown")
        user_name = data.get("user_name", "Unknown")
        
        print("✅ Authentication successful!")
        print(f"👤 User ID: {user_id}")
        print(f"👤 User Name: {user_name}")
        print(f"🔐 Access Token: {access_token}")
        
        # Test the access token
        kite.set_access_token(access_token)
        profile = kite.profile()
        
        print(f"✅ Token validation successful!")
        print(f"📊 Account: {profile.get('user_name', 'N/A')}")
        print(f"📧 Email: {profile.get('email', 'N/A')}")
        print(f"🏢 Broker: {profile.get('broker', 'N/A')}")
        
        # Save configuration
        config_data = {
            "api_key": API_KEY,
            "api_secret": API_SECRET,
            "access_token": access_token,
            "user_id": user_id,
            "user_name": user_name,
            "timestamp": data.get("login_time", "Unknown")
        }
        
        # Save to JSON file
        with open("kite_config.json", "w") as f:
            json.dump(config_data, f, indent=4)
        
        print(f"💾 Configuration saved to 'kite_config.json'")
        
        return access_token, data
        
    except Exception as e:
        print(f"❌ Error generating access token: {str(e)}")
        print(f"🔍 Make sure your request token is valid and not expired")
        return None, None

if __name__ == "__main__":
    print("🚀 Kite Connect Authentication")
    print("=" * 50)
    
    access_token, session_data = generate_access_token()
    
    if access_token:
        print("\n" + "=" * 50)
        print("📋 COPY THIS ACCESS TOKEN TO YOUR CONFIG:")
        print("=" * 50)
        print(f"ACCESS_TOKEN = '{access_token}'")
        print("=" * 50)
        print("\n✅ You can now update your config.py file with this access token")
        print("⏰ Note: Access tokens are valid for the entire trading day")
        print("🔄 You may need to regenerate the token daily for production use")
    else:
        print("\n❌ Failed to generate access token")
        print("🔧 Please check your credentials and try again")
