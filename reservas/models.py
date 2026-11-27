from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models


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

    def clean(self):
        """Valida la coherencia horaria y evita solapamientos en la misma pista y fecha."""
        super().clean()

        # Comprobamos que ambos campos horarios tengan valor antes de compararlos
        if self.hora_inicio and self.hora_fin:
            if self.hora_fin <= self.hora_inicio:
                raise ValidationError(
                    'La hora de fin debe ser posterior a la hora de inicio.'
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
