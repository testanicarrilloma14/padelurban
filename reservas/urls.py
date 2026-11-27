from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import RedirectView

from . import views

# Rutas de la aplicación reservas
urlpatterns = [
    # La raíz '/' redirige a '/reservas/'
    path('', RedirectView.as_view(url='/reservas/', permanent=False), name='inicio'),
    # Listado completo de reservas (protegido con login)
    path('reservas/', views.lista_reservas, name='lista_reservas'),
    # Creación de una nueva reserva (protegida con login)
    path('reservas/nueva/', views.crear_reserva, name='crear_reserva'),
    # Cancelación de una reserva por POST (protegida con login y propiedad)
    path('reservas/<int:pk>/cancelar/', views.cancelar_reserva, name='cancelar_reserva'),
    # Registro de nuevos usuarios
    path('registro/', views.registro, name='registro'),
    # Inicio de sesión con LoginView de Django (usa registration/login.html)
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    # Cierre de sesión con LogoutView de Django (requiere petición POST)
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]
