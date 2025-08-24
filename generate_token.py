from kiteconnect import KiteConnect

# Your API credentials
API_KEY = "fy01zc9dq7dlks84"
API_SECRET = "vl3i44foo7pwucxtgzfbhorhjk7ywnxp"

# STEP 1: Visit this URL and login:
# https://kite.zerodha.com/connect/login?api_key=fy01zc9dq7dlks84

# STEP 2: Copy the request token from the redirect URL and paste it below:
REQUEST_TOKEN = "YOUR_REQUEST_TOKEN_HERE"  # Replace this with your actual request token

def generate_new_token():
    """Generate new access token"""
    
    if REQUEST_TOKEN == "YOUR_REQUEST_TOKEN_HERE":
        print("❌ PLEASE UPDATE REQUEST_TOKEN!")
        print("\n🔧 Steps to fix:")
        print("1. Visit: https://kite.zerodha.com/connect/login?api_key=fy01zc9dq7dlks84")
        print("2. Login with your Zerodha credentials")
        print("3. Copy the request_token from the redirect URL")
        print("4. Replace 'YOUR_REQUEST_TOKEN_HERE' in this script")
        print("5. Run this script again")
        return
    
    try:
        print("🔑 Generating new access token...")
        print(f"📝 Using request token: {REQUEST_TOKEN}")
        
        # Initialize KiteConnect
        kite = KiteConnect(api_key=API_KEY)
        
        # Generate session
        data = kite.generate_session(REQUEST_TOKEN, api_secret=API_SECRET)
        
        # Extract access token
        access_token = data["access_token"]
        user_name = data.get("user_name", "Unknown")
        
        print("✅ SUCCESS! New access token generated:")
        print("=" * 60)
        print(f"ACCESS_TOKEN = '{access_token}'")
        print("=" * 60)
        
        # Test the new token
        kite.set_access_token(access_token)
        profile = kite.profile()
        
        print(f"✅ Token validated successfully!")
        print(f"👤 User: {profile.get('user_name', 'N/A')}")
        print(f"📧 Email: {profile.get('email', 'N/A')}")
        
        print("\n🔧 NEXT STEPS:")
        print("1. Copy the ACCESS_TOKEN above")
        print("2. Update your config.py file:")
        print(f"   ACCESS_TOKEN = '{access_token}'")
        print("3. Save config.py")
        print("4. Run: python dashboard_server.py")
        
        # Save to file for easy copying
        with open("new_token.txt", "w") as f:
            f.write(f"ACCESS_TOKEN = '{access_token}'\n")
        print("\n💾 Token also saved to 'new_token.txt' file")
        
    except Exception as e:
        print(f"❌ Error generating token: {str(e)}")
        print("\n🔧 Possible issues:")
        print("1. Request token might be expired (generate new one)")
        print("2. Request token format might be incorrect")
        print("3. API credentials might be wrong")

if __name__ == "__main__":
    print("🔄 Kite Connect Token Generator")
    print("=" * 50)
    generate_new_token()