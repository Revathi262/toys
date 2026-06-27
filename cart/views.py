from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse
from products.models import Product
from .cart import Cart
from coupons.models import Coupon
from django.utils import timezone


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    quantity = int(request.POST.get('quantity', 1))

    if quantity > product.stock:
        messages.error(request, f"Only {product.stock} units available.")
        return redirect(request.META.get('HTTP_REFERER', 'products:list'))

    cart.add(product=product, quantity=quantity)
    messages.success(request, f"'{product.name}' added to cart! 🛒")

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'cart_count': len(cart), 'message': 'Added to cart'})

    return redirect(request.META.get('HTTP_REFERER', 'products:list'))


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    if quantity > 0:
        cart.add(product=product, quantity=quantity, override_quantity=True)
    else:
        cart.remove(product)
    return redirect('cart:detail')


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"'{product.name}' removed from cart.")
    return redirect('cart:detail')


def cart_detail(request):
    cart = Cart(request)
    coupon = None
    discount = 0

    coupon_id = request.session.get('coupon_id')
    if coupon_id:
        try:
            coupon = Coupon.objects.get(
                id=coupon_id,
                active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now()
            )
            discount = coupon.compute_discount(cart.get_total_price())  # FIXED
        except Coupon.DoesNotExist:
            request.session['coupon_id'] = None

    total = cart.get_total_price()
    final_total = total - discount

    return render(request, 'cart/cart.html', {
        'cart': cart,
        'coupon': coupon,
        'discount': discount,
        'total': total,
        'final_total': final_total,
    })


def cart_clear(request):
    cart = Cart(request)
    cart.clear()
    messages.info(request, "Your cart has been cleared.")
    return redirect('cart:detail')