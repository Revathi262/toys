from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render
from django.utils import timezone

# ← Product, PlayTip, Post imports எல்லாம் இங்க வேண்டாம்!

def home_view(request):
    from products.models import Product, PlayTip, HeroBanner, FlashSale
    from django.utils import timezone

    tips = PlayTip.objects.filter(is_active=True)[:3]
    banners = HeroBanner.objects.filter(is_active=True)

    now = timezone.now()
    flash_sale = FlashSale.objects.filter(
        is_active=True,
        start_time__lte=now,
        end_time__gte=now
    ).first()

    featured_products = Product.objects.filter(
        is_active=True,
        is_featured=True
    ).prefetch_related('images', 'reviews')[:8]

    # ← Featured products-ஐ exclude பண்றோம்
    featured_ids = featured_products.values_list('id', flat=True)

    new_arrivals = Product.objects.filter(
        is_active=True
    ).exclude(
        id__in=featured_ids
    ).order_by('-created_at').prefetch_related('images', 'reviews')[:8]

    return render(request, 'home.html', {
        'featured_products': featured_products,
        'new_arrivals':      new_arrivals,
        'blog_posts':        tips,
        'banners':           banners,
        'flash_sale':        flash_sale,
    })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('accounts/',  include('accounts.urls')),
    path('products/',  include('products.urls')),
    path('cart/',      include('cart.urls')),
    path('orders/',    include('orders.urls')),
    path('payments/',  include('payment.urls')),
    path('wishlist/',  include('wishlist.urls')),
    path('reviews/',   include('reviews.urls')),
    path('coupons/',   include('coupons.urls')),
    path('blog/',      include('blog.urls')),
    path('chatbot/',   include('chatbot.urls')),
    
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,  document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)