import requests

# Load from .env
with open('.env') as f:
    for line in f:
        if line.startswith('OPENROUTER_API_KEY='):
            api_key = line.split('=', 1)[1].strip()
            break

# Test DeepSeek R1 variants
models = [
    "deepseek/deepseek-r1:free",
    "deepseek/deepseek-r1-distill-llama-70b:free",
    "deepseek/deepseek-chat:free",
]

print(f"Testing API key: {api_key[:20]}...")
print()

for model in models:
    print(f"Testing {model}...")
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": "Say hello"}],
                "max_tokens": 100,
            },
            timeout=30,
        )
        
        if response.status_code == 200:
            print(f"  OK - Working!")
            print(f"  Response: {response.json()['choices'][0]['message']['content'][:50]}")
        else:
            print(f"  FAIL ({response.status_code}) - {response.json().get('error', {}).get('message', 'Unknown')[:80]}")
    except Exception as e:
        print(f"  ERROR - {str(e)[:80]}")
    print()



