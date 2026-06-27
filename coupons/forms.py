from django import forms
from .models import Coupon


class CouponApplyForm(forms.Form):
    code = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter coupon code',
            'class': 'form-control',
        }),
        label='Coupon Code',
    )

    def clean_code(self):
        code = self.cleaned_data['code'].strip().upper()
        try:
            coupon = Coupon.objects.get(code__iexact=code)
        except Coupon.DoesNotExist:
            raise forms.ValidationError('Invalid coupon code.')
        self.coupon = coupon
        return code
