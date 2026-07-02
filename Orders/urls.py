# orders/urls.py

from django.urls import path
from . import views

urlpatterns = [

    # Cart
    path('cart/',                            views.CartView.as_view(),           name='cart'),
    path('cart/add/',                        views.AddToCartView.as_view(),      name='cart-add'),
    path('cart/remove/<int:item_id>/',       views.RemoveFromCartView.as_view(), name='cart-remove'),
    path('cart/update/<int:item_id>/',       views.UpdateCartItemView.as_view(), name='cart-update'),

    # Orders
    path('place/',                           views.PlaceOrderView.as_view(),         name='order-place'),
    path('',                                 views.OrderListView.as_view(),          name='order-list'),
    path('<int:pk>/',                        views.OrderDetailView.as_view(),        name='order-detail'),
    path('<int:pk>/status/',                 views.UpdateOrderStatusView.as_view(),  name='order-status'),
]