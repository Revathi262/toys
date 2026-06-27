import razorpay
import hmac
import hashlib
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponseBadRequest
from django.conf import settings
from django.contrib import messages
from orders.models import Order
from .models import Payment


def get_razorpay_client():
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )


@login_required
def razorpay_checkout(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Amount in paise (multiply by 100)
    amount_paise = int(order.total_price * 100)

    client = get_razorpay_client()
    razorpay_order = client.order.create({
        'amount':   amount_paise,
        'currency': 'INR',
        'receipt':  f'order_{order.id}',
        'notes': {
            'order_id':  str(order.id),
            'user_id':   str(request.user.id),
        }
    })

    # Save payment record
    payment, _ = Payment.objects.get_or_create(order=order, user=request.user, defaults={'amount': order.total_price})
    payment.razorpay_order_id = razorpay_order['id']
    payment.status = 'pending'
    payment.amount = order.total_price
    payment.save()

    return render(request, 'payment/razorpay.html', {
        'order':           order,
        'payment':         payment,
        'razorpay_order':  razorpay_order,
        'razorpay_key':    settings.RAZORPAY_KEY_ID,
        'amount_paise':    amount_paise,
        'user_name':       request.user.get_full_name(),
        'user_email':      request.user.email,
        'user_phone':      order.phone,
    })


@csrf_exempt
def payment_callback(request):
    """Razorpay redirects here after payment attempt."""
    if request.method != 'POST':
        return HttpResponseBadRequest()

    razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
    razorpay_order_id   = request.POST.get('razorpay_order_id', '')
    razorpay_signature  = request.POST.get('razorpay_signature', '')

    try:
        payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
    except Payment.DoesNotExist:
        messages.error(request, "Payment record not found.")
        return redirect('products:list')

    # Verify signature
    key_secret = settings.RAZORPAY_KEY_SECRET.encode()
    msg = f"{razorpay_order_id}|{razorpay_payment_id}".encode()
    generated_signature = hmac.new(key_secret, msg, hashlib.sha256).hexdigest()

    if generated_signature == razorpay_signature:
        # Payment verified
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature  = razorpay_signature
        payment.status = 'captured'
        payment.save()

        order = payment.order
        order.is_paid      = True
        order.status       = 'confirmed'
        order.payment_id   = razorpay_payment_id
        order.save()

        messages.success(request, f"Payment successful! Order #{order.id} confirmed. 🎉")
        return redirect('orders:confirmation', order_id=order.id)
    else:
        payment.status = 'failed'
        payment.save()
        messages.error(request, "Payment verification failed. Please contact support.")
        return redirect('payments:failed', order_id=payment.order.id)


@csrf_exempt
def razorpay_webhook(request):
    """Razorpay server-to-server webhook for reliability."""
    if request.method != 'POST':
        return HttpResponseBadRequest()

    webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET.encode()
    payload       = request.body
    signature     = request.headers.get('X-Razorpay-Signature', '')

    generated = hmac.new(webhook_secret, payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(generated, signature):
        return JsonResponse({'status': 'invalid signature'}, status=400)

    event = json.loads(payload)
    event_type = event.get('event')

    if event_type == 'payment.captured':
        payment_entity = event['payload']['payment']['entity']
        razorpay_order_id = payment_entity.get('order_id')
        try:
            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
            if payment.status != 'captured':
                payment.razorpay_payment_id = payment_entity['id']
                payment.status = 'captured'
                payment.save()
                payment.order.is_paid = True
                payment.order.status  = 'confirmed'
                payment.order.save()
        except Payment.DoesNotExist:
            pass

    elif event_type == 'payment.failed':
        payment_entity = event['payload']['payment']['entity']
        razorpay_order_id = payment_entity.get('order_id')
        try:
            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
            payment.status = 'failed'
            payment.save()
        except Payment.DoesNotExist:
            pass

    return JsonResponse({'status': 'ok'})


@login_required
def payment_failed(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'payment/failed.html', {'order': order})


@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return redirect('orders:confirmation', order_id=order.id)