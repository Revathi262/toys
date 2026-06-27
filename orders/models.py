from django.db import models
from django.contrib.auth.models import User
from products.models import Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('confirmed',  'Confirmed'),
        ('processing', 'Processing'),
        ('shipped',    'Shipped'),
        ('delivered',  'Delivered'),
        ('cancelled',  'Cancelled'),
        ('refunded',   'Refunded'),
    ]

    PAYMENT_CHOICES = [
        ('cod',      'Cash on Delivery'),
        ('razorpay', 'Razorpay'),
        ('upi',      'UPI'),
    ]

    user            = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='orders')
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method  = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cod')
    payment_id      = models.CharField(max_length=200, blank=True)
    is_paid         = models.BooleanField(default=False)

    # Shipping address snapshot
    full_name       = models.CharField(max_length=100)
    phone           = models.CharField(max_length=15)
    address_line1   = models.CharField(max_length=255)
    address_line2   = models.CharField(max_length=255, blank=True)
    city            = models.CharField(max_length=100)
    state           = models.CharField(max_length=100)
    pincode         = models.CharField(max_length=10)

    # Pricing
    subtotal        = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount        = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_price     = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    coupon_code     = models.CharField(max_length=50, blank=True)
    notes           = models.TextField(blank=True)
    gift_wrap       = models.BooleanField(default=False)

    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} — {self.user}"

    def get_shipping_address(self):
        parts = [self.address_line1]
        if self.address_line2:
            parts.append(self.address_line2)
        parts += [self.city, self.state, self.pincode]
        return ', '.join(parts)


class OrderItem(models.Model):
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product    = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name  = models.CharField(max_length=200)   # snapshot
    product_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity   = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} × {self.product_name}"

    @property
    def total(self):
        return self.product_price * self.quantity
    
class OrderTracking(models.Model):
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='tracking')
    status     = models.CharField(max_length=20, choices=Order.STATUS_CHOICES)
    message    = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Order #{self.order.id} — {self.status}"