from django.contrib import admin
from .models import Order, OrderItem, OrderTracking

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'product_price', 'quantity')
    can_delete = False

class OrderTrackingInline(admin.TabularInline):
    model = OrderTracking
    extra = 1
    fields = ('status', 'message', 'created_at')
    readonly_fields = ('created_at',)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ('id', 'user', 'status', 'payment_method', 'total_price', 'created_at')
    list_filter   = ('status', 'payment_method', 'is_paid')
    search_fields = ('id', 'user__email', 'full_name', 'phone')
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [OrderItemInline, OrderTrackingInline]

    # Admin-ல status மாத்தும்போது auto tracking create
    def save_model(self, request, obj, form, change):
        if change and 'status' in form.changed_data:
            super().save_model(request, obj, form, change)
            status_messages = {
                'confirmed':  'Your order has been confirmed!',
                'processing': 'Your order is being packed.',
                'shipped':    'Your order has been shipped!',
                'delivered':  'Your order has been delivered!',
                'cancelled':  'Your order has been cancelled.',
                'refunded':   'Your refund has been processed.',
            }
            msg = status_messages.get(obj.status, '')
            OrderTracking.objects.create(
                order=obj,
                status=obj.status,
                message=msg,
            )
        else:
            super().save_model(request, obj, form, change)

@admin.register(OrderTracking)
class OrderTrackingAdmin(admin.ModelAdmin):
    list_display  = ('order', 'status', 'message', 'created_at')
    list_filter   = ('status',)
    readonly_fields = ('created_at',)