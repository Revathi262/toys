from django.shortcuts import redirect, render
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone

from .models import Coupon
from .forms import CouponApplyForm

COUPON_SESSION_KEY = 'coupon_id'


def get_coupon_from_session(request):
    coupon_id = request.session.get(COUPON_SESSION_KEY)
    if coupon_id:
        try:
            return Coupon.objects.get(id=coupon_id, active=True)
        except Coupon.DoesNotExist:
            pass
    return None


def clear_coupon_session(request):
    request.session.pop(COUPON_SESSION_KEY, None)


@require_POST
@login_required
def apply_coupon(request):
    form = CouponApplyForm(request.POST)
    redirect_url = request.POST.get('next', 'cart:detail')

    if form.is_valid():
        coupon = form.coupon
        try:
            cart_total = float(request.POST.get('cart_total', 0))
        except (ValueError, TypeError):
            cart_total = 0

        valid, msg = coupon.is_valid_for_cart(request.user, cart_total)
        if valid:
            request.session[COUPON_SESSION_KEY] = coupon.id
            messages.success(request, f'Coupon "{coupon.code}" applied! You saved ₹{coupon.compute_discount(cart_total)}')
        else:
            clear_coupon_session(request)
            messages.error(request, msg)
    else:
        for error in form.errors.values():
            messages.error(request, error[0])

    return redirect(redirect_url)


@require_POST
@login_required
def remove_coupon(request):
    clear_coupon_session(request)
    messages.info(request, 'Coupon removed.')
    return redirect(request.POST.get('next', 'cart:detail'))


def auto_apply_coupon(request, cart_total):
    if not request.user.is_authenticated:
        return None, 0

    coupon = get_coupon_from_session(request)
    if coupon:
        valid, _ = coupon.is_valid_for_cart(request.user, cart_total)
        if valid:
            return coupon, coupon.compute_discount(cart_total)
        else:
            clear_coupon_session(request)

    now = timezone.now()
    candidates = Coupon.objects.filter(
        active=True,
        auto_apply=True,
        valid_from__lte=now,
        valid_to__gte=now,
        min_order_value__lte=cart_total,
    )

    best_coupon = None
    best_discount = 0

    for c in candidates:
        valid, _ = c.is_valid_for_cart(request.user, cart_total)
        if valid:
            discount = c.compute_discount(cart_total)
            if discount > best_discount:
                best_discount = discount
                best_coupon = c

    if best_coupon:
        request.session[COUPON_SESSION_KEY] = best_coupon.id

    return best_coupon, best_discount


# ── New: AJAX coupon validate ──
# @login_required  ← இதை comment பண்ணுங்க
def validate_coupon(request):
    code = request.GET.get('code', '').strip().upper()
    try:
        cart_total = float(request.GET.get('cart_total', 0))
    except (ValueError, TypeError):
        cart_total = 0

    if not request.user.is_authenticated:
        return JsonResponse({'valid': False, 'message': 'Please login to apply coupon.'})

    try:
        coupon = Coupon.objects.get(code=code, active=True)
    except Coupon.DoesNotExist:
        return JsonResponse({'valid': False, 'message': 'Invalid coupon code.'})

    valid, msg = coupon.is_valid_for_cart(request.user, cart_total)
    if valid:
        discount = coupon.compute_discount(cart_total)
        return JsonResponse({
            'valid': True,
            'message': f'Coupon applied! You save ₹{discount}',
            'discount': float(discount),
            'code': coupon.code,
            'description': coupon.description,
        })
    return JsonResponse({'valid': False, 'message': msg})


# ── New: Available coupons for user ──
@login_required
def available_coupons(request):
    try:
        cart_total = float(request.GET.get('cart_total', 0))
    except (ValueError, TypeError):
        cart_total = 0

    now = timezone.now()
    coupons = Coupon.objects.filter(
        active=True,
        valid_from__lte=now,
        valid_to__gte=now,
    )

    result = []
    for c in coupons:
        valid, msg = c.is_valid_for_cart(request.user, cart_total)
        result.append({
            'code': c.code,
            'description': c.description or str(c),
            'discount_type': c.discount_type,
            'discount_value': float(c.discount_value),
            'min_order_value': float(c.min_order_value),
            'valid': valid,
            'message': msg if not valid else '',
        })

    return JsonResponse({'coupons': result})