#!/usr/bin/env python3
"""
ClickUp Authentication Helper
Run this script to get your ClickUp access token
"""

import webbrowser
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time

class AuthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/callback'):
            # Parse the authorization code
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            
            if 'code' in params:
                self.server.auth_code = params['code'][0]
                
                # Send success response
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                success_html = """
                <html>
                <body>
                    <h1>✅ Authorization Successful!</h1>
                    <p>You can close this window and return to your terminal.</p>
                    <script>setTimeout(function(){window.close();}, 3000);</script>
                </body>
                </html>
                """
                self.wfile.write(success_html.encode())
            else:
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                error_html = """
                <html>
                <body>
                    <h1>❌ Authorization Failed!</h1>
                    <p>No authorization code received.</p>
                </body>
                </html>
                """
                self.wfile.write(error_html.encode())
    
    def log_message(self, format, *args):
        # Suppress log messages
        return

def get_clickup_token():
    """Get ClickUp access token through OAuth flow"""
    
    # ClickUp OAuth parameters
    client_id = "AAE8IB68XOS2Z90DKE9BYZ2O07IN1RUJ"
    redirect_uri = "http://localhost:8080/callback"
    
    # Build authorization URL
    auth_url = f"https://app.clickup.com/api?client_id={client_id}&redirect_uri={redirect_uri}&response_type=code"
    
    print("🔐 ClickUp Authentication")
    print("=" * 50)
    print("1. Opening ClickUp authorization page...")
    print("2. Please authorize the application")
    print("3. You'll be redirected back automatically")
    print("")
    
    # Start local server
    server = HTTPServer(('localhost', 8080), AuthHandler)
    server.auth_code = None
    
    # Start server in background
    server_thread = threading.Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    # Open browser
    webbrowser.open(auth_url)
    
    # Wait for authorization
    print("⏳ Waiting for authorization...")
    timeout = 300  # 5 minutes
    start_time = time.time()
    
    while server.auth_code is None:
        if time.time() - start_time > timeout:
            print("❌ Authorization timeout!")
            break
        time.sleep(1)
    
    server.shutdown()
    
    if server.auth_code:
        print("✅ Authorization successful!")
        print(f"📋 Authorization Code: {server.auth_code}")
        print("")
        print("💡 Now you can use this code with Claude:")
        print("   Ask Claude to 'exchange the ClickUp authorization code for a token'")
        print(f"   Authorization code: {server.auth_code}")
    else:
        print("❌ Authorization failed or timed out")

if __name__ == "__main__":
    get_clickup_token()
