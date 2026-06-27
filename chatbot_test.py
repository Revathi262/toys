# Terminal-l itha run pannunga:
# python chatbot_test.py

import urllib.request
import urllib.error
import json
import os

# .env la irukka API key manual-a enter pannunga
API_KEY = input("Enter your Anthropic API key: ").strip()

models_to_try = [
    'claude-haiku-4-5-20251001',     # ✅ Latest Haiku 4.5
    'claude-3-5-haiku-20241022',     # ✅ Haiku 3.5
    'claude-3-haiku-20240307',       # ✅ Haiku 3
]
for model in models_to_try:
    print(f"\nTrying model: {model}")
    try:
        payload = json.dumps({
            'model': model,
            'max_tokens': 100,
            'messages': [{'role': 'user', 'content': 'Say hello'}],
        }).encode('utf-8')

        req = urllib.request.Request(
            'https://api.anthropic.com/v1/messages',
            data=payload,
            headers={
                'Content-Type': 'application/json',
                'x-api-key': API_KEY,
                'anthropic-version': '2023-06-01',
            },
            method='POST'
        )

        with urllib.request.urlopen(req, timeout=30) as res:
            result = json.loads(res.read().decode('utf-8'))
            print(f"✅ SUCCESS! Model {model} works!")
            print(f"Reply: {result['content'][0]['text']}")
            break

    except urllib.error.HTTPError as e:
        error = e.read().decode('utf-8')
        print(f"❌ Error {e.code}: {error}")
    except Exception as e:
        print(f"❌ Exception: {e}")