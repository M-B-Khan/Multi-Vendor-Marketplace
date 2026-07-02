# users/urls.py

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/',    views.LoginView.as_view(),    name='login'),
    path('logout/',   views.LogoutView.as_view(),   name='logout'),
    path('profile/',  views.ProfileView.as_view(),  name='profile'),
    path('list/',     views.UserListView.as_view(), name='user-list'),
    path('detail/<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),

    # Built-in DRF view — takes a refresh token and returns a new access token
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]