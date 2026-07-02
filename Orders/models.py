# orders/models.py

from django.db import models
from Users.models import User
from Products.models import Product


class Cart(models.Model):
    """
    Each user has ONE cart. It's created automatically when
    they first add an item. We use OneToOneField because
    one user = one cart, never more.
    """
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart of {self.user.username}"

    @property
    def total_price(self):
        # Sum up (price x quantity) for every item in the cart
        return sum(item.total_price for item in self.items.all())

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    """
    One row per product in the cart.
    e.g. cart has 3 items → 3 CartItem rows all pointing to the same Cart.
    """
    cart     = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product  = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A product can only appear once per cart — no duplicate rows.
        # If you add the same product again, we just increase quantity.
        unique_together = ('cart', 'product')

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def total_price(self):
        return self.product.price * self.quantity


class Order(models.Model):
    """
    Created when a buyer checks out their cart.
    Stores a snapshot of what was ordered and the total at that moment.
    """

    class Status(models.TextChoices):
        PENDING    = 'pending',    'Pending'     # just placed
        CONFIRMED  = 'confirmed',  'Confirmed'   # seller confirmed
        SHIPPED    = 'shipped',    'Shipped'     # out for delivery
        DELIVERED  = 'delivered',  'Delivered'   # received by buyer
        CANCELLED  = 'cancelled',  'Cancelled'   # cancelled

    buyer          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    status         = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    total_price    = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_address = models.TextField()
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} by {self.buyer.username} — {self.status}"


class OrderItem(models.Model):
    """
    A snapshot of each product at the time of ordering.
    We store price_at_purchase separately because the product's
    price might change later — the order history must stay accurate.
    """
    order            = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product          = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name='order_items')
    quantity         = models.PositiveIntegerField()
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} (Order #{self.order.id})"

    @property
    def total_price(self):
        return self.price_at_purchase * self.quantity