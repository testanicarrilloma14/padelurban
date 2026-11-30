from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import ReservaForm
from .models import Pista, Reserva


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
    """Muestra las reservas ordenadas cronológicamente aplicando filtros GET de forma segura."""
    reservas = (
        Reserva.objects.select_related('pista', 'usuario')
        .order_by('fecha', 'hora_inicio')
    )

    # Leemos los parámetros de filtrado enviados por GET
    fecha_desde_str = request.GET.get('fecha_desde', '').strip()
    fecha_hasta_str = request.GET.get('fecha_hasta', '').strip()
    pista_id = request.GET.get('pista', '').strip()
    tipo = request.GET.get('tipo', 'todas').strip()
    solo_mias = request.GET.get('solo_mias') == 'on'

    # Validamos las fechas antes de filtrar para evitar errores si llegan con formato incorrecto
    if fecha_desde_str:
        fecha_desde = parse_date(fecha_desde_str)
        if fecha_desde is not None:
            reservas = reservas.filter(fecha__gte=fecha_desde)
        else:
            messages.warning(request, 'La fecha "desde" no es válida y no se ha aplicado.')
            fecha_desde_str = ''

    if fecha_hasta_str:
        fecha_hasta = parse_date(fecha_hasta_str)
        if fecha_hasta is not None:
            reservas = reservas.filter(fecha__lte=fecha_hasta)
        else:
            messages.warning(request, 'La fecha "hasta" no es válida y no se ha aplicado.')
            fecha_hasta_str = ''

    # Filtramos por pista si el identificador es numérico válido
    if pista_id:
        if pista_id.isdigit():
            reservas = reservas.filter(pista_id=int(pista_id))
        else:
            pista_id = ''

    # Filtramos por tipo de pista (techada o exterior)
    if tipo == 'techada':
        reservas = reservas.filter(pista__techada=True)
    elif tipo == 'exterior':
        reservas = reservas.filter(pista__techada=False)
    else:
        tipo = 'todas'

    # Filtramos para mostrar solo las reservas del usuario autenticado si marcó la casilla
    if solo_mias:
        reservas = reservas.filter(usuario=request.user)

    # Datos para las tarjetas resumen de la cabecera (no dependen de los filtros)
    hoy = timezone.localdate()
    resumen = {
        'mis_proximas': Reserva.objects.filter(usuario=request.user, fecha__gte=hoy).count(),
        'total_reservas': Reserva.objects.count(),
        'pistas_activas': Pista.objects.filter(activa=True).count(),
    }

    contexto = {
        'resumen': resumen,
        'reservas': reservas,
        'pistas': Pista.objects.all(),
        'filtros': {
            'fecha_desde': fecha_desde_str,
            'fecha_hasta': fecha_hasta_str,
            'pista': pista_id,
            'tipo': tipo,
            'solo_mias': solo_mias,
        },
        'hay_filtros': any([fecha_desde_str, fecha_hasta_str, pista_id, tipo != 'todas', solo_mias]),
    }
    return render(request, 'reservas/lista_reservas.html', contexto)


@login_required
def crear_reserva(request):
    """Permite al usuario autenticado crear una nueva reserva validando horario y solapamientos."""
    # Obtenemos las pistas activas para mostrarlas como tarjetas seleccionables
    pistas_activas = Pista.objects.filter(activa=True)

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

    return render(
        request,
        'reservas/reserva_form.html',
        {'form': form, 'pistas_activas': pistas_activas},
    )


@login_required
@require_POST
def cancelar_reserva(request, pk):
    """Cancela (elimina) una reserva mediante POST solo si pertenece al usuario conectado."""
    reserva = get_object_or_404(Reserva, pk=pk)

    # Impedimos que un usuario elimine reservas que pertenecen a otro
    if reserva.usuario != request.user:
        messages.error(request, 'No tienes permiso para cancelar la reserva de otro usuario.')
        return redirect('lista_reservas')

    # Comprobamos si aún se puede cancelar según el margen de cancelación
    if not reserva.puede_cancelar():
        messages.error(
            request,
            'Solo puedes cancelar hasta 1 hora antes del inicio.',
        )
        return redirect('lista_reservas')

    reserva.delete()
    messages.success(request, 'Reserva cancelada correctamente.')
    return redirect('lista_reservas')
