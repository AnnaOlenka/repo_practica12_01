from django.urls import path
from . import views

urlpatterns = [
    # Catálogo
    path('', views.catalogo, name='catalogo'),
    path('producto/<slug:slug>/', views.detalle_producto, name='detalle_producto'),

    # Carrito
    path('carrito/', views.ver_carrito, name='ver_carrito'),
    path('carrito/agregar/<int:producto_id>/', views.agregar_carrito, name='agregar_carrito'),
    path('carrito/quitar/<int:producto_id>/', views.quitar_carrito, name='quitar_carrito'),

    # Checkout y pedidos
    path('checkout/', views.checkout, name='checkout'),
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),

    # Gestión (requiere permiso)
    path('gestion/', views.GestionProductosView.as_view(), name='gestion_productos'),

    # Auth
    path('auth/registro/', views.registro, name='registro'),
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
]
