import httpx
import json

url = "https://router.huggingface.co/hf-inference/models/sentence-transformers/all-MiniLM-L6-v2"
headers = {"Authorization": "Bearer YOUR_HF_TOKEN", "Content-Type": "application/json"}

def test_payload(name, payload):
    print(f"Testing {name}...")
    try:
        r = httpx.post(url, headers=headers, json=payload, timeout=10)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.text[:300]}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 20)

test_payload("Wrapped in inputs", {"inputs": ["test"]})
test_payload("Raw list", ["test"])
test_payload("OpenAI-like", {"input": ["test"], "model": "sentence-transformers/all-MiniLM-L6-v2"})
