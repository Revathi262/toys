from .models import CouponUsage
from .views import get_coupon_from_session, clear_coupon_session


def record_coupon_usage(request, order_id):
    """
    Call this after an order is successfully created.
    Records usage and increments the counter.
    """
    coupon = get_coupon_from_session(request)
    if coupon and request.user.is_authenticated:
        CouponUsage.objects.create(
            coupon=coupon,
            user=request.user,
            order_id=order_id,
        )
        coupon.times_used += 1
        coupon.save(update_fields=['times_used'])
        clear_coupon_session(request)
    return coupon


def get_cart_discount(request, cart_total):
    """
    Returns (coupon, discount_amount) for the current session coupon.
    Use this in your cart view context to display the discount.
    """
    from .views import get_coupon_from_session, clear_coupon_session

    coupon = get_coupon_from_session(request)
    if not coupon:
        return None, 0

    if not request.user.is_authenticated:
        return None, 0

    valid, _ = coupon.is_valid_for_cart(request.user, cart_total)
    if not valid:
        clear_coupon_session(request)
        return None, 0

    return coupon, coupon.compute_discount(cart_total)