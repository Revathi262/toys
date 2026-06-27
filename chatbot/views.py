import json
import time
import urllib.request
import urllib.error

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from products.models import Product, Category


MODELS = [
    "meta-llama/llama-3.3-70b-instruct:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nousresearch/hermes-3-llama-3.1-405b:free",
    "nvidia/nemotron-nano-9b-v2:free",
    "qwen/qwen3-coder:free",
]

def get_shop_context():

    try:
        categories = Category.objects.filter(
            parent=None
        ).values_list('name', flat=True)

        featured = Product.objects.filter(
            is_featured=True,
            is_active=True
        ).values(
            'name',
            'price',
            'age_range'
        )[:5]

        featured_text = "\n".join([
            f"- {p['name']} (Age: {p['age_range']}) - Rs.{p['price']}"
            for p in featured
        ])

        cats = ", ".join(categories)

    except Exception:

        featured_text = "Various toys available"
        cats = "Baby Toys, STEM Toys, Educational Toys"

    return f"""
You are ToyBot 🧸, a friendly assistant for ToyShop.

ABOUT TOYSHOP:
- Safe toys for kids
- Free shipping above Rs.499
- Easy 7-day returns
- Payment via UPI, Cards, COD
- Categories: {cats}

FEATURED PRODUCTS:
{featured_text}

RULES:
- Help customers choose toys by age
- Keep replies short
- Be friendly
- Use Tamil if user types Tamil
"""


def call_openrouter(api_key, model, messages):

    payload = json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": 300,
        "temperature": 0.7
    }).encode("utf-8")

    request = urllib.request.Request(
        url="https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:

        result = json.loads(
            response.read().decode("utf-8")
        )

    return result["choices"][0]["message"]["content"]


@csrf_exempt
@require_POST
def chat(request):

    try:

        data = json.loads(request.body)

        message = data.get("message", "").strip()
        history = data.get("history", [])

        if not message:

            return JsonResponse({
                "reply": "Please type a message."
            })

        api_key = settings.OPENROUTER_API_KEY

        if not api_key:

            return JsonResponse({
                "reply": "OpenRouter API key missing."
            })

        print("OPENROUTER CONNECTED")

        # Build chat history
        messages = [
            {
                "role": "system",
                "content": get_shop_context()
            }
        ]

        for msg in history[-10:]:

            if msg.get("role") in ["user", "assistant"]:

                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        messages.append({
            "role": "user",
            "content": message
        })

        # Try each model
        for model in MODELS:

            print(f"TRYING MODEL: {model}")

            for attempt in range(2):

                try:

                    reply = call_openrouter(
                        api_key,
                        model,
                        messages
                    )

                    print(f"SUCCESS: {model}")

                    return JsonResponse({
                        "reply": reply
                    })

                except urllib.error.HTTPError as e:

                    error_body = e.read().decode("utf-8")

                    print(f"HTTP ERROR {e.code}")
                    print(error_body)

                    # Too many requests
                    if e.code == 429:

                        wait = 3 ** attempt

                        print(f"Waiting {wait} seconds")

                        time.sleep(wait)

                        continue

                    # Invalid API key
                    elif e.code == 401:

                        return JsonResponse({
                            "reply": "Invalid OpenRouter API key."
                        })

                    else:
                        continue

                except urllib.error.URLError as e:

                    print("URL ERROR:", str(e))

                    continue

                except Exception as e:

                    print("MODEL ERROR:", str(e))

                    continue

        return JsonResponse({
            "reply": "All AI models are busy now. Try again later."
        })

    except json.JSONDecodeError:

        return JsonResponse({
            "reply": "Invalid request."
        })

    except Exception as e:

        print("CHAT ERROR:", str(e))

        return JsonResponse({
            "reply": f"Server Error: {str(e)}"
        })


def chatbot_page(request):

    return render(
        request,
        'chatbot/chat.html'
    )