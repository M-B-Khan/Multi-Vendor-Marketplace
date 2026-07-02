# products/serializers.py

from rest_framework import serializers
from .models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    """
    Used for listing/creating categories.
    product_count is a computed field — not stored in the DB,
    we calculate it on the fly.
    """
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'product_count']
        read_only_fields = ['slug']

    def get_product_count(self, obj):
        return obj.products.filter(status='active').count()

# products/serializers.py (continued)

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'is_primary']


class ProductListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for GET /api/products/ (the listing page).
    We don't need full description or all images here — keeps the
    response small and fast when showing 12+ products at once.
    """
    seller_name   = serializers.CharField(source='seller.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'price', 'stock', 'status',
            'seller_name', 'category_name', 'primary_image', 'created_at',
        ]

    def get_primary_image(self, obj):
        # Get the first image marked as primary, or just the first image
        image = obj.images.filter(is_primary=True).first() or obj.images.first()
        if image:
            request = self.context.get('request')
            return request.build_absolute_uri(image.image.url) if request else image.image.url
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    """
    Full serializer for GET /api/products/<slug>/ — single product page.
    Includes ALL images, full description, seller info, category info.
    """
    seller   = serializers.SerializerMethodField()
    category = CategorySerializer(read_only=True)
    images   = ProductImageSerializer(many=True, read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)  # uses the @property from the model

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description', 'price', 'stock',
            'status', 'seller', 'category', 'images', 'is_in_stock',
            'created_at', 'updated_at',
        ]

    def get_seller(self, obj):
        return {
            'id': obj.seller.id,
            'username': obj.seller.username,
            'phone_number': obj.seller.phone_number,
        }


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Used for POST/PUT/PATCH — when a seller creates or edits a product.
    We don't need seller_name or category_name here, just raw IDs.
    """
    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'stock', 'category', 'status']

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError('Price must be greater than zero.')
        return value

    def validate_stock(self, value):
        if value < 0:
            raise serializers.ValidationError('Stock cannot be negative.')
        return value