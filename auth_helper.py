from kiteconnect import KiteConnect

API_KEY = "fy01zc9dq7dlks84"
API_SECRET = "vl3i44foo7pwucxtgzfbhorhjk7ywnxp"

kite = KiteConnect(api_key=API_KEY)

# Generate login URL
login_url = kite.login_url()
print(f"Visit this URL to authenticate: {login_url}")

# After visiting URL and getting request_token, use it here:
# request_token = "your_request_token_here"
# data = kite.generate_session(request_token, api_secret=API_SECRET)
# print(f"Access Token: {data['access_token']}")