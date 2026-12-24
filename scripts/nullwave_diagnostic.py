#!/usr/bin/env python3
"""
NULLWAVE Diagnostic Tool
Checks what endpoints and features are actually available
"""

import requests
import json
import sys

def check_nullwave_api(port=8765):
    """Check all possible NULLWAVE API endpoints"""
    base_url = f"http://127.0.0.1:{port}"
    
    print(f"🔍 Checking NULLWAVE on port {port}")
    print("=" * 60)
    
    # First check if server is running
    try:
        response = requests.get(base_url, timeout=3)
        print(f"✅ Server responding: HTTP {response.status_code}")
        print(f"   Title: {response.text[:100].split('<title>')[1].split('</title>')[0] if '<title>' in response.text[:100] else 'No title found'}")
    except:
        print(f"❌ Server not responding on port {port}")
        return False
    
    print("\n📋 Checking API endpoints:")
    print("-" * 40)
    
    # Test common NULLWAVE endpoints
    endpoints = [
        ("/", "Root"),
        ("/api/status", "Status API"),
        ("/api/marauder", "Marauder API"),
        ("/api/health", "Health API"),
        ("/api/clients", "Clients API"),
        ("/api/attacks", "Attacks API"),
        ("/api/handshakes", "Handshakes API"),
        ("/api/console", "Console API"),
        ("/api/device-health", "Device Health"),
        ("/api/wireless-events", "Wireless Events"),
        ("/api/arp-stats", "ARP Stats"),
        ("/dashboard", "Dashboard"),
        ("/control", "Control Panel"),
        ("/logs", "Logs"),
        ("/serial", "Serial Control")
    ]
    
    available_endpoints = []
    
    for endpoint, description in endpoints:
        try:
            response = requests.get(base_url + endpoint, timeout=2)
            status = response.status_code
            
            if status == 200:
                print(f"✅ {endpoint:30} {description:20} HTTP 200")
                available_endpoints.append(endpoint)
            elif status == 404:
                print(f"❌ {endpoint:30} {description:20} NOT FOUND")
            elif status == 403:
                print(f"⚠️  {endpoint:30} {description:20} FORBIDDEN (exists but unauthorized)")
                available_endpoints.append(endpoint)
            else:
                print(f"⚠️  {endpoint:30} {description:20} HTTP {status}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ {endpoint:30} {description:20} CONNECTION REFUSED")
        except Exception as e:
            print(f"⚠️  {endpoint:30} {description:20} Error: {e}")
    
    print("\n📊 Available endpoints for handshake monitoring:")
    print("-" * 40)
    
    if "/api/handshakes" in available_endpoints:
        print("✅ /api/handshakes - Ready for handshake monitoring!")
        
        # Try to get actual handshake data
        try:
            response = requests.get(base_url + "/api/handshakes", timeout=3)
            if response.status_code == 200:
                data = response.json()
                print(f"   Handshakes captured: {data.get('total', 0)}")
                if data.get('captures'):
                    for hs in data['captures'][:3]:  # Show first 3
                        print(f"   - {hs.get('ssid', 'Unknown')} ({hs.get('client', 'Unknown MAC')})")
        except:
            pass
            
    else:
        print("❌ /api/handshakes - Not implemented")
        print("   You need to add this endpoint to NULLWAVE")
    
    if "/api/clients" in available_endpoints:
        print("✅ /api/clients - Client monitoring available")
    else:
        print("❌ /api/clients - Client monitoring not available")
    
    if "/api/attacks" in available_endpoints:
        print("✅ /api/attacks - Attack control available")
    else:
        print("❌ /api/attacks - Attack control not available")
    
    print("\n🚀 Quick fix options:")
    print("-" * 40)
    
    if "/api/handshakes" not in available_endpoints:
        print("1. Add /api/handshakes endpoint to your NULLWAVE server")
        print("   Location: Look for do_GET() method in nullwave.py")
    
    if "/api/clients" not in available_endpoints:
        print("2. Add client monitoring methods to MarauderLink class")
    
    if "/api/attacks" not in available_endpoints:
        print("3. Add attack control endpoints")
    
    print("\n💡 Temporary solution:")
    print("   Use the ESP32 Marauder web interface directly:")
    print("   http://192.168.4.1 (if ESP32 WiFi is enabled)")
    
    return available_endpoints

def check_marauder_web_interface():
    """Check if ESP32 Marauder web interface is accessible"""
    print("\n📡 Checking ESP32 Marauder web interface...")
    print("-" * 40)
    
    # Common Marauder IPs
    marauder_ips = [
        "192.168.4.1",
        "10.0.0.1",
        "172.20.10.1"
    ]
    
    for ip in marauder_ips:
        try:
            response = requests.get(f"http://{ip}", timeout=3)
            if response.status_code == 200:
                if "marauder" in response.text.lower() or "esp32" in response.text.lower():
                    print(f"✅ Marauder web interface found at: http://{ip}")
                    print(f"   Title: {response.text[:200].split('<title>')[1].split('</title>')[0] if '<title>' in response.text[:200] else 'Marauder'}")
                    
                    # Check for handshake capture
                    if "handshake" in response.text.lower() or "capture" in response.text.lower():
                        print("   ⭐ Handshake capture feature detected!")
                    
                    return ip
        except:
            continue
    
    print("❌ Marauder web interface not found")
    return None

def test_direct_serial_commands():
    """Test direct serial commands for handshake capture"""
    print("\n🔌 Direct serial command testing:")
    print("-" * 40)
    
    commands = [
        "start_capture",
        "capture_handshake",
        "get_captures",
        "ls /sd/captures",
        "show_handshakes"
    ]
    
    print("Connect to ESP32 serial and try these commands:")
    for cmd in commands:
        print(f"   Serial: {cmd}")
    
    print("\nIf you have serial access, try:")
    print("   1. start_capture -c 6 -b AA:BB:CC:DD:EE:FF")
    print("   2. Then run deauth flood")
    print("   3. Check: ls /sd/captures/")

def main():
    import argparse
    parser = argparse.ArgumentParser(description='NULLWAVE Diagnostic Tool')
    parser.add_argument('--port', type=int, default=8765, help='NULLWAVE port')
    parser.add_argument('--check-marauder', action='store_true', help='Check ESP32 Marauder web interface')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("NULLWAVE HANDHSHAKE DIAGNOSTIC TOOL")
    print("=" * 60)
    
    # Check NULLWAVE API
    available = check_nullwave_api(args.port)
    
    # Check Marauder if requested
    if args.check_marauder:
        check_marauder_web_interface()
    
    # Test direct commands
    test_direct_serial_commands()
    
    print("\n🎯 SUMMARY:")
    print("-" * 40)
    
    if "/api/handshakes" in available:
        print("✅ You can monitor handshakes via API")
        print("   Use: curl http://127.0.0.1:{}/api/handshakes".format(args.port))
    else:
        print("❌ Handshake API not available")
        print("   You need to implement the endpoints first")
    
    print("\n🚀 NEXT STEPS:")
    if "/api/handshakes" not in available:
        print("1. Add handshake endpoints to NULLWAVE")
        print("2. Or use ESP32 web interface directly")
        print("3. Or use serial commands")
    
    print("\n🛠️  For immediate handshake viewing:")
    print("   - Connect to ESP32 serial console")
    print("   - Run: start_capture")
    print("   - Run deauth flood")
    print("   - Check: ls /sd/captures/")

if __name__ == "__main__":
    main()