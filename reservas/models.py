from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Pista(models.Model):
    """Representa una pista de pádel disponible para reservar."""

    # Nombre identificador único de la pista (ej. "Pista 1", "Central")
    nombre = models.CharField(max_length=100, unique=True)
    # Indica si la pista está cubierta o al aire libre
    techada = models.BooleanField(default=False)
    # Permite desactivar temporalmente una pista sin eliminarla
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Pista'
        verbose_name_plural = 'Pistas'

    def __str__(self):
        return self.nombre


class Reserva(models.Model):
    """Representa la reserva de una pista por un usuario en una fecha y tramo horario."""

    # ── Constantes de reglas de negocio ──────────────────────────────────
    # Tiempo mínimo de antelación para poder crear una reserva
    ANTELACION_MINIMA = timedelta(hours=1)
    # Duración máxima permitida de una reserva en minutos
    DURACION_MAXIMA_MIN = 180
    # Margen antes del inicio a partir del cual ya no se puede cancelar
    MARGEN_CANCELACION = timedelta(hours=1)

    # Usuario que realiza la reserva; si se elimina el usuario, se eliminan sus reservas
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reservas',
    )
    # Pista reservada; si se elimina la pista, se eliminan sus reservas asociadas
    pista = models.ForeignKey(
        Pista,
        on_delete=models.CASCADE,
        related_name='reservas',
    )
    # Día y franja horaria de la reserva
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

    class Meta:
        # Orden cronológico por fecha y hora de inicio
        ordering = ['fecha', 'hora_inicio']
        verbose_name = 'Reserva'
        verbose_name_plural = 'Reservas'

    def __str__(self):
        return f'{self.pista} - {self.fecha} ({self.hora_inicio:%H:%M} - {self.hora_fin:%H:%M})'

    def duracion_minutos(self):
        """Calcula la duración de la reserva en minutos ignorando los segundos."""
        if self.hora_inicio is None or self.hora_fin is None:
            return 0
        # Convertimos horas y minutos a minutos totales para ignorar segundos y microsegundos
        minutos_inicio = self.hora_inicio.hour * 60 + self.hora_inicio.minute
        minutos_fin = self.hora_fin.hour * 60 + self.hora_fin.minute
        return minutos_fin - minutos_inicio

    def inicio_datetime(self):
        """Devuelve la fecha y hora de inicio como datetime aware en la zona horaria del proyecto."""
        if self.fecha is None or self.hora_inicio is None:
            return None
        # Combinamos fecha y hora en un datetime naive y lo convertimos a aware
        # usando la zona horaria definida en settings.TIME_ZONE ('Europe/Madrid')
        dt_naive = datetime.combine(self.fecha, self.hora_inicio)
        return timezone.make_aware(dt_naive)

    def puede_cancelar(self):
        """Devuelve True solo si aún queda al menos MARGEN_CANCELACION antes del inicio."""
        inicio = self.inicio_datetime()
        if inicio is None:
            return False
        # timezone.now() devuelve la hora actual en UTC como datetime aware;
        # la comparación con otro datetime aware funciona correctamente
        return timezone.now() < inicio - self.MARGEN_CANCELACION

    def clean(self):
        """Valida coherencia horaria, antelación, duración máxima y solapamientos."""
        super().clean()

        # Comprobamos que ambos campos horarios tengan valor antes de compararlos
        if self.hora_inicio and self.hora_fin:
            # La hora de fin debe ser posterior a la de inicio
            if self.hora_fin <= self.hora_inicio:
                raise ValidationError(
                    'La hora de fin debe ser posterior a la hora de inicio.'
                )

            # Validación de antelación mínima (solo si tenemos fecha)
            if self.fecha:
                inicio = self.inicio_datetime()
                if inicio is not None and inicio < timezone.now() + self.ANTELACION_MINIMA:
                    raise ValidationError(
                        'Debes reservar con al menos 1 hora de antelación.'
                    )

            # Validación de duración máxima
            if self.duracion_minutos() > self.DURACION_MAXIMA_MIN:
                raise ValidationError(
                    'La reserva no puede durar más de 3 horas.'
                )

            # Comprobamos si existe otra reserva en la misma pista y fecha cuyo tramo se solape
            if self.pista_id and self.fecha:
                solapadas = (
                    Reserva.objects.filter(
                        pista=self.pista,
                        fecha=self.fecha,
                        hora_inicio__lt=self.hora_fin,
                        hora_fin__gt=self.hora_inicio,
                    )
                    .exclude(pk=self.pk)
                )
                if solapadas.exists():
                    raise ValidationError(
                        'Ya existe otra reserva para esta pista en el horario seleccionado.'
                    )
