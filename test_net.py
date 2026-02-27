import requests
import time

url = "https://www.babycenter.com/pregnancy"
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

print(f"Testing GET {url}...")
try:
    start = time.time()
    resp = requests.get(url, headers=headers, timeout=10)
    end = time.time()
    print(f"Status: {resp.status_code}")
    print(f"Time: {end - start:.2f}s")
    print(f"Content length: {len(resp.text)}")
except Exception as e:
    print(f"Error: {e}")
except KeyboardInterrupt:
    print("Caught KeyboardInterrupt!")
