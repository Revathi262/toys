from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('razorpay/<int:order_id>/', views.razorpay_checkout, name='razorpay_checkout'),
    path('callback/',                views.payment_callback,  name='callback'),
    path('webhook/',                 views.razorpay_webhook,  name='webhook'),
    path('failed/<int:order_id>/',   views.payment_failed,    name='failed'),
    path('success/<int:order_id>/',  views.payment_success,   name='success'),
]