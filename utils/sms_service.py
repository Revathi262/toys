
# =====================================================
# File: toyshop/utils/sms_service.py
# =====================================================

from twilio.rest import Client
from django.conf import settings


def get_client():
    return Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


def format_phone(phone):
    """'9876543210' → '+919876543210'"""
    phone = str(phone).strip().replace(' ', '').replace('-', '')
    if phone.startswith('0'):
        phone = phone[1:]
    if not phone.startswith('+'):
        phone = '+91' + phone
    return phone


# ── SMS ───────────────────────────────────────────────

def send_sms(to_number, message):
    print(f"Trying SMS to: {to_number}")  # ← add
    print(f"From: {settings.TWILIO_PHONE_NUMBER}")  # ← add
    print(f"SID: {settings.TWILIO_ACCOUNT_SID[:10]}")  # ← add
    try:
        client = get_client()
        msg = client.messages.create(
            body=message,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=to_number
        )
        print(f"SMS sent: {msg.sid}")
        return True, msg.sid
    except Exception as e:
        print(f"SMS Error: {e}")
        return False, str(e)


# ── WhatsApp ──────────────────────────────────────────

def send_whatsapp(to_number, message):
    try:
        client = get_client()
        msg = client.messages.create(
            body=message,
            from_=f'whatsapp:{settings.TWILIO_WHATSAPP_NUMBER}',
            to=f'whatsapp:{to_number}'
        )
        print(f"WhatsApp sent: {msg.sid}")
        return True, msg.sid
    except Exception as e:
        print(f"WhatsApp Error: {e}")
        return False, str(e)


# ── SMS Templates ─────────────────────────────────────

def sms_order_confirmed(order):
    return (
        f"Hi {order.full_name}!\n"
        f"ToyShop Order #{order.id} confirmed!\n"
        f"Total: Rs.{order.total_price}\n"
        f"Payment: {order.get_payment_method_display()}\n"
        f"We'll notify when shipped!\n"
        f"- ToyShop"
    )

def sms_order_shipped(order):
    return (
        f"Hi {order.full_name}!\n"
        f"Order #{order.id} shipped!\n"
        f"Expected delivery: 2-3 days.\n"
        f"- ToyShop"
    )

def sms_order_delivered(order):
    return (
        f"Hi {order.full_name}!\n"
        f"Order #{order.id} delivered!\n"
        f"Hope your child loves it! 🧸\n"
        f"- ToyShop"
    )

def sms_order_cancelled(order):
    return (
        f"Hi {order.full_name},\n"
        f"Order #{order.id} cancelled.\n"
        f"Refund in 5-7 days.\n"
        f"Help: 1800-TOY-SHOP\n"
        f"- ToyShop"
    )


# ── WhatsApp Templates ────────────────────────────────

def whatsapp_order_confirmed(order):
    items = '\n'.join([
        f"  • {item.product_name} x{item.quantity} — Rs.{item.total}"
        for item in order.items.all()
    ])
    return (
        f"🧸 *ToyShop — Order Confirmed!*\n\n"
        f"Hi {order.full_name}! 🎉\n\n"
        f"*Order ID:* #{order.id}\n"
        f"*Payment:* {order.get_payment_method_display()}\n"
        f"*Status:* {order.get_status_display()}\n\n"
        f"*Items:*\n{items}\n\n"
        f"*Total:* Rs.{order.total_price}\n\n"
        f"*Deliver to:*\n"
        f"{order.address_line1}, {order.city} - {order.pincode}\n\n"
        f"We'll notify when shipped! 🚚\n"
        f"_ToyShop | 1800-TOY-SHOP_"
    )

def whatsapp_order_shipped(order):
    return (
        f"🚚 *ToyShop — Order Shipped!*\n\n"
        f"Hi {order.full_name}!\n\n"
        f"Order *#{order.id}* is on its way!\n"
        f"Expected delivery: *2-3 days*\n\n"
        f"_ToyShop Team_ 🧸"
    )

def whatsapp_order_delivered(order):
    return (
        f"📦 *ToyShop — Delivered!*\n\n"
        f"Hi {order.full_name}!\n\n"
        f"Order *#{order.id}* delivered! 🎉\n"
        f"Hope your little one loves it! 🧸\n\n"
        f"_Thank you! — ToyShop_"
    )

def whatsapp_order_cancelled(order):
    return (
        f"❌ *ToyShop — Order Cancelled*\n\n"
        f"Hi {order.full_name},\n\n"
        f"Order *#{order.id}* cancelled.\n"
        f"Refund in *5-7 days*.\n\n"
        f"Help: 1800-TOY-SHOP\n"
        f"_ToyShop Team_"
    )