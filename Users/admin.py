from django.contrib import admin
from .models import User
from django.contrib.auth.admin import UserAdmin
# Register your models here.
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_email_verified', 'created_at']
    list_filter = ['role', 'is_email_verified']
    search_fields = ['username', 'email']

    fieldsets = UserAdmin.fieldsets + (('Marketplace Info', {'fields': ('role', 'phone_number','profile_picture', 'is_email_verified')}),)