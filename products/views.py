from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Product, Category, Brand, ProductVideo
from .filters import ProductFilter
from .models import PlayTip
import os
from django.http import JsonResponse


def product_list(request):
    products = Product.objects.filter(is_active=True).prefetch_related('images', 'reviews')
    f = ProductFilter(request.GET, queryset=products)
    filtered_qs = f.qs

    sort = request.GET.get('sort', 'newest')
    sort_options = {
        'newest':     '-created_at',
        'oldest':     'created_at',
        'price_low':  'price',
        'price_high': '-price',
        'popular':    '-review_count',
        'name_az':    'name',
        'name_za':    '-name',
    }

    if sort == 'popular':
        filtered_qs = filtered_qs.annotate(review_count=Count('reviews')).order_by('-review_count')
    else:
        filtered_qs = filtered_qs.order_by(sort_options.get(sort, '-created_at'))

    paginator = Paginator(filtered_qs, 12)
    page = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.filter(parent=None)
    brands = Brand.objects.all()

    return render(request, 'products/list.html', {
        'page_obj':   page,
        'filter':     f,
        'categories': categories,
        'brands':     brands,
        'sort':       sort,
        'total':      f.qs.count(),
    })


def product_detail(request, slug):
    product  = get_object_or_404(Product, slug=slug, is_active=True)
    images   = product.images.all()
    variants = product.variants.all()
    videos   = product.videos.all()          # ← video list
    reviews  = product.reviews.all().order_by('-created_at')
    related  = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=product.pk)[:4]

    in_wishlist = False
    if request.user.is_authenticated:
        from wishlist.models import WishlistItem
        in_wishlist = WishlistItem.objects.filter(
            wishlist__user=request.user, product=product
        ).exists()

    return render(request, 'products/detail.html', {
        'product':     product,
        'images':      images,
        'variants':    variants,
        'videos':      videos,               # ← context-ல் add
        'reviews':     reviews,
        'related':     related,
        'in_wishlist': in_wishlist,
    })


def product_search(request):
    query   = request.GET.get('q', '').strip()
    results = Product.objects.none()

    if query:
        results = Product.objects.filter(
            is_active=True
        ).filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query) |
            Q(brand__name__icontains=query)
        ).distinct().prefetch_related('images')

    paginator = Paginator(results, 12)
    page      = paginator.get_page(request.GET.get('page'))

    return render(request, 'products/search.html', {
        'query':    query,
        'page_obj': page,
        'total':    results.count(),
    })


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(
        category=category, is_active=True
    ).prefetch_related('images')

    paginator = Paginator(products, 12)
    page      = paginator.get_page(request.GET.get('page'))

    return render(request, 'products/list.html', {
        'page_obj': page,
        'category': category,
        'total':    products.count(),
        'filter':   ProductFilter(request.GET, queryset=products),
    })


def product_compare(request):
    ids      = request.GET.getlist('ids')[:3]
    products = Product.objects.filter(
        id__in=ids, is_active=True
    ).prefetch_related('images', 'reviews')
    return render(request, 'products/compare.html', {'products': products})


def home(request):
    featured_products = Product.objects.filter(is_featured=True, is_active=True)[:8]
    new_arrivals      = Product.objects.filter(is_active=True).order_by('-created_at')[:8]
    tips              = PlayTip.objects.filter(is_active=True)[:3]
    categories        = Category.objects.filter(parent=None)[:6]

    return render(request, 'home.html', {
        'featured_products': featured_products,
        'new_arrivals':      new_arrivals,
        'blog_posts':        tips,
        'categories':        categories,
    })


# ── Product Video Upload ── ✅
@login_required
def upload_product_video(request, product_id):
    if not request.user.is_staff:
        messages.error(request, "Permission denied.")
        return redirect('products:list')

    product = get_object_or_404(Product, id=product_id)

    if request.method == 'POST':
        title      = request.POST.get('title', '')
        is_primary = request.POST.get('is_primary') == 'on'
        video_file = request.FILES.get('video_file')
        thumbnail  = request.FILES.get('thumbnail')

        if not video_file:
            messages.error(request, "Please select a video file.")
            return render(request, 'products/video_upload.html', {'product': product})

        # 50MB limit check
        if video_file.size > 50 * 1024 * 1024:
            messages.error(request, "Video too large. Maximum size is 50MB.")
            return render(request, 'products/video_upload.html', {'product': product})

        video = ProductVideo(
            product    = product,
            title      = title,
            video_file = video_file,
            is_primary = is_primary,
        )
        if thumbnail:
            video.thumbnail = thumbnail
        video.save()

        messages.success(request, f"Video uploaded successfully! 🎬")
        return redirect('products:detail', slug=product.slug)

    return render(request, 'products/video_upload.html', {'product': product})


# ── Product Video Delete ── ✅
@login_required
@require_POST
def delete_product_video(request, video_id):
    if not request.user.is_staff:
        messages.error(request, "Permission denied.")
        return redirect('products:list')

    video        = get_object_or_404(ProductVideo, id=video_id)
    product_slug = video.product.slug

    # Delete files from disk
    try:
        if video.video_file and os.path.isfile(video.video_file.path):
            os.remove(video.video_file.path)
    except Exception:
        pass

    try:
        if video.thumbnail and os.path.isfile(video.thumbnail.path):
            os.remove(video.thumbnail.path)
    except Exception:
        pass

    video.delete()
    messages.success(request, "Video deleted.")
    return redirect('products:detail', slug=product_slug)

def toy_quiz(request):
    """Toy quiz page"""
    return render(request, 'products/toy_quiz.html')
 
 
def quiz_results(request):
    """
    AJAX endpoint — returns products matching quiz answers.
    Query params: age, activity, budget
    """
    age     = request.GET.get('age', '')
    activity = request.GET.get('activity', '')
    budget  = request.GET.get('budget', '')
 
    qs = Product.objects.filter(is_active=True)
 
    # Filter by age range
    AGE_MAP = {
        '0-1':  ['0-1', '0-2'],
        '1-3':  ['1-3', '0-3', '1-2'],
        '3-6':  ['3-6', '3-5', '4-6'],
        '6-10': ['6-10', '6-8', '8-10', '6+'],
        '10+':  ['10+', '8+', '10-12'],
    }
    age_ranges = AGE_MAP.get(age, [])
    if age_ranges:
        from django.db.models import Q
        q = Q()
        for ar in age_ranges:
            q |= Q(age_range__icontains=ar)
        qs = qs.filter(q)
 
    # Filter by budget
    if budget == 'low':
        qs = qs.filter(price__lt=500)
    elif budget == 'mid':
        qs = qs.filter(price__gte=500, price__lte=1500)
    elif budget == 'high':
        qs = qs.filter(price__gt=1500)
 
    # Filter by activity (map to category names)
    ACTIVITY_MAP = {
        'creative': 'art',
        'stem':     'stem',
        'active':   'outdoor',
        'pretend':  'pretend',
        'reading':  'educational',
    }
    cat_keyword = ACTIVITY_MAP.get(activity)
    if cat_keyword:
        qs = qs.filter(category__name__icontains=cat_keyword)
 
    products = qs.order_by('-is_featured', 'price')[:6]
 
    data = [
        {
            'name':      p.name,
            'slug':      p.slug,
            'price':     str(p.price),
            'age_range': p.age_range,
            'image':     p.images.first().image.url if p.images.exists() else None,
        }
        for p in products
    ]
    return JsonResponse({'products': data})
 
 
def age_calculator(request):
    """Age calculator page"""
    return render(request, 'products/age_calculator.html')
 
 
def products_by_age(request):
    """
    AJAX endpoint — returns products for a given age range.
    Query param: age (e.g. '3-6')
    """
    age = request.GET.get('age', '')
 
    AGE_MAP = {
        '0-1':  ['0-1', '0-2'],
        '1-3':  ['1-3', '0-3', '1-2'],
        '3-6':  ['3-6', '3-5', '4-6'],
        '6-10': ['6-10', '6-8', '8-10', '6+'],
        '10+':  ['10+', '8+', '10-12'],
    }
 
    qs = Product.objects.filter(is_active=True)
    age_ranges = AGE_MAP.get(age, [])
    if age_ranges:
        from django.db.models import Q
        q = Q()
        for ar in age_ranges:
            q |= Q(age_range__icontains=ar)
        qs = qs.filter(q)
 
    products = qs.order_by('-is_featured', '?')[:8]
 
    data = [
        {
            'name':      p.name,
            'slug':      p.slug,
            'price':     str(p.price),
            'age_range': p.age_range,
            'image':     p.images.first().image.url if p.images.exists() else None,
        }
        for p in products
    ]
    return JsonResponse({'products': data})

def product_unboxing(request, slug):
    """Virtual unboxing page for a product"""
    from django.shortcuts import get_object_or_404
    product = get_object_or_404(Product, slug=slug, is_active=True)
    product_images = product.images.all()   # adjust if your related_name differs
    return render(request, 'products/toy_unboxing.html', {
        'product': product,
        'product_images': product_images,
    })
 