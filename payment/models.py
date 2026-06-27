from django.db import models
from django.contrib.auth.models import User
from orders.models import Order


class Payment(models.Model):
    STATUS_CHOICES = [
        ('created',  'Created'),
        ('pending',  'Pending'),
        ('captured', 'Captured'),
        ('failed',   'Failed'),
        ('refunded', 'Refunded'),
    ]

    order          = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    user           = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    razorpay_order_id   = models.CharField(max_length=200, blank=True)
    razorpay_payment_id = models.CharField(max_length=200, blank=True)
    razorpay_signature  = models.CharField(max_length=500, blank=True)
    amount         = models.DecimalField(max_digits=10, decimal_places=2)
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment #{self.id} — Order #{self.order.id} ({self.status})"