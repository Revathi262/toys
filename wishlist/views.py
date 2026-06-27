from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from products.models import Product
from .models import Wishlist, WishlistItem


@login_required
def wishlist_list(request):
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    items = wishlist.items.select_related('product').prefetch_related('product__images')
    return render(request, 'wishlist/wishlist.html', {
        'wishlist': wishlist,
        'items': items,
    })


@login_required
@require_POST
def wishlist_toggle(request, product_id):
    product  = get_object_or_404(Product, id=product_id, is_active=True)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)

    item, created = WishlistItem.objects.get_or_create(wishlist=wishlist, product=product)
    if created:
        messages.success(request, f"'{product.name}' added to your wishlist ♥")
    else:
        item.delete()
        messages.info(request, f"'{product.name}' removed from wishlist.")

    return redirect(request.META.get('HTTP_REFERER', 'wishlist:list'))


@login_required
@require_POST
def wishlist_remove(request, item_id):
    item = get_object_or_404(WishlistItem, id=item_id, wishlist__user=request.user)
    item.delete()
    messages.info(request, "Item removed from wishlist.")
    return redirect('wishlist:list')


@login_required
@require_POST
def move_to_cart(request, item_id):
    item    = get_object_or_404(WishlistItem, id=item_id, wishlist__user=request.user)
    product = item.product

    from cart.cart import Cart
    cart = Cart(request)
    cart.add(product=product, quantity=1)
    item.delete()

    messages.success(request, f"'{product.name}' moved to cart! 🛒")
    return redirect('wishlist:list')