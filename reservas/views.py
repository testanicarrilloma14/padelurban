from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ReservaForm
from .models import Reserva


def registro(request):
    """Gestiona el registro de nuevos usuarios e inicia sesión automáticamente."""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            # Guardamos el nuevo usuario en la base de datos
            usuario = form.save()
            # Iniciamos sesión automáticamente tras el registro
            login(request, usuario)
            # Añadimos un mensaje flash de bienvenida
            messages.success(
                request,
                f'¡Bienvenido/a a PadelUrban, {usuario.username}! Tu cuenta se ha creado correctamente.',
            )
            return redirect('lista_reservas')
    else:
        form = UserCreationForm()

    return render(request, 'registro.html', {'form': form})


@login_required
def lista_reservas(request):
    """Muestra todas las reservas ordenadas cronológicamente por fecha y hora."""
    reservas = (
        Reserva.objects.select_related('pista', 'usuario')
        .order_by('fecha', 'hora_inicio')
    )
    return render(
        request,
        'reservas/lista_reservas.html',
        {'reservas': reservas},
    )


@login_required
def crear_reserva(request):
    """Permite al usuario autenticado crear una nueva reserva validando horario y solapamientos."""
    if request.method == 'POST':
        # Pasamos una instancia con el usuario ya asignado antes de la validación del modelo
        instancia = Reserva(usuario=request.user)
        form = ReservaForm(request.POST, instance=instancia)
        if form.is_valid():
            # commit=False permite completar o ajustar la instancia antes de guardarla en BD
            reserva = form.save(commit=False)
            reserva.usuario = request.user
            reserva.save()
            messages.success(request, 'Reserva creada correctamente.')
            return redirect('lista_reservas')
    else:
        form = ReservaForm()

    return render(request, 'reservas/reserva_form.html', {'form': form})


@login_required
@require_POST
def cancelar_reserva(request, pk):
    """Cancela (elimina) una reserva mediante POST solo si pertenece al usuario conectado."""
    reserva = get_object_or_404(Reserva, pk=pk)

    # Impedimos que un usuario elimine reservas que pertenecen a otro
    if reserva.usuario != request.user:
        messages.error(request, 'No tienes permiso para cancelar la reserva de otro usuario.')
        return redirect('lista_reservas')

    reserva.delete()
    messages.success(request, 'Reserva cancelada correctamente.')
    return redirect('lista_reservas')
