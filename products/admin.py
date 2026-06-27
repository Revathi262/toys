from django.contrib import admin
from .models import Category, Brand, Product, ProductImage, ProductVariant
from .models import PlayTip, FlashSale
from .models import ProductVideo   # ← ADD THIS IMPORT


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image', 'alt_text', 'is_primary', 'order')


# ── ADD THIS NEW CLASS ────────────────────────────
class ProductVideoInline(admin.TabularInline):
    model  = ProductVideo
    extra  = 1
    fields = ('title', 'video_file', 'thumbnail', 'is_primary', 'order')


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ('name', 'value', 'price_adjustment', 'stock')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'order')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('order',)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display  = ('name', 'category', 'brand', 'price', 'discount', 'stock', 'age_range', 'is_featured', 'is_active')
    list_filter   = ('category', 'brand', 'age_range', 'is_featured', 'is_active')
    list_editable = ('price', 'discount', 'stock', 'is_featured', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines       = [ProductImageInline, ProductVideoInline, ProductVariantInline]  # ← ADDED ProductVideoInline
    fieldsets = (
        ('Basic Info',   {'fields': ('name', 'slug', 'category', 'brand', 'description')}),
        ('Pricing',      {'fields': ('price', 'discount', 'stock')}),
        ('Details',      {'fields': ('age_range', 'material', 'safety_info')}),
        ('Visibility',   {'fields': ('is_featured', 'is_active')}),
    )


@admin.register(PlayTip)
class PlayTipAdmin(admin.ModelAdmin):
    list_display  = ['title', 'is_active', 'created_at']
    list_editable = ['is_active']


@admin.register(FlashSale)
class FlashSaleAdmin(admin.ModelAdmin):
    list_display  = ['title', 'start_time', 'end_time', 'is_active', 'is_live']
    list_editable = ['is_active']