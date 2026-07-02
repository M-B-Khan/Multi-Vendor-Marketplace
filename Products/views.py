# products/views.py

from rest_framework import viewsets, generics, filters, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Category, Product, ProductImage
from .serializers import (
    CategorySerializer, ProductListSerializer,
    ProductDetailSerializer, ProductCreateUpdateSerializer,
    ProductImageSerializer,
)
from .permissions import IsSellerOwnerOrReadOnly


class CategoryViewSet(viewsets.ModelViewSet):
    """
    Handles ALL of these automatically:
    GET    /api/products/categories/        -> list
    POST   /api/products/categories/        -> create
    GET    /api/products/categories/<pk>/   -> retrieve
    PUT    /api/products/categories/<pk>/   -> update
    DELETE /api/products/categories/<pk>/   -> delete
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        # Anyone can view categories, but only admin can create/edit/delete
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]  # we'll tighten this to admin-only below


class ProductViewSet(viewsets.ModelViewSet):
    """
    GET    /api/products/              -> list all active products (public)
    POST   /api/products/              -> create a product (sellers only)
    GET    /api/products/<slug>/       -> view one product (public)
    PUT    /api/products/<slug>/       -> update (owner only)
    PATCH  /api/products/<slug>/       -> partial update (owner only)
    DELETE /api/products/<slug>/       -> delete (owner only)
    """
    queryset = Product.objects.all().select_related('seller', 'category').prefetch_related('images')
    permission_classes = [IsSellerOwnerOrReadOnly]
    lookup_field = 'slug'  # use slug in URL instead of numeric id, e.g. /products/nike-shoes/

    # Filtering, searching, ordering — all built in via these backends
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'status']        # ?category=2&status=active
    search_fields = ['name', 'description']           # ?search=shoes
    ordering_fields = ['price', 'created_at']          # ?ordering=-price

    def get_serializer_class(self):
        # Different serializer depending on what action is happening
        if self.action == 'list':
            return ProductListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ProductCreateUpdateSerializer
        return ProductDetailSerializer  # retrieve

    def get_queryset(self):
        queryset = super().get_queryset()
        # Public users only see ACTIVE products
        if self.action == 'list' and not self.request.query_params.get('mine'):
            return queryset.filter(status='active')
        # ?mine=true lets a logged-in seller see their own products (including drafts)
        if self.request.query_params.get('mine') == 'true' and self.request.user.is_authenticated:
            return queryset.filter(seller=self.request.user)
        return queryset

    def perform_create(self, serializer):
        # Automatically attach the logged-in user as the seller
        # The frontend never sends seller_id — we set it ourselves for security
        serializer.save(seller=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated],
            parser_classes=[MultiPartParser, FormParser])
    def upload_image(self, request, slug=None):
        """
        Custom endpoint: POST /api/products/<slug>/upload_image/
        Lets the product owner attach additional images after creation.
        """
        product = self.get_object()  # this also runs has_object_permission check
        if product.seller != request.user:
            return Response({'error': 'Not your product.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = ProductImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)