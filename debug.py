import os
import sys
import json
import requests
import subprocess
from datetime import datetime

class TradingSystemDiagnosis:
    def __init__(self):
        self.issues = []
        self.solutions = []
        
    def check_files(self):
        """Check if all required files exist"""
        print("🔍 CHECKING FILES...")
        print("-" * 40)
        
        required_files = {
            'config.py': 'Configuration file with API credentials',
            'volatility_model.py': 'Trading model implementation',
            'dashboard_server.py': 'Backend server',
            'trading_dashboard.html': 'Frontend interface',
            'hybrid_token_solution.py': 'Token generation script'
        }
        
        missing_files = []
        for file, description in required_files.items():
            if os.path.exists(file):
                print(f"✅ {file} - {description}")
            else:
                print(f"❌ {file} - {description} (MISSING)")
                missing_files.append(file)
        
        if missing_files:
            self.issues.append(f"Missing files: {', '.join(missing_files)}")
            
        return len(missing_files) == 0

    def check_dependencies(self):
        """Check if required packages are installed"""
        print("\n📦 CHECKING DEPENDENCIES...")
        print("-" * 40)
        
        required_packages = [
            'kiteconnect', 'flask', 'flask_socketio', 'flask_cors',
            'pandas', 'numpy', 'sklearn', 'requests'
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package)
                print(f"✅ {package}")
            except ImportError:
                print(f"❌ {package} (MISSING)")
                missing_packages.append(package)
        
        if missing_packages:
            self.issues.append(f"Missing packages: {', '.join(missing_packages)}")
            self.solutions.append(f"Install missing packages: pip install {' '.join(missing_packages)}")
            
        return len(missing_packages) == 0

    def check_config(self):
        """Check configuration file"""
        print("\n⚙️ CHECKING CONFIGURATION...")
        print("-" * 40)
        
        try:
            import config
            
            # Check required attributes
            required_attrs = ['API_KEY', 'API_SECRET', 'ACCESS_TOKEN']
            config_issues = []
            
            for attr in required_attrs:
                if hasattr(config, attr) and getattr(config, attr):
                    value = getattr(config, attr)
                    masked = f"{value[:10]}..." if len(value) > 10 else value
                    print(f"✅ {attr}: {masked}")
                else:
                    print(f"❌ {attr}: Missing or empty")
                    config_issues.append(attr)
            
            if config_issues:
                self.issues.append(f"Config issues: {', '.join(config_issues)}")
                if 'ACCESS_TOKEN' in config_issues:
                    self.solutions.append("Generate new access token: python hybrid_token_solution.py")
                    
            return len(config_issues) == 0
            
        except ImportError:
            print("❌ config.py not found or import failed")
            self.issues.append("Config file missing or corrupted")
            self.solutions.append("Create config.py with your API credentials")
            return False

    def check_server_status(self):
        """Check if server is running"""
        print("\n🌐 CHECKING SERVER STATUS...")
        print("-" * 40)
        
        ports_to_check = [5000, 5001, 8000]
        server_running = False
        
        for port in ports_to_check:
            try:
                response = requests.get(f'http://localhost:{port}/api/status', timeout=3)
                print(f"✅ Server running on port {port}")
                print(f"   Response: {response.status_code}")
                server_running = True
                break
            except requests.exceptions.ConnectionError:
                print(f"❌ No server on port {port}")
            except Exception as e:
                print(f"❌ Error checking port {port}: {e}")
        
        if not server_running:
            self.issues.append("Backend server not running")
            self.solutions.append("Start server: python dashboard_server.py")
            
        return server_running

    def check_authentication(self):
        """Test authentication"""
        print("\n🔐 TESTING AUTHENTICATION...")
        print("-" * 40)
        
        try:
            from kiteconnect import KiteConnect
            import config
            
            if not hasattr(config, 'ACCESS_TOKEN') or not config.ACCESS_TOKEN:
                print("❌ No ACCESS_TOKEN in config")
                self.issues.append("Access token missing")
                self.solutions.append("Generate token: python hybrid_token_solution.py")
                return False
            
            kite = KiteConnect(api_key=config.API_KEY)
            kite.set_access_token(config.ACCESS_TOKEN)
            
            profile = kite.profile()
            print(f"✅ Authentication successful!")
            print(f"👤 User: {profile.get('user_name', 'Unknown')}")
            print(f"📧 Email: {profile.get('email', 'N/A')}")
            
            return True
            
        except Exception as e:
            error_msg = str(e).lower()
            print(f"❌ Authentication failed: {e}")
            
            if 'expired' in error_msg or 'invalid' in error_msg:
                self.issues.append("Access token expired")
                self.solutions.append("Generate new token: python hybrid_token_solution.py")
            else:
                self.issues.append(f"Authentication error: {e}")
                self.solutions.append("Check API credentials and network connection")
                
            return False

    def check_port_conflicts(self):
        """Check for port conflicts"""
        print("\n🔌 CHECKING PORT CONFLICTS...")
        print("-" * 40)
        
        try:
            # Check what's using port 5000
            result = subprocess.run(['lsof', '-ti:5000'], 
                                  capture_output=True, text=True)
            
            if result.stdout.strip():
                print(f"⚠️  Port 5000 in use by PID: {result.stdout.strip()}")
                self.solutions.append("Kill process: lsof -ti:5000 | xargs kill -9")
            else:
                print("✅ Port 5000 available")
                
        except Exception as e:
            print(f"ℹ️  Could not check port usage: {e}")

    def run_complete_diagnosis(self):
        """Run complete system diagnosis"""
        print("🩺 COMPREHENSIVE TRADING SYSTEM DIAGNOSIS")
        print("=" * 60)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Run all checks
        files_ok = self.check_files()
        deps_ok = self.check_dependencies()
        config_ok = self.check_config()
        server_ok = self.check_server_status()
        auth_ok = self.check_authentication()
        self.check_port_conflicts()
        
        # Summary
        print("\n📊 DIAGNOSIS SUMMARY:")
        print("=" * 30)
        
        if not self.issues:
            print("🎉 ALL SYSTEMS OPERATIONAL!")
            print("✅ Files: OK")
            print("✅ Dependencies: OK") 
            print("✅ Configuration: OK")
            print("✅ Server: Running")
            print("✅ Authentication: Working")
        else:
            print("❌ ISSUES DETECTED:")
            for i, issue in enumerate(self.issues, 1):
                print(f"   {i}. {issue}")
        
        # Solutions
        if self.solutions:
            print("\n💡 RECOMMENDED SOLUTIONS:")
            print("=" * 30)
            for i, solution in enumerate(self.solutions, 1):
                print(f"{i}. {solution}")
        
        # Specific fix based on your error
        print("\n🎯 SPECIFIC FIX FOR YOUR ERROR:")
        print("=" * 30)
        print("Your error shows 'Expected JSON, got text/html' which means:")
        print("1. 🔴 Backend server is returning error page instead of API data")
        print("2. 🔴 Authentication endpoint returning 404 NOT FOUND")
        print("3. 🔴 Server may be crashed or misconfigured")
        
        print("\n🚀 STEP-BY-STEP FIX:")
        print("1. Stop any running servers:")
        print("   lsof -ti:5000 | xargs kill -9")
        print("\n2. Generate fresh token:")
        print("   python hybrid_token_solution.py")
        print("\n3. Start server properly:")
        print("   python dashboard_server.py")
        print("\n4. Test in browser:")
        print("   http://localhost:5000")

def main():
    """Main function"""
    diagnosis = TradingSystemDiagnosis()
    diagnosis.run_complete_diagnosis()

if __name__ == "__main__":
    main()