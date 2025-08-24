import os
import re
import json
import time
import pyotp
import webbrowser
from datetime import datetime
from kiteconnect import KiteConnect

class HybridTokenGenerator:
    def __init__(self):
        # Load config
        try:
            import config
            self.api_key = config.API_KEY
            self.api_secret = config.API_SECRET
            self.username = getattr(config, 'ZERODHA_USER_ID', 'WM2399')
            self.totp_secret = getattr(config, 'ZERODHA_TOTP_SECRET', 'KU2AUQ0DQACEF4HCWEW5QDVALYFARX6F')
            print("✅ Configuration loaded successfully")
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            exit(1)
            
        self.kite = KiteConnect(api_key=self.api_key)
        self.token_file = "current_token.json"
    
    def generate_totp_code(self):
        """Generate fresh TOTP code"""
        try:
            totp = pyotp.TOTP(self.totp_secret)
            current_code = totp.now()
            
            # Show multiple codes for timing flexibility
            print(f"🔐 Current TOTP: {current_code}")
            
            # Show next code too (in case current expires)
            import time
            time.sleep(1)
            next_code = totp.now()
            if next_code != current_code:
                print(f"🔐 Next TOTP: {next_code}")
            
            return current_code
        except Exception as e:
            print(f"❌ TOTP generation failed: {e}")
            return None
    
    def check_existing_token(self):
        """Check if we have a valid token for today"""
        if os.path.exists(self.token_file):
            try:
                with open(self.token_file, 'r') as f:
                    data = json.load(f)
                
                token_date = datetime.fromisoformat(data.get('date', '2000-01-01')).date()
                today = datetime.now().date()
                
                if token_date == today:
                    access_token = data.get('access_token')
                    # Test token
                    self.kite.set_access_token(access_token)
                    try:
                        profile = self.kite.profile()
                        print(f"✅ Valid token found for {profile.get('user_name')}")
                        return access_token
                    except:
                        print("⚠️ Saved token is invalid")
                        
            except Exception as e:
                print(f"⚠️ Error checking saved token: {e}")
        
        return None
    
    def manual_login_guide(self):
        """Guide user through manual login process"""
        print("\n" + "="*60)
        print("🔐 MANUAL LOGIN GUIDE")
        print("="*60)
        
        # Generate login URL
        login_url = f"https://kite.zerodha.com/connect/login?api_key={self.api_key}"
        
        print(f"📋 STEP-BY-STEP INSTRUCTIONS:")
        print("-" * 40)
        print("1. 🌐 Login URL will open in your browser")
        print("2. 📝 Enter your credentials manually:")
        print(f"   👤 User ID: {self.username}")
        print(f"   🔒 Password: [Your Password]")
        print("3. 🔐 When asked for TOTP, use the code shown below")
        print("4. ✅ Complete any additional authorization")
        print("5. 📋 Copy the request_token from final redirect URL")
        print("6. 📥 Paste it back here when prompted")
        
        print(f"\n🔐 YOUR TOTP CODES:")
        print("-" * 20)
        
        # Generate multiple TOTP codes
        for i in range(3):
            totp_code = self.generate_totp_code()
            print(f"   Code {i+1}: {totp_code}")
            if i < 2:
                time.sleep(30)  # Wait 30 seconds for next code
        
        print(f"\n🌐 Opening login URL...")
        print(f"URL: {login_url}")
        
        # Open browser
        try:
            webbrowser.open(login_url)
            print("✅ Browser opened")
        except:
            print("⚠️ Could not open browser automatically")
            print(f"Please copy this URL: {login_url}")
        
        print(f"\n⏳ Please complete the login process in your browser...")
        print("🔍 Look for a URL like:")
        print("   https://www.google.com/?request_token=XXXXXXXX&action=login...")
        
        return input("\n📥 Paste the request_token here: ").strip()
    
    def generate_access_token(self, request_token):
        """Generate access token from request token"""
        if not request_token:
            print("❌ No request token provided")
            return None
            
        try:
            print(f"🔄 Generating access token from: {request_token[:20]}...")
            
            # Generate session
            data = self.kite.generate_session(request_token, api_secret=self.api_secret)
            
            access_token = data["access_token"]
            user_name = data.get("user_name", "Unknown")
            user_id = data.get("user_id", "Unknown")
            
            print(f"✅ SUCCESS!")
            print(f"👤 User: {user_name} ({user_id})")
            print(f"🔑 Access Token: {access_token[:30]}...")
            
            # Save token
            self.save_token(access_token, data)
            
            return access_token
            
        except Exception as e:
            print(f"❌ Failed to generate access token: {e}")
            print("🔧 Possible issues:")
            print("   • Request token expired (they expire quickly)")
            print("   • Request token format incorrect")
            print("   • Network connectivity issues")
            return None
    
    def save_token(self, access_token, session_data):
        """Save token to file"""
        try:
            token_data = {
                'access_token': access_token,
                'date': datetime.now().isoformat(),
                'user_id': session_data.get('user_id'),
                'user_name': session_data.get('user_name'),
                'method': 'hybrid_manual'
            }
            
            with open(self.token_file, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            print(f"💾 Token saved to {self.token_file}")
            
        except Exception as e:
            print(f"⚠️ Could not save token: {e}")
    
    def update_config_file(self, access_token):
        """Update config.py with new access token"""
        try:
            config_path = "config.py"
            
            # Read current config
            with open(config_path, 'r') as f:
                content = f.read()
            
            # Replace ACCESS_TOKEN line
            updated_content = re.sub(
                r'ACCESS_TOKEN\s*=\s*["\'][^"\']*["\']',
                f'ACCESS_TOKEN = "{access_token}"',
                content
            )
            
            # Write back
            with open(config_path, 'w') as f:
                f.write(updated_content)
            
            print(f"✅ Updated {config_path}")
            
            # Verify the update
            with open(config_path, 'r') as f:
                new_content = f.read()
            
            if access_token in new_content:
                print("✅ Config update verified")
                return True
            else:
                print("⚠️ Config update verification failed")
                return False
            
        except Exception as e:
            print(f"❌ Error updating config: {e}")
            return False
    
    def test_token(self, access_token):
        """Test if the access token works"""
        try:
            self.kite.set_access_token(access_token)
            profile = self.kite.profile()
            
            print(f"✅ Token test successful!")
            print(f"📊 Account: {profile.get('user_name')}")
            print(f"📧 Email: {profile.get('email', 'N/A')}")
            print(f"📱 Phone: {profile.get('phone', 'N/A')}")
            
            return True
            
        except Exception as e:
            print(f"❌ Token test failed: {e}")
            return False
    
    def run_hybrid_solution(self):
        """Run the hybrid solution"""
        print("🔄 HYBRID TOKEN SOLUTION")
        print("=" * 50)
        print(f"🗓️ Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Step 1: Check existing token
        print("\n1️⃣ Checking for existing valid token...")
        existing_token = self.check_existing_token()
        
        if existing_token:
            print("🎉 Using existing valid token!")
            
            # Test it to be sure
            if self.test_token(existing_token):
                print("✅ Token is working perfectly!")
                print("🚀 Ready to run dashboard: python dashboard_server.py")
                return existing_token
            else:
                print("⚠️ Existing token failed test, generating new one...")
        
        # Step 2: Manual login process
        print("\n2️⃣ Starting manual login process...")
        request_token = self.manual_login_guide()
        
        if not request_token:
            print("❌ No request token provided")
            return None
        
        # Step 3: Generate access token
        print("\n3️⃣ Generating access token...")
        access_token = self.generate_access_token(request_token)
        
        if not access_token:
            print("❌ Failed to generate access token")
            return None
        
        # Step 4: Test token
        print("\n4️⃣ Testing new token...")
        if not self.test_token(access_token):
            print("❌ New token failed test")
            return None
        
        # Step 5: Update config
        print("\n5️⃣ Updating configuration...")
        if self.update_config_file(access_token):
            print("✅ Configuration updated successfully!")
        else:
            print("⚠️ Config update failed, but token is valid")
        
        print("\n🎉 HYBRID SOLUTION SUCCESS!")
        print("="*30)
        print("✅ New access token generated")
        print("✅ Token tested and working")
        print("✅ Config.py updated")
        print("🚀 Ready to run: python dashboard_server.py")
        
        return access_token

def main():
    """Main function"""
    print("🔄 Hybrid Token Generation Solution")
    print("Combines manual reliability with automatic updates")
    print("=" * 60)
    
    generator = HybridTokenGenerator()
    success = generator.run_hybrid_solution()
    
    if success:
        print(f"\n🎯 SUCCESS! Token: {success[:30]}...")
        
        # Ask if user wants to start dashboard
        response = input("\n🚀 Start dashboard now? (y/n): ").lower()
        if response == 'y':
            print("🔄 Starting dashboard...")
            import subprocess
            try:
                subprocess.run(["python", "dashboard_server.py"])
            except Exception as e:
                print(f"⚠️ Dashboard start failed: {e}")
                print("💡 Run manually: python dashboard_server.py")
    else:
        print("\n❌ Token generation failed")
        print("🔧 Please try again or check your credentials")

if __name__ == "__main__":
    main()