import httpx
import json

def test_model(model_id):
    url = f"https://router.huggingface.co/hf-inference/models/{model_id}"
    headers = {"Authorization": "Bearer YOUR_HF_TOKEN", "Content-Type": "application/json"}
    print(f"Testing {model_id}...")
    
    payloads = [
        ("Inputs wrapped", {"inputs": ["test"]}),
        ("Raw list", ["test"]),
        ("Wrapped Dict", {"inputs": {"sentences": ["test"]}})
    ]
    
    for name, p in payloads:
        try:
            r = httpx.post(url, headers=headers, json=p, timeout=10)
            print(f"  {name}: {r.status_code}")
            if r.status_code == 200:
                data = r.json()
                print(f"  Success! Dim: {len(data[0]) if isinstance(data, list) and isinstance(data[0], list) else 'Unknown'}")
                return True
            else:
                print(f"  Fail: {r.text[:100]}")
        except Exception as e:
            print(f"  Error: {e}")
    return False

test_model("sentence-transformers/all-MiniLM-L6-v2")
test_model("BAAI/bge-small-en-v1.5")
