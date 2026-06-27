# =====================================================
# File: toyshop/orders/signals.py
# =====================================================

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from .models import Order
from utils.sms_service import (
    send_sms, send_whatsapp, format_phone,
    sms_order_confirmed, sms_order_shipped,
    sms_order_delivered, sms_order_cancelled,
    whatsapp_order_confirmed, whatsapp_order_shipped,
    whatsapp_order_delivered, whatsapp_order_cancelled,
)

_order_prev_status = {}


@receiver(pre_save, sender=Order)
def track_order_status(sender, instance, **kwargs):
    """Status change track பண்றோம்"""
    if instance.pk:
        try:
            _order_prev_status[instance.pk] = Order.objects.get(pk=instance.pk).status
        except Order.DoesNotExist:
            pass


@receiver(post_save, sender=Order)
def send_order_notifications(sender, instance, created, **kwargs):
    phone      = format_phone(instance.phone)
    base_url   = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
    order_url  = f"{base_url}/orders/{instance.id}/"
    invoice_url = f"{base_url}/orders/{instance.id}/invoice/"

    # ── New Order Created ─────────────────────────────
    if created:
        # 1. SMS
        send_sms(phone, sms_order_confirmed(instance))

        # 2. WhatsApp
        send_whatsapp(phone, whatsapp_order_confirmed(instance))

        # 3. Email
        if instance.user and instance.user.email:
            _send_confirmation_email(instance, order_url, invoice_url)

        return

    # ── Status Changed ────────────────────────────────
    prev = _order_prev_status.get(instance.pk)
    curr = instance.status

    if prev and prev != curr:

        if curr == 'shipped':
            send_sms(phone, sms_order_shipped(instance))
            send_whatsapp(phone, whatsapp_order_shipped(instance))

        elif curr == 'delivered':
            send_sms(phone, sms_order_delivered(instance))
            send_whatsapp(phone, whatsapp_order_delivered(instance))

        elif curr == 'cancelled':
            send_sms(phone, sms_order_cancelled(instance))
            send_whatsapp(phone, whatsapp_order_cancelled(instance))

    _order_prev_status.pop(instance.pk, None)


def _send_confirmation_email(order, order_url, invoice_url):
    """HTML confirmation email"""
    name  = order.full_name
    email = order.user.email

    items_html = ''.join([
        f"<tr>"
        f"<td style='padding:8px;'>{item.product_name}</td>"
        f"<td style='padding:8px;text-align:center;'>x{item.quantity}</td>"
        f"<td style='padding:8px;text-align:right;font-weight:600;'>Rs.{item.total}</td>"
        f"</tr>"
        for item in order.items.all()
    ])

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
      <div style="background:#f97316;padding:24px;text-align:center;">
        <h1 style="color:#fff;margin:0;">🧸 ToyShop</h1>
        <p style="color:rgba(255,255,255,.9);margin:4px 0 0;">Order Confirmed!</p>
      </div>
      <div style="padding:24px;">
        <h2 style="color:#1a1a2e;">Hi {name}! 🎉</h2>
        <p style="color:#6b7280;">Your order has been confirmed.</p>
        <div style="background:#f9fafb;border-radius:12px;padding:16px;margin:16px 0;border:1px solid #e5e7eb;">
          <table width="100%" cellpadding="6">
            <tr><td style="color:#6b7280;font-size:13px;">Order ID</td>
                <td style="font-weight:700;text-align:right;">#{order.id}</td></tr>
            <tr><td style="color:#6b7280;font-size:13px;">Payment</td>
                <td style="text-align:right;">{order.get_payment_method_display()}</td></tr>
            <tr><td style="color:#6b7280;font-size:13px;">Status</td>
                <td style="text-align:right;">
                  <span style="background:#d1fae5;color:#065f46;padding:2px 10px;border-radius:99px;font-size:12px;font-weight:600;">
                    {order.get_status_display()}
                  </span></td></tr>
            <tr style="border-top:1px solid #e5e7eb;">
              <td style="font-weight:700;padding-top:10px;">Total</td>
              <td style="font-weight:800;font-size:18px;text-align:right;color:#f97316;padding-top:10px;">
                Rs.{order.total_price}</td>
            </tr>
          </table>
        </div>
        <h3 style="color:#1a1a2e;">Items Ordered</h3>
        <table width="100%" cellpadding="6" style="border-collapse:collapse;font-size:13px;">
          <tr style="background:#f97316;color:#fff;">
            <td style="padding:8px;font-weight:600;">Product</td>
            <td style="padding:8px;text-align:center;font-weight:600;">Qty</td>
            <td style="padding:8px;text-align:right;font-weight:600;">Total</td>
          </tr>
          {items_html}
        </table>
        <div style="text-align:center;margin:24px 0;">
          <a href="{order_url}"
             style="display:inline-block;background:#1a1a2e;color:#fff;
                    padding:12px 24px;border-radius:8px;text-decoration:none;
                    font-weight:600;margin:6px;">📦 View Order</a>
          <a href="{invoice_url}"
             style="display:inline-block;background:#f97316;color:#fff;
                    padding:12px 24px;border-radius:8px;text-decoration:none;
                    font-weight:600;margin:6px;">📄 Download Invoice</a>
        </div>
      </div>
      <div style="background:#1a1a2e;padding:16px;text-align:center;">
        <p style="color:#9ca3af;font-size:12px;margin:0;">
          🧸 ToyShop | support@toyshop.in | 1800-TOY-SHOP
        </p>
      </div>
    </div>
    """

    try:
        msg = EmailMultiAlternatives(
            subject=f"ToyShop — Order #{order.id} Confirmed! 🎉",
            body=f"Order #{order.id} confirmed. Total: Rs.{order.total_price}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[email]
        )
        msg.attach_alternative(html, "text/html")
        msg.send(fail_silently=True)
    except Exception as e:
        print(f"Email error: {e}")