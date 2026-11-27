from django.contrib import admin

from .models import Pista, Reserva


@admin.register(Pista)
class PistaAdmin(admin.ModelAdmin):
    """Configuración del panel de administración para las pistas."""

    list_display = ('nombre', 'techada', 'activa')
    list_filter = ('techada', 'activa')
    search_fields = ('nombre',)


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    """Configuración del panel de administración para las reservas."""

    list_display = ('pista', 'usuario', 'fecha', 'hora_inicio', 'hora_fin', 'duracion_minutos')
    list_filter = ('fecha', 'pista')
    search_fields = ('pista__nombre', 'usuario__username')
