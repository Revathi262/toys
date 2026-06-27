from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from decimal import Decimal
import random
import string

User = get_user_model()


class Coupon(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    COUPON_TYPE_CHOICES = [
        ('general', 'General'),
        ('first_order', 'First Order Only'),
        ('category', 'Category Specific'),
        ('birthday', 'Birthday Special'),
    ]

    code             = models.CharField(max_length=50, unique=True)
    discount_type    = models.CharField(max_length=10, choices=DISCOUNT_TYPE_CHOICES, default='percentage')
    discount_value   = models.DecimalField(max_digits=10, decimal_places=2)
    max_percentage   = models.PositiveIntegerField(default=100)
    min_order_value  = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valid_from       = models.DateTimeField(default=timezone.now)
    valid_to         = models.DateTimeField()
    usage_limit      = models.PositiveIntegerField(null=True, blank=True)
    times_used       = models.PositiveIntegerField(default=0)
    active           = models.BooleanField(default=True)
    created          = models.DateTimeField(auto_now_add=True)
    per_user_limit   = models.PositiveIntegerField(default=1)

    # Smart Coupon fields
    coupon_type      = models.CharField(max_length=20, choices=COUPON_TYPE_CHOICES, default='general')
    category         = models.ForeignKey('products.Category', on_delete=models.SET_NULL, null=True, blank=True)
    description      = models.CharField(max_length=200, blank=True)
    auto_apply       = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        if self.discount_type == 'percentage':
            return f"{self.code} — {self.discount_value}% off"
        return f"{self.code} — ₹{self.discount_value} off"

    def clean(self):
        if self.discount_type == 'percentage' and not (0 < self.discount_value <= 100):
            raise ValidationError('Percentage discount must be between 1 and 100.')

    @staticmethod
    def generate_code(prefix='TOY', length=6):
        chars = string.ascii_uppercase + string.digits
        random_part = ''.join(random.choices(chars, k=length))
        return f"{prefix}{random_part}"

    def is_valid(self):
        now = timezone.now()
        if not self.active:
            return False, 'This coupon is inactive.'
        if now < self.valid_from:
            return False, 'This coupon is not yet valid.'
        if now > self.valid_to:
            return False, 'This coupon has expired.'
        if self.usage_limit is not None and self.times_used >= self.usage_limit:
            return False, 'This coupon has reached its usage limit.'
        return True, None

    def is_valid_for_user(self, user):
        valid, msg = self.is_valid()
        if not valid:
            return False, msg
        if self.coupon_type == 'first_order':
            from orders.models import Order
            if Order.objects.filter(user=user).exists():
                return False, 'This coupon is only for first-time orders.'
        user_uses = self.usages.filter(user=user).count()
        if user_uses >= self.per_user_limit:
            return False, 'You have already used this coupon the maximum number of times.'
        return True, None

    def is_valid_for_cart(self, user, cart_total):
        valid, msg = self.is_valid_for_user(user)
        if not valid:
            return False, msg
        if Decimal(str(cart_total)) < self.min_order_value:
            return False, f'Minimum order amount of ₹{self.min_order_value} required.'
        return True, None

    # ✅ இது Coupon class-க்கு உள்ளே இருக்கணும் — indentation சரி பாருங்க
    def compute_discount(self, cart_total):
        cart_total = Decimal(str(cart_total))  # float → Decimal
        if self.discount_type == 'percentage':
            discount = cart_total * (self.discount_value / Decimal('100'))
        else:
            discount = self.discount_value
        return min(round(discount, 2), cart_total)


class CouponUsage(models.Model):
    coupon   = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name='usages')
    user     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='coupon_usages')
    used_at  = models.DateTimeField(auto_now_add=True)
    order_id = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-used_at']

    def __str__(self):
        return f"{self.user} used {self.coupon.code} on {self.used_at:%Y-%m-%d}"