from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from products.models import Product
from .models import Review
from .forms import ReviewForm


@login_required
@require_POST
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    # Check if user already reviewed
    existing = Review.objects.filter(product=product, user=request.user).first()
    if existing:
        messages.warning(request, "You have already reviewed this product.")
        return redirect('products:detail', slug=product.slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user

        # Mark verified if user has purchased this product
        try:
            from orders.models import OrderItem
            review.is_verified = OrderItem.objects.filter(
                order__user=request.user,
                product=product,
                order__status='delivered'
            ).exists()
        except Exception:
            pass

        review.save()
        messages.success(request, "Thank you for your review! ⭐")
    else:
        messages.error(request, "Please provide a valid rating and comment.")

    return redirect('products:detail', slug=product.slug)


@login_required
@require_POST
def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, user=request.user)
    product_slug = review.product.slug
    review.delete()
    messages.success(request, "Review deleted.")
    return redirect('products:detail', slug=product_slug)