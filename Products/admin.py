from django.contrib import admin
from .models import Category, Product, ProductImage

class ProductImageInline(admin.TabularInline):
    """
    Shows product images directly inside the Product edit page
    in admin — no need to go to a separate page.
    """
    model = ProductImage
    extra = 1  # show 1 empty image slot by default

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display  = ['name', 'slug', 'created_at']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}  # auto-fills slug as you type name

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display   = ['name', 'seller', 'category', 'price', 'stock', 'status']
    list_filter    = ['status', 'category']
    search_fields  = ['name', 'seller__username']
    prepopulated_fields = {'slug': ('name',)}
    inlines        = [ProductImageInline]  # images appear inside product page