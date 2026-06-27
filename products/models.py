from decimal import Decimal
from django.db import models
from django.utils.text import slugify
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Brand(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    AGE_CHOICES = [
        ('0-1',  '0–1 years'),
        ('1-3',  '1–3 years'),
        ('3-5',  '3–5 years'),
        ('5-8',  '5–8 years'),
        ('8-12', '8–12 years'),
        ('12+',  '12+ years'),
    ]

    name        = models.CharField(max_length=200)
    slug        = models.SlugField(unique=True, blank=True)
    category    = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    brand       = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    description = models.TextField()
    price       = models.DecimalField(max_digits=10, decimal_places=2)
    discount    = models.PositiveIntegerField(default=0, help_text='Discount percentage (0-100)')
    stock       = models.PositiveIntegerField(default=0)
    age_range   = models.CharField(max_length=10, choices=AGE_CHOICES)
    is_featured = models.BooleanField(default=False)
    is_active   = models.BooleanField(default=True)
    safety_info = models.TextField(blank=True, help_text='BIS/CE certifications, choking hazard warnings')
    material    = models.CharField(max_length=200, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def discounted_price(self):
        if self.discount:
            return round(self.price * (1 - Decimal(self.discount) / Decimal(100)), 2)
        return self.price

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return 0


class ProductImage(models.Model):
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image      = models.ImageField(upload_to='products/')
    alt_text   = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    order      = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Image for {self.product.name}"


class ProductVariant(models.Model):
    product          = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name             = models.CharField(max_length=100, help_text='e.g. Color, Size')
    value            = models.CharField(max_length=100, help_text='e.g. Red, Large')
    price_adjustment = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    stock            = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.product.name} — {self.name}: {self.value}"


# ── ProductVideo ── ✅ NEW
class ProductVideo(models.Model):
    product    = models.ForeignKey(
                   Product, on_delete=models.CASCADE,
                   related_name='videos'
                 )
    title      = models.CharField(max_length=200, blank=True,
                   help_text='e.g. Unboxing, How to Play')
    video_file = models.FileField(
                   upload_to='products/videos/',
                   validators=[FileExtensionValidator(
                       allowed_extensions=['mp4', 'webm', 'mov', 'avi']
                   )],
                   help_text='Max 50MB. Supported: mp4, webm, mov, avi'
                 )
    thumbnail  = models.ImageField(
                   upload_to='products/video_thumbs/',
                   blank=True, null=True,
                   help_text='Optional thumbnail image'
                 )
    is_primary = models.BooleanField(default=False)
    order      = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Video: {self.product.name} — {self.title or 'Untitled'}"

    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductVideo.objects.filter(
                product=self.product, is_primary=True
            ).update(is_primary=False)
        super().save(*args, **kwargs)


class PlayTip(models.Model):
    title      = models.CharField(max_length=200)
    content    = models.TextField()
    image      = models.ImageField(upload_to='tips/', blank=True, null=True)
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class HeroBanner(models.Model):
    tag         = models.CharField(max_length=100)
    title       = models.CharField(max_length=200)
    highlight   = models.CharField(max_length=200)
    description = models.TextField()
    image       = models.ImageField(upload_to='banners/')
    order       = models.PositiveIntegerField(default=0)
    is_active   = models.BooleanField(default=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title


class FlashSale(models.Model):
    title      = models.CharField(max_length=200)
    subtitle   = models.CharField(max_length=200, blank=True)
    start_time = models.DateTimeField()
    end_time   = models.DateTimeField()
    is_active  = models.BooleanField(default=True)

    class Meta:
        ordering = ['-start_time']

    def __str__(self):
        return self.title

    def is_live(self):
        now = timezone.now()
        return self.is_active and self.start_time <= now <= self.end_time