from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('dashboard/approve/<int:user_id>/', views.approve_user, name='approve_user'),
    path('inventory/', views.cp_physical_inventory_view, name='cp_physical_inventory'),
    path('inventory/list/', views.inventory_list_view, name='inventory_list'),
    path('api/inventory/<int:inventory_id>/', views.inventory_detail_api, name='inventory_detail_api'),
    path('inventory/export/<int:inventory_id>/', views.export_inventory_to_word, name='export_inventory_to_word'),
]
