import re
from html import escape
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Pedido


# ---------------------------------------------------------------------------
# Utilidades de sanitización
# ---------------------------------------------------------------------------

def sanitize_input(value: str) -> str:
    """Limpia entrada de usuario: strip, elimina caracteres de control y escapa HTML."""
    if not isinstance(value, str):
        return value
    value = value.strip()
    value = re.sub(r'[\x00-\x1f\x7f]', '', value)
    value = escape(value)
    return value


# ---------------------------------------------------------------------------
# Validadores reutilizables
# ---------------------------------------------------------------------------

def validar_telefono(value):
    patron = re.compile(r'^\+?[0-9]{7,15}$')
    if not patron.match(value):
        raise ValidationError('Ingrese un teléfono válido (7-15 dígitos, opcionalmente con +).')


def validar_solo_letras(value):
    if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$', value):
        raise ValidationError('Este campo solo debe contener letras.')


# ---------------------------------------------------------------------------
# Formulario de Registro (formulario clásico — no ModelForm)
# ---------------------------------------------------------------------------

class RegistroForm(forms.Form):
    username = forms.CharField(
        max_length=50,
        label='Usuario',
        widget=forms.TextInput(attrs={'placeholder': 'nombre de usuario', 'autocomplete': 'off'}),
    )
    first_name = forms.CharField(
        max_length=100,
        label='Nombre',
        validators=[validar_solo_letras],
        widget=forms.TextInput(attrs={'placeholder': 'Tu nombre'}),
    )
    last_name = forms.CharField(
        max_length=100,
        label='Apellido',
        validators=[validar_solo_letras],
        widget=forms.TextInput(attrs={'placeholder': 'Tu apellido'}),
    )
    email = forms.EmailField(
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={'placeholder': 'correo@ejemplo.com'}),
    )
    password1 = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'}),
        min_length=8,
    )
    password2 = forms.CharField(
        label='Confirmar contraseña',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'}),
    )

    def clean_username(self):
        username = sanitize_input(self.cleaned_data.get('username', ''))
        if User.objects.filter(username=username).exists():
            raise ValidationError('Ese nombre de usuario ya está en uso.')
        if not re.match(r'^[a-zA-Z0-9_]{3,50}$', username):
            raise ValidationError('El usuario solo puede contener letras, números y guiones bajos (3-50 caracteres).')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower().strip()
        if User.objects.filter(email=email).exists():
            raise ValidationError('Ya existe una cuenta con ese correo.')
        return email

    def clean_first_name(self):
        return sanitize_input(self.cleaned_data.get('first_name', ''))

    def clean_last_name(self):
        return sanitize_input(self.cleaned_data.get('last_name', ''))

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            # IA: error cross-field contraseñas → Solución manual: self.add_error apunta al campo específico
            self.add_error('password2', 'Las contraseñas no coinciden.')
        return cleaned_data


# ---------------------------------------------------------------------------
# ModelForm de Checkout / Pedido
# ---------------------------------------------------------------------------

class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ['direccion', 'telefono']
        widgets = {
            'direccion': forms.TextInput(attrs={'placeholder': 'Av. Ejemplo 123, Lima'}),
            'telefono': forms.TextInput(attrs={'placeholder': '+51 999 999 999'}),
        }
        labels = {
            'direccion': 'Dirección de entrega',
            'telefono': 'Teléfono de contacto',
        }

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono', '')
        telefono = re.sub(r'\s+', '', telefono)
        validar_telefono(telefono)
        return telefono

    def clean_direccion(self):
        direccion = sanitize_input(self.cleaned_data.get('direccion', ''))
        if len(direccion) < 10:
            raise ValidationError('La dirección debe tener al menos 10 caracteres.')
        return direccion

    def clean(self):
        cleaned_data = super().clean()
        direccion = cleaned_data.get('direccion', '')
        telefono = cleaned_data.get('telefono', '')
        # Validación cross-field: no puede ser la misma cadena en ambos campos
        if direccion and telefono and direccion == telefono:
            self.add_error(None, 'La dirección y el teléfono no pueden ser iguales.')
        return cleaned_data


# ---------------------------------------------------------------------------
# Formulario de contacto / búsqueda (formulario clásico adicional)
# ---------------------------------------------------------------------------

class BusquedaForm(forms.Form):
    q = forms.CharField(
        max_length=100,
        required=False,
        label='',
        widget=forms.TextInput(attrs={'placeholder': 'Buscar productos...'}),
    )

    def clean_q(self):
        return sanitize_input(self.cleaned_data.get('q', ''))
