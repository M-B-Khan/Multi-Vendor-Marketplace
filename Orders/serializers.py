# orders/serializers.py

from rest_framework import serializers
from .models import Cart, CartItem, Order, OrderItem
from Products.models import Product


class CartItemSerializer(serializers.ModelSerializer):
    """
    Shows full product info inside each cart item so the
    frontend doesn't need to make a second request.
    """
    product_name  = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10,
                                              decimal_places=2, read_only=True)
    product_slug  = serializers.CharField(source='product.slug', read_only=True)
    total_price   = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = CartItem
        fields = ['id', 'product', 'product_name', 'product_slug',
                  'product_price', 'quantity', 'total_price']


class CartSerializer(serializers.ModelSerializer):
    """
    Full cart — nested list of all cart items plus totals.
    """
    items       = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_items = serializers.IntegerField(read_only=True)

    class Meta:
        model  = Cart
        fields = ['id', 'items', 'total_items', 'total_price', 'updated_at']


class AddToCartSerializer(serializers.Serializer):
    """
    What the frontend sends when adding a product to cart.
    We validate here — is the product active? Is there enough stock?
    """
    product_id = serializers.IntegerField()
    quantity   = serializers.IntegerField(min_value=1, default=1)

    def validate(self, attrs):
        try:
            product = Product.objects.get(id=attrs['product_id'], status='active')
        except Product.DoesNotExist:
            raise serializers.ValidationError({'product_id': 'Product not found or not available.'})

        if product.stock < attrs['quantity']:
            raise serializers.ValidationError({
                'quantity': f'Only {product.stock} units available.'
            })

        attrs['product'] = product  # attach the object for use in the view
        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    total_price  = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = OrderItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price_at_purchase', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    """
    Full order detail — used in list and retrieve.
    """
    items        = OrderItemSerializer(many=True, read_only=True)
    buyer_username = serializers.CharField(source='buyer.username', read_only=True)

    class Meta:
        model  = Order
        fields = ['id', 'buyer_username', 'status', 'total_price',
                  'shipping_address', 'items', 'created_at', 'updated_at']
        read_only_fields = ['id', 'buyer_username', 'total_price', 'status', 'created_at', 'updated_at']


class PlaceOrderSerializer(serializers.Serializer):
    """
    What the frontend sends when checking out.
    Just needs a shipping address — everything else comes from the cart.
    """
    shipping_address = serializers.CharField()

    def validate(self, attrs):
        # Make sure cart is not empty
        user = self.context['request'].user
        cart = getattr(user, 'cart', None)

        if not cart or not cart.items.exists():
            raise serializers.ValidationError('Your cart is empty.')

        return attrs


class UpdateOrderStatusSerializer(serializers.ModelSerializer):
    """
    Used by sellers to update order status (e.g. mark as shipped).
    Only the status field can be changed here, nothing else.
    """
    class Meta:
        model  = Order
        fields = ['status']