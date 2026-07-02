# orders/views.py

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from .models import Cart, CartItem, Order, OrderItem
from .serializers import (
    CartSerializer, AddToCartSerializer, PlaceOrderSerializer,
    OrderSerializer, UpdateOrderStatusSerializer,
)
from Users.permissions import IsAdminRole


# ─── CART VIEWS ─────────────────────────────────────────────────────────────

class CartView(APIView):
    """
    GET  /api/orders/cart/ — view current user's cart
    DELETE /api/orders/cart/ — clear the entire cart
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # get_or_create returns (object, created_boolean)
        # So the cart is automatically created on first access — no setup needed
        cart, _ = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data)

    def delete(self, request):
        cart = getattr(request.user, 'cart', None)
        if cart:
            cart.items.all().delete()
        return Response({'message': 'Cart cleared.'}, status=status.HTTP_204_NO_CONTENT)


class AddToCartView(APIView):
    """
    POST /api/orders/cart/add/
    Adds a product to cart. If already in cart, increases quantity.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product  = serializer.validated_data['product']
        quantity = serializer.validated_data['quantity']

        cart, _ = Cart.objects.get_or_create(user=request.user)

        # get_or_create on CartItem — if product already in cart, just update quantity
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity},
        )

        if not created:
            # Product already in cart — add to existing quantity
            new_quantity = cart_item.quantity + quantity
            if new_quantity > product.stock:
                return Response(
                    {'error': f'Only {product.stock} units available.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            cart_item.quantity = new_quantity
            cart_item.save()

        return Response(
            CartSerializer(cart).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class RemoveFromCartView(APIView):
    """
    DELETE /api/orders/cart/remove/<int:item_id>/
    Removes a single item from the cart completely.
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, item_id):
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            cart_item.delete()
            return Response({'message': 'Item removed from cart.'})
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found in your cart.'}, status=status.HTTP_404_NOT_FOUND)


class UpdateCartItemView(APIView):
    """
    PATCH /api/orders/cart/update/<int:item_id>/
    Update the quantity of a specific cart item.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, item_id):
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found.'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity')

        if not quantity or int(quantity) < 1:
            return Response({'error': 'Quantity must be at least 1.'}, status=status.HTTP_400_BAD_REQUEST)

        if int(quantity) > cart_item.product.stock:
            return Response(
                {'error': f'Only {cart_item.product.stock} units available.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart_item.quantity = int(quantity)
        cart_item.save()

        cart = cart_item.cart
        return Response(CartSerializer(cart).data)


# ─── ORDER VIEWS ─────────────────────────────────────────────────────────────

class PlaceOrderView(APIView):
    """
    POST /api/orders/place/
    Converts the user's cart into an order.
    Uses atomic transaction — if anything fails midway
    (e.g. stock update), the entire operation rolls back.
    Nothing is half-saved.
    """
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = PlaceOrderSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        cart = request.user.cart
        cart_items = cart.items.select_related('product').all()

        # Double-check stock for every item before placing order
        for item in cart_items:
            if item.product.stock < item.quantity:
                return Response(
                    {'error': f'"{item.product.name}" only has {item.product.stock} units left.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Create the order
        order = Order.objects.create(
            buyer=request.user,
            total_price=cart.total_price,
            shipping_address=serializer.validated_data['shipping_address'],
        )

        # Create OrderItems and reduce stock
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price_at_purchase=item.product.price,  # snapshot the current price
            )
            # Reduce stock
            item.product.stock -= item.quantity
            item.product.save()

        # Clear the cart after successful order
        cart.items.all().delete()

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )


class OrderListView(generics.ListAPIView):
    """
    GET /api/orders/ — buyer sees their own orders only
    """
    permission_classes = [IsAuthenticated]
    serializer_class   = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(buyer=request.user).prefetch_related('items__product')

    def get_queryset(self):
        return Order.objects.filter(
            buyer=self.request.user
        ).prefetch_related('items__product')


class OrderDetailView(generics.RetrieveAPIView):
    """
    GET /api/orders/<int:pk>/ — full details of one order
    Buyer can only see their own orders.
    """
    permission_classes = [IsAuthenticated]
    serializer_class   = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user)


class UpdateOrderStatusView(generics.UpdateAPIView):
    """
    PATCH /api/orders/<int:pk>/status/
    Sellers can mark orders as confirmed/shipped/delivered.
    Admin can do anything.
    """
    permission_classes = [IsAuthenticated]
    serializer_class   = UpdateOrderStatusSerializer
    queryset           = Order.objects.all()
    http_method_names  = ['patch']  # only allow PATCH, not PUT

    def get_permissions(self):
        user = self.request.user
        if not user.is_authenticated:
            return [IsAuthenticated()]
        if user.role in ['seller', 'admin']:
            return [IsAuthenticated()]
        return [IsAdminRole()]  # buyers cannot update order status

    def patch(self, request, *args, **kwargs):
        order = self.get_object()
        serializer = self.get_serializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data)