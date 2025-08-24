import os
import re
import json
import time
import pyotp
import subprocess
import webbrowser
from datetime import datetime, date
from kiteconnect import KiteConnect

class DailyTradingStartup:
    def __init__(self):
        # Load configuration
        try:
            import config
            self.api_key = config.API_KEY
            self.api_secret = config.API_SECRET
            self.username = getattr(config, 'ZERODHA_USER_ID', 'WM2399')
            self.totp_secret = getattr(config, 'ZERODHA_TOTP_SECRET', 'KU2AUQ0DQACEF4HCWEW5QDVALYFARX6F')
            print("✅ Configuration loaded")
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            exit(1)
        
        self.kite = KiteConnect(api_key=self.api_key)
        self.daily_token_file = "daily_token.json"
        self.config_file = "config.py"
    
    def is_trading_day(self):
        """Check if today is a trading day (Monday-Friday)"""
        return datetime.now().weekday() < 5
    
    def generate_fresh_totp(self):
        """Generate fresh TOTP code"""
        try:
            totp = pyotp.TOTP(self.totp_secret)
            return totp.now()
        except Exception as e:
            print(f"❌ TOTP generation failed: {e}")
            return None
    
    def check_today_token(self):
        """Check if we have a valid token for today"""
        if not os.path.exists(self.daily_token_file):
            return None, "No token file found"
        
        try:
            with open(self.daily_token_file, 'r') as f:
                data = json.load(f)
            
            # Check if token is from today
            token_date = datetime.fromisoformat(data.get('date', '2000-01-01')).date()
            today = date.today()
            
            if token_date != today:
                return None, f"Token is from {token_date}, need fresh token for {today}"
            
            # Test if token actually works
            access_token = data.get('access_token')
            if not access_token:
                return None, "No access token in file"
            
            self.kite.set_access_token(access_token)
            try:
                profile = self.kite.profile()
                return access_token, f"Valid token for {profile.get('user_name')}"
            except Exception as e:
                return None, f"Token test failed: {str(e)[:50]}"
                
        except Exception as e:
            return None, f"Error reading token file: {e}"
    
    def save_daily_token(self, access_token, session_data):
        """Save token for today"""
        try:
            token_data = {
                'access_token': access_token,
                'date': datetime.now().isoformat(),
                'user_id': session_data.get('user_id'),
                'user_name': session_data.get('user_name'),
                'trading_day': date.today().isoformat()
            }
            
            with open(self.daily_token_file, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            print(f"💾 Token saved to {self.daily_token_file}")
            return True
            
        except Exception as e:
            print(f"⚠️ Could not save token: {e}")
            return False
    
    def update_config_with_token(self, access_token):
        """Update config.py with new token"""
        try:
            # Read current config
            with open(self.config_file, 'r') as f:
                content = f.read()
            
            # Replace ACCESS_TOKEN line
            updated_content = re.sub(
                r'ACCESS_TOKEN\s*=\s*["\'][^"\']*["\']',
                f'ACCESS_TOKEN = "{access_token}"',
                content
            )
            
            # Write back
            with open(self.config_file, 'w') as f:
                f.write(updated_content)
            
            print(f"✅ Updated {self.config_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error updating config: {e}")
            return False
    
    def interactive_token_generation(self):
        """Interactive token generation with user guidance"""
        print("\n🔐 DAILY TOKEN GENERATION")
        print("=" * 50)
        
        # Generate login URL
        login_url = f"https://kite.zerodha.com/connect/login?api_key={self.api_key}"
        
        print("📋 STEPS TO COMPLETE:")
        print("1. Login URL will open in browser")
        print("2. Enter your Zerodha credentials")
        print("3. Use the TOTP code shown below")
        print("4. Complete authorization if prompted")
        print("5. Copy request_token from final URL")
        
        # Show multiple TOTP codes
        print(f"\n🔐 FRESH TOTP CODES:")
        print("-" * 25)
        
        for i in range(3):
            totp_code = self.generate_fresh_totp()
            if totp_code:
                current_time = datetime.now().strftime("%H:%M:%S")
                print(f"   [{current_time}] Code {i+1}: {totp_code}")
                if i < 2:
                    print("   ⏳ Generating next code in 30 seconds...")
                    time.sleep(30)
        
        print(f"\n🌐 Opening login URL: {login_url}")
        
        # Try to open browser
        try:
            webbrowser.open(login_url)
            print("✅ Browser opened")
        except:
            print("⚠️ Auto-open failed. Please copy this URL manually:")
            print(f"   {login_url}")
        
        print(f"\n📝 After completing login, look for URL like:")
        print("   https://www.google.com/?request_token=XXXXXXXXX&action=login...")
        
        # Get request token from user
        print(f"\n⏳ Waiting for your login completion...")
        request_token = input("\n📥 Paste the request_token here: ").strip()
        
        if not request_token:
            print("❌ No request token provided")
            return None
        
        # Generate access token
        try:
            print(f"🔄 Converting request token to access token...")
            data = self.kite.generate_session(request_token, api_secret=self.api_secret)
            
            access_token = data["access_token"]
            user_name = data.get("user_name", "Unknown")
            
            print(f"✅ SUCCESS! Access token generated")
            print(f"👤 User: {user_name}")
            
            return access_token, data
            
        except Exception as e:
            print(f"❌ Failed to generate access token: {e}")
            return None
    
    def test_dashboard_connection(self):
        """Test if dashboard can start with current token"""
        try:
            import config
            
            # Reload config to get updated token
            import importlib
            importlib.reload(config)
            
            kite_test = KiteConnect(api_key=config.API_KEY)
            kite_test.set_access_token(config.ACCESS_TOKEN)
            
            profile = kite_test.profile()
            print(f"✅ Dashboard authentication test passed")
            print(f"📊 Ready for user: {profile.get('user_name')}")
            return True
            
        except Exception as e:
            print(f"❌ Dashboard authentication test failed: {e}")
            return False
    
    def start_dashboard_server(self):
        """Start the dashboard server"""
        print(f"\n🚀 Starting dashboard server...")
        
        try:
            # Start dashboard as subprocess
            process = subprocess.Popen(
                ["python", "dashboard_server.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            # Wait a bit to see if it starts successfully
            time.sleep(5)
            
            if process.poll() is None:  # Process is still running
                print(f"✅ Dashboard server started successfully!")
                print(f"🌐 Access your dashboard at: http://localhost:5000")
                print(f"📊 WebSocket URL: ws://localhost:5000")
                
                print(f"\n🎉 DASHBOARD IS LIVE!")
                print("=" * 30)
                print("✅ Authentication: Working")
                print("✅ Server: Running")
                print("✅ URL: http://localhost:5000")
                print("=" * 30)
                
                return process
            else:
                # Process exited, check for errors
                stdout, stderr = process.communicate()
                print(f"❌ Dashboard failed to start")
                if stderr:
                    print(f"Error: {stderr}")
                return None
                
        except Exception as e:
            print(f"❌ Error starting dashboard: {e}")
            return None
    
    def run_daily_startup(self):
        """Run complete daily startup process"""
        print("🌅 DAILY TRADING STARTUP")
        print("=" * 50)
        print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Check if trading day
        if not self.is_trading_day():
            print("📴 Today is not a trading day (Weekend)")
            print("⏰ Come back on a weekday!")
            return False
        
        print("📊 Trading day detected - starting daily setup...")
        
        # Step 1: Check existing token
        print("\n1️⃣ Checking today's authentication...")
        existing_token, status = self.check_today_token()
        
        if existing_token:
            print(f"✅ {status}")
            print("🎯 Using existing valid token")
            
            # Update config just to be sure
            if self.update_config_with_token(existing_token):
                print("✅ Config verified and updated")
            
        else:
            print(f"⚠️ {status}")
            print("🔄 Need to generate fresh token...")
            
            # Step 2: Generate new token
            print("\n2️⃣ Generating fresh authentication token...")
            result = self.interactive_token_generation()
            
            if not result:
                print("❌ Token generation failed!")
                return False
            
            access_token, session_data = result
            
            # Step 3: Save and update config
            print("\n3️⃣ Saving token for today...")
            if self.save_daily_token(access_token, session_data):
                print("✅ Token saved successfully")
            
            if self.update_config_with_token(access_token):
                print("✅ Config updated successfully")
            else:
                print("⚠️ Config update failed, but continuing...")
        
        # Step 4: Test authentication
        print("\n4️⃣ Testing dashboard authentication...")
        if not self.test_dashboard_connection():
            print("❌ Authentication test failed!")
            return False
        
        # Step 5: Start dashboard
        print("\n5️⃣ Starting trading dashboard...")
        dashboard_process = self.start_dashboard_server()
        
        if dashboard_process:
            print(f"\n🎊 DAILY STARTUP COMPLETE!")
            print("🚀 Your trading dashboard is now running")
            print("💡 Keep this terminal open to monitor the dashboard")
            
            # Keep monitoring
            try:
                print(f"\n👁️ Monitoring dashboard (Press Ctrl+C to stop)...")
                while True:
                    if dashboard_process.poll() is not None:
                        print("⚠️ Dashboard stopped unexpectedly")
                        break
                    time.sleep(10)
            except KeyboardInterrupt:
                print(f"\n⏹️ Stopping dashboard...")
                dashboard_process.terminate()
                dashboard_process.wait()
                print("✅ Dashboard stopped")
            
            return True
        else:
            print("❌ Dashboard startup failed!")
            return False

def main():
    """Main function"""
    print("🌅 DAILY TRADING STARTUP SOLUTION")
    print("Run this ONCE each trading day")
    print("=" * 60)
    
    startup = DailyTradingStartup()
    success = startup.run_daily_startup()
    
    if not success:
        print(f"\n❌ DAILY STARTUP FAILED!")
        print("🔧 Check the errors above and try again")
        print("💡 You can also run individual components:")
        print("   • python hybrid_token_solution.py (for token only)")
        print("   • python dashboard_server.py (if token is valid)")

if __name__ == "__main__":
    main()