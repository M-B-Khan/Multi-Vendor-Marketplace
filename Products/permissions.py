# products/permissions.py

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSellerOwnerOrReadOnly(BasePermission):
    """
    - Anyone can VIEW a product (GET, HEAD, OPTIONS) — these are "safe methods"
    - Only the seller who OWNS the product can edit or delete it
    - Only users with role='seller' can create new products at all
    """

    def has_permission(self, request, view):
        # For listing/viewing, allow anyone (even anonymous)
        if request.method in SAFE_METHODS:
            return True
        # For creating a product, user must be logged in AND be a seller
        return request.user.is_authenticated and request.user.role == 'seller'

    def has_object_permission(self, request, view, obj):
        # Viewing a single product — always allowed
        if request.method in SAFE_METHODS:
            return True
        # Editing/deleting — only the product's actual seller can do it
        return obj.seller == request.user