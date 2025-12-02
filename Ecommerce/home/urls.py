from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),

    # Categories
    path('category/', views.category_list, name='category_list'),

    # Products
    path('products/', views.product_list, name='product_list'),
    path('products/category/<int:category_id>/', views.product_list, name='product_list_by_category'),

    # Orders
    path('my-orders/', views.user_orders, name='user_orders'),

    # Cart
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:product_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),

    # Single product order & checkout
    path('order-item/<int:product_id>/', views.order_item, name='order_item'),
    path('checkout/', views.checkout, name='checkout'),

    # User Authentication
    path('signup/', views.user_signup, name='user_signup'),
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),

    # Custom Admin Dashboard
    path('admin-login/', views.admin_login, name='admin_login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),

    # Admin Product Management
    path('admin-dashboard/add-product/', views.add_product, name='add_product'),
    path('admin-dashboard/edit-product/<int:product_id>/', views.edit_product, name='edit_product'),
    path('admin-dashboard/delete-product/<int:product_id>/', views.delete_product, name='delete_product'),

    # Admin User & Order Management
    path('admin-dashboard/delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('admin-dashboard/delete-order/<int:order_id>/', views.delete_order, name='delete_order'),

    # Order details page
    path('order-details/<int:order_id>/', views.order_details, name='order_details'),
]