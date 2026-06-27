from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('profile/edit/', views.profile_edit_view, name='profile_edit'),

    # Addresses
    path('addresses/', views.address_list_view, name='address_list'),
    path('addresses/add/', views.address_add_view, name='address_add'),
    path('addresses/<int:pk>/edit/', views.address_edit_view, name='address_edit'),
    path('addresses/<int:pk>/delete/', views.address_delete_view, name='address_delete'),

    # Children profiles
    path('children/add/', views.child_add_view, name='child_add'),
    path('children/<int:pk>/edit/', views.child_edit_view, name='child_edit'),
    path('children/<int:pk>/delete/', views.child_delete_view, name='child_delete'),
]