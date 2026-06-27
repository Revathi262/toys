from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from cart.cart import Cart
from coupons.models import Coupon
from coupons.models import CouponUsage
from .models import Order, OrderItem
from .forms import CheckoutForm
import io
from django.http import FileResponse

from django.shortcuts import get_object_or_404
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from .models import Order


@login_required
def checkout(request):
    cart = Cart(request)
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect('cart:detail')

    # Coupon
    coupon, discount = None, 0
    coupon_id = request.session.get('coupon_id')
    if coupon_id:
        try:
            coupon = Coupon.objects.get(
                id=coupon_id, active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now()
            )
            discount = coupon.compute_discount(cart.get_total_price())  # FIXED
        except Coupon.DoesNotExist:
            pass

    subtotal       = cart.get_total_price()
    shipping       = 0 if (subtotal - discount) >= 499 else 49
    total          = subtotal - discount + shipping

    if request.method == 'POST':
        form = CheckoutForm(request.POST, user=request.user)
        if form.is_valid():
            d = form.cleaned_data
            order = Order.objects.create(
                user           = request.user,
                full_name      = d['full_name'],
                phone          = d['phone'],
                address_line1  = d['address_line1'],
                address_line2  = d.get('address_line2', ''),
                city           = d['city'],
                state          = d['state'],
                pincode        = d['pincode'],
                payment_method = d['payment_method'],
                gift_wrap      = d.get('gift_wrap', False),
                notes          = d.get('notes', ''),
                subtotal       = subtotal,
                discount       = discount,
                shipping_charge= shipping,
                total_price    = total,
                coupon_code    = coupon.code if coupon else '',
            )

            for item in cart:
                OrderItem.objects.create(
                    order         = order,
                    product       = item['product'],
                    product_name  = item['product'].name,
                    product_price = item['price'],
                    quantity      = item['quantity'],
                )
                # Deduct stock
                item['product'].stock -= item['quantity']
                item['product'].save()

            # Record coupon usage
            if coupon:
                CouponUsage.objects.create(
                    coupon=coupon,
                    user=request.user,
                    order_id=order.id,
                )
                coupon.times_used += 1
                coupon.save(update_fields=['times_used'])

            cart.clear()
            request.session['coupon_id'] = None

            if d['payment_method'] == 'cod':
                order.status  = 'confirmed'
                order.save()
                messages.success(request, f"Order #{order.id} placed successfully! 🎉")
                return redirect('orders:confirmation', order_id=order.id)
            else:
                return redirect('payments:razorpay_checkout', order_id=order.id)
    else:
        form = CheckoutForm(user=request.user)

    return render(request, 'orders/checkout.html', {
        'form': form,
        'cart': cart,
        'coupon': coupon,
        'discount': discount,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': total,
    })


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/confirmation.html', {'order': order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'orders/list.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/detail.html', {'order': order})


@login_required
def order_cancel(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status in ('pending', 'confirmed'):
        order.status = 'cancelled'
        order.save()
        # Restore stock
        for item in order.items.all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save()
        messages.success(request, f"Order #{order.id} has been cancelled.")
    else:
        messages.error(request, "This order cannot be cancelled.")
    return redirect('orders:detail', order_id=order.id)


# Add this to orders/views.py




@login_required
def download_invoice(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    styles = getSampleStyleSheet()
    elements = []

    # ── Custom Styles ──────────────────────────────────────
    title_style = ParagraphStyle('Title',
        fontSize=22, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#f97316'), spaceAfter=2)

    subtitle_style = ParagraphStyle('Subtitle',
        fontSize=10, fontName='Helvetica',
        textColor=colors.HexColor('#6b7280'), spaceAfter=4)

    heading_style = ParagraphStyle('Heading',
        fontSize=11, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1a1a2e'), spaceAfter=4)

    normal_style = ParagraphStyle('Normal2',
        fontSize=9, fontName='Helvetica',
        textColor=colors.HexColor('#374151'), spaceAfter=2)

    right_style = ParagraphStyle('Right',
        fontSize=9, fontName='Helvetica',
        textColor=colors.HexColor('#374151'),
        alignment=TA_RIGHT)

    # ── Header: Logo + Invoice Title ───────────────────────
    header_data = [
        [
            Paragraph('<font size="20" color="#f97316"><b>🧸 ToyShop</b></font>', styles['Normal']),
            Paragraph(f'<font size="18" color="#1a1a2e"><b>INVOICE</b></font>', ParagraphStyle('R', alignment=TA_RIGHT, fontSize=18, fontName='Helvetica-Bold'))
        ],
        [
            Paragraph('<font size="9" color="#6b7280">Best Toys for Kids in India<br/>support@toyshop.in | 1800-TOY-SHOP</font>', styles['Normal']),
            Paragraph(f'<font size="9" color="#6b7280">Invoice #: INV-{order.id:05d}<br/>Date: {order.created_at.strftime("%d %B %Y")}</font>',
                      ParagraphStyle('R2', alignment=TA_RIGHT, fontSize=9))
        ]
    ]
    header_table = Table(header_data, colWidths=[90*mm, 80*mm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(header_table)
    elements.append(HRFlowable(width='100%', thickness=2, color=colors.HexColor('#f97316'), spaceAfter=10))

    # ── Bill To + Order Info ───────────────────────────────
    bill_data = [
        [
            Paragraph('<b>Bill To:</b>', heading_style),
            Paragraph('<b>Order Details:</b>', heading_style)
        ],
        [
            Paragraph(f'{order.full_name}<br/>{order.address_line1}'
                      f'{"<br/>" + order.address_line2 if order.address_line2 else ""}'
                      f'<br/>{order.city}, {order.state} - {order.pincode}'
                      f'<br/>Phone: {order.phone}', normal_style),
            Paragraph(
                f'Order ID: <b>#{order.id}</b><br/>'
                f'Order Date: {order.created_at.strftime("%d %b %Y, %I:%M %p")}<br/>'
                f'Payment: {order.get_payment_method_display()}<br/>'
                f'Status: <b>{order.get_status_display()}</b><br/>'
                f'{"Coupon: " + order.coupon_code if order.coupon_code else ""}',
                normal_style
            )
        ]
    ]
    bill_table = Table(bill_data, colWidths=[90*mm, 80*mm])
    bill_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    elements.append(bill_table)
    elements.append(Spacer(1, 8*mm))

    # ── Items Table ────────────────────────────────────────
    item_data = [
        ['#', 'Product', 'Unit Price', 'Qty', 'Total']
    ]
    for i, item in enumerate(order.items.all(), 1):
        item_data.append([
            str(i),
            item.product_name,
            f'Rs. {item.product_price}',
            str(item.quantity),
            f'Rs. {item.total}',
        ])

    item_table = Table(
        item_data,
        colWidths=[10*mm, 85*mm, 28*mm, 15*mm, 28*mm]
    )
    item_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND',   (0,0), (-1,0), colors.HexColor('#f97316')),
        ('TEXTCOLOR',    (0,0), (-1,0), colors.white),
        ('FONTNAME',     (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',     (0,0), (-1,0), 9),
        ('ALIGN',        (0,0), (-1,0), 'CENTER'),
        ('BOTTOMPADDING',(0,0), (-1,0), 8),
        ('TOPPADDING',   (0,0), (-1,0), 8),
        # Data rows
        ('FONTNAME',     (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE',     (0,1), (-1,-1), 9),
        ('ALIGN',        (0,1), (0,-1), 'CENTER'),
        ('ALIGN',        (2,1), (-1,-1), 'RIGHT'),
        ('TOPPADDING',   (0,1), (-1,-1), 6),
        ('BOTTOMPADDING',(0,1), (-1,-1), 6),
        # Alternating rows
        ('ROWBACKGROUNDS', (0,1), (-1,-1),
            [colors.HexColor('#ffffff'), colors.HexColor('#fff7ed')]),
        # Grid
        ('GRID',         (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
        ('LINEBELOW',    (0,0), (-1,0), 1.5, colors.HexColor('#f97316')),
    ]))
    elements.append(item_table)
    elements.append(Spacer(1, 6*mm))

    # ── Price Summary ──────────────────────────────────────
    summary_data = [
        ['', 'Subtotal:', f'Rs. {order.subtotal}'],
    ]
    if order.discount:
        summary_data.append(['', f'Discount ({order.coupon_code}):', f'- Rs. {order.discount}'])
    summary_data.append(['', 'Shipping:', f'Rs. {order.shipping_charge}' if order.shipping_charge else 'FREE'])
    if order.gift_wrap:
        summary_data.append(['', 'Gift Wrapping:', 'Rs. 30'])
    summary_data.append(['', 'TOTAL:', f'Rs. {order.total_price}'])

    summary_table = Table(summary_data, colWidths=[100*mm, 40*mm, 30*mm])
    summary_table.setStyle(TableStyle([
        ('ALIGN',        (1,0), (-1,-1), 'RIGHT'),
        ('FONTNAME',     (0,0), (-1,-2), 'Helvetica'),
        ('FONTSIZE',     (0,0), (-1,-1), 9),
        ('TOPPADDING',   (0,0), (-1,-1), 4),
        ('BOTTOMPADDING',(0,0), (-1,-1), 4),
        # Total row — bold + colored background
        ('BACKGROUND',   (1,-1), (-1,-1), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR',    (1,-1), (-1,-1), colors.white),
        ('FONTNAME',     (1,-1), (-1,-1), 'Helvetica-Bold'),
        ('FONTSIZE',     (1,-1), (-1,-1), 11),
        ('TOPPADDING',   (1,-1), (-1,-1), 8),
        ('BOTTOMPADDING',(1,-1), (-1,-1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 10*mm))

    # ── Footer ─────────────────────────────────────────────
    elements.append(HRFlowable(width='100%', thickness=1,
                               color=colors.HexColor('#e5e7eb'), spaceAfter=6))
    elements.append(Paragraph(
        '<font size="9" color="#9ca3af">Thank you for shopping with ToyShop! '
        'For any queries contact support@toyshop.in or call 1800-TOY-SHOP.<br/>'
        'Returns accepted within 7 days. All toys are BIS/CE certified.</font>',
        ParagraphStyle('Footer', alignment=TA_CENTER, fontSize=9)
    ))

    # ── Build PDF ──────────────────────────────────────────
    doc.build(elements)
    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f'ToyShop_Invoice_{order.id}.pdf',
        content_type='application/pdf'
    )
    
@login_required
def order_tracking(request, order_id):
    order    = get_object_or_404(Order, id=order_id, user=request.user)
    tracking = order.tracking.all()
    
    # Status steps define பண்ணுங்க
    steps = ['pending', 'confirmed', 'processing', 'shipped', 'delivered']
    current_index = steps.index(order.status) if order.status in steps else 0

    return render(request, 'orders/tracking.html', {
        'order':         order,
        'tracking':      tracking,
        'steps':         steps,
        'current_index': current_index,
    })