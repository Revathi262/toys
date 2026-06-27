from .models import Coupon


def coupon(request):
    """
    Makes the active session coupon available in all templates as `coupon`.
    Add 'coupons.context_processors.coupon' to TEMPLATES[...]['OPTIONS']['context_processors'].
    """
    coupon_id = request.session.get("coupon_id")
    active_coupon = None
    if coupon_id:
        try:
            active_coupon = Coupon.objects.get(id=coupon_id)
            valid, _ = active_coupon.is_valid()
            if not valid:
                # Coupon expired or exhausted since it was applied — auto-remove
                del request.session["coupon_id"]
                active_coupon = None
        except Coupon.DoesNotExist:
            request.session.pop("coupon_id", None)
    return {"coupon": active_coupon}