"""
Configuración principal de URLs para el proyecto padelurban.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Panel de administración de Django
    path('admin/', admin.site.urls),
    # Rutas de la aplicación reservas (incluye raíz, autenticación y reservas)
    path('', include('reservas.urls')),
]
