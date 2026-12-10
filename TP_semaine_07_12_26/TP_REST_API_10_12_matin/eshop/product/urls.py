from django.urls import path
from . import views


urlpatterns = [
    path('products/', views.get_products, name="products"),
    path('products/new/', views.new_product, name="new_product"),
    path('products/<str:pk>/', views.get_product, name="get_product_details"),
    path('products/<str:pk>/update/', views.update_product, name="update_product"),
    path('products/<str:pk>/delete/', views.delete_product, name="delete_product"),
    path('reviews/', views.get_reviews, name="reviews"),
    path('reviews/new/', views.new_review, name="new_review"),
    path('reviews/<int:pk>/', views.get_review, name="get_review"),
    path('reviews/<int:pk>/update/', views.update_review, name="update_review"),
    path('reviews/<int:pk>/delete/', views.delete_review, name="delete_review"),
]