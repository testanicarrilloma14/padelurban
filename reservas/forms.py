from django import forms

from .models import Pista, Reserva


class ReservaForm(forms.ModelForm):
    """Formulario para crear una reserva de pista sin exponer el campo usuario."""

    class Meta:
        model = Reserva
        # Excluimos 'usuario' porque se asignará automáticamente al usuario autenticado
        fields = ['pista', 'fecha', 'hora_inicio', 'hora_fin']
        labels = {
            'pista': 'Pista',
            'fecha': 'Fecha',
            'hora_inicio': 'Hora de inicio',
            'hora_fin': 'Hora de fin',
        }
        # Widgets HTML5 nativos con clases de Bootstrap 5
        widgets = {
            'pista': forms.Select(attrs={'class': 'form-select'}),
            'fecha': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date', 'class': 'form-control'},
            ),
            'hora_inicio': forms.TimeInput(
                format='%H:%M',
                attrs={'type': 'time', 'class': 'form-control'},
            ),
            'hora_fin': forms.TimeInput(
                format='%H:%M',
                attrs={'type': 'time', 'class': 'form-control'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Mostramos únicamente las pistas que estén activas en el desplegable
        self.fields['pista'].queryset = Pista.objects.filter(activa=True)
        self.fields['pista'].empty_label = 'Selecciona una pista'
