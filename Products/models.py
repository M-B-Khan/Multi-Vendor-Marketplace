from django.db import models
from Users.models import User
from django.utils.text import slugify
# Create your models here.
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True) #userfriendly URL like Mobile phone as mobile-phone
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        # Auto-generate slug from name if not set
        # e.g. "Mobile Phones" becomes "mobile-phones" in the URL
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name

class Product(models.Model):

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        Active = 'active', 'Active'
        Inactive = 'inactive', 'Inactive'
    
    seller   = models.ForeignKey(
        User, #User model from users app
        on_delete=models.CASCADE, #delete products if the seller is deleted
        related_name='products', #related name to access products from the user model
        limit_choices_to={'role': 'seller'},  # only sellers can own products
    )
    
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL, #null if category is deleted
        null=True,
        related_name='products',
    )

    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  # updates every time you save

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def is_in_stock(self):
        return self.stock > 0

class ProductImage(models.Model):
    """
    A product can have multiple images (main photo, side view, etc.).
    We keep images in a separate model so we can store as many as needed.
    """
    product    = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',  # lets us do product.images.all()
    )
    image      = models.ImageField(upload_to='products/')
    is_primary = models.BooleanField(default=False)  # the main display image
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.product.name}"

