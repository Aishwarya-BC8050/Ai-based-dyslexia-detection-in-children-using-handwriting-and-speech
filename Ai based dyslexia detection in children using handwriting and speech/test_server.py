import requests
import json

def test_server():
    base_url = 'http://127.0.0.1:5000'
    
    print("Testing server endpoints...")
    
    # Test 1: Check if server is running
    try:
        response = requests.get(f'{base_url}/')
        print(f"1. Home page: {response.status_code}")
    except:
        print("1. Home page: Cannot connect to server!")
        return
    
    # Test 2: Check debug endpoint
    try:
        response = requests.get(f'{base_url}/debug')
        print(f"2. Debug endpoint: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"2. Debug endpoint error: {e}")
    
    # Test 3: Check test endpoint
    try:
        response = requests.get(f'{base_url}/api/test-endpoint')
        print(f"3. Test endpoint: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"3. Test endpoint error: {e}")
    
    # Test 4: Check analyze endpoint with GET (should fail or give info)
    try:
        response = requests.get(f'{base_url}/api/analyze/multimodal')
        print(f"4. Analyze endpoint (GET): {response.status_code}")
    except Exception as e:
        print(f"4. Analyze endpoint error: {e}")

if __name__ == '__main__':
    test_server()