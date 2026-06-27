import django_filters
from django import forms
from .models import Product, Category, Brand


class ProductFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains', label='Search')

    age_range = django_filters.ChoiceFilter(
        choices=Product.AGE_CHOICES,
        label='Age Range',
        empty_label='All Ages'
    )

    category = django_filters.ModelChoiceFilter(
        queryset=Category.objects.all(),
        label='Category',
        empty_label='All Categories'
    )

    brand = django_filters.ModelChoiceFilter(
        queryset=Brand.objects.all(),
        label='Brand',
        empty_label='All Brands'
    )

    min_price = django_filters.NumberFilter(
        field_name='price', lookup_expr='gte',
        label='Min Price (₹)',
        widget=forms.NumberInput(attrs={'placeholder': '0'})
    )

    max_price = django_filters.NumberFilter(
        field_name='price', lookup_expr='lte',
        label='Max Price (₹)',
        widget=forms.NumberInput(attrs={'placeholder': '5000'})
    )

    in_stock = django_filters.BooleanFilter(
        field_name='stock', lookup_expr='gt',
        label='In Stock Only',
        widget=forms.CheckboxInput
    )

    class Meta:
        model = Product
        fields = ['name', 'age_range', 'category', 'brand', 'min_price', 'max_price']