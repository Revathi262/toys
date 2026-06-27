from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile, Address, ChildProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = ('phone', 'avatar', 'date_of_birth', 'newsletter')


class AddressInline(admin.TabularInline):
    model = Address
    extra = 0
    fields = ('full_name', 'city', 'state', 'pincode', 'is_default')


class ChildProfileInline(admin.TabularInline):
    model = ChildProfile
    extra = 0
    fields = ('name', 'date_of_birth', 'gender')


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline, AddressInline, ChildProfileInline)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active')


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.register(Address)
admin.site.register(ChildProfile)