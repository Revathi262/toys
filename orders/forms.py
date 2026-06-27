from django import forms
from accounts.models import Address


class CheckoutForm(forms.Form):
    full_name     = forms.CharField(max_length=100)
    phone         = forms.CharField(max_length=15)
    address_line1 = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'placeholder': 'House / Flat / Building'}))
    address_line2 = forms.CharField(max_length=255, required=False, widget=forms.TextInput(attrs={'placeholder': 'Street / Area (optional)'}))
    city          = forms.CharField(max_length=100)
    state         = forms.CharField(max_length=100)
    pincode       = forms.CharField(max_length=10)
    payment_method = forms.ChoiceField(
        choices=[('cod', 'Cash on Delivery'), ('razorpay', 'Pay Online (UPI / Card / Wallet)')],
        widget=forms.RadioSelect
    )
    gift_wrap     = forms.BooleanField(required=False, label='Add gift wrapping (₹30)')
    notes         = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Any special instructions?'}))

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            default_addr = Address.objects.filter(user=user, is_default=True).first()
            if default_addr:
                self.fields['full_name'].initial     = default_addr.full_name
                self.fields['phone'].initial          = default_addr.phone
                self.fields['address_line1'].initial  = default_addr.address_line1
                self.fields['address_line2'].initial  = default_addr.address_line2
                self.fields['city'].initial           = default_addr.city
                self.fields['state'].initial          = default_addr.state
                self.fields['pincode'].initial        = default_addr.pincode