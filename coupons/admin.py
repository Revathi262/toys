from django.contrib import admin
from django.utils import timezone
from datetime import timedelta
import random, string
from .models import Coupon, CouponUsage


class CouponUsageInline(admin.TabularInline):
    model = CouponUsage
    extra = 0
    readonly_fields = ('user', 'used_at', 'order_id')
    can_delete = False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display  = ('code', 'coupon_type', 'discount_display', 'min_order_value',
                     'times_used', 'usage_limit', 'valid_to', 'active')
    list_editable = ('active',)
    list_filter   = ('coupon_type', 'discount_type', 'active')
    search_fields = ('code', 'description')
    readonly_fields = ('times_used', 'created')
    inlines = [CouponUsageInline]

    fieldsets = (
        ('Basic Info', {
            'fields': ('code', 'description', 'coupon_type', 'active', 'auto_apply')
        }),
        ('Discount Settings', {
            'fields': ('discount_type', 'discount_value', 'min_order_value')
        }),
        ('Restrictions', {
            'fields': ('category', 'valid_from', 'valid_to', 'usage_limit', 'per_user_limit')
        }),
        ('Stats', {
            'fields': ('times_used', 'created'),
            'classes': ('collapse',)
        }),
    )

    def discount_display(self, obj):
        if obj.discount_type == 'percentage':
            return f"{obj.discount_value}% off"
        return f"₹{obj.discount_value} off"
    discount_display.short_description = 'Discount'

    def get_actions(self, request):
        actions = super().get_actions(request)
        return actions

    def generate_coupon(self, request, queryset):
        code = 'FIRST' + ''.join(random.choices(string.digits, k=4))
        Coupon.objects.create(
            code=code,
            coupon_type='first_order',
            discount_type='percentage',
            discount_value=10,
            valid_from=timezone.now(),
            valid_to=timezone.now() + timedelta(days=365),
            usage_limit=1000,
            per_user_limit=1,
            description='10% off on your first order!',
            active=True,
        )
        self.message_user(request, f"Coupon '{code}' created!")
    generate_coupon.short_description = 'Generate First Order Coupon'

    def deactivate(self, request, queryset):
        count = queryset.update(active=False)
        self.message_user(request, f"{count} coupons deactivated.")
    deactivate.short_description = 'Deactivate selected coupons'

    actions = [generate_coupon, deactivate]


@admin.register(CouponUsage)
class CouponUsageAdmin(admin.ModelAdmin):
    list_display    = ('coupon', 'user', 'used_at', 'order_id')
    list_filter     = ('coupon', 'used_at')
    search_fields   = ('coupon__code', 'user__email')
    readonly_fields = ('coupon', 'user', 'used_at', 'order_id')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False