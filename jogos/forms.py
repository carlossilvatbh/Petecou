from django import forms
from django.utils import timezone

from .models import Dupla, Partida
from .ott import normalize_email


class SolicitarOTTForm(forms.Form):
    """Form to request a one-time token (OTT) via registered email."""

    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(
            attrs={
                'placeholder': 'Digite seu email cadastrado',
                'autocomplete': 'email',
                'autofocus': True,
            }
        ),
    )

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))


class VerificarOTTForm(forms.Form):
    """Form to verify a 6-digit OTT code sent by email."""

    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(
            attrs={
                'placeholder': 'Digite seu email cadastrado',
                'autocomplete': 'email',
            }
        ),
    )
    codigo = forms.CharField(
        label='Código de Acesso (6 dígitos)',
        min_length=6,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                'placeholder': '000000',
                'inputmode': 'numeric',
                'maxlength': '6',
                'autocomplete': 'one-time-code',
            }
        ),
    )

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))

    def clean_codigo(self):
        codigo = (self.cleaned_data.get('codigo') or '').replace(' ', '').strip()
        if not codigo.isdigit() or len(codigo) != 6:
            raise forms.ValidationError(
                'Informe um código numérico de 6 dígitos.'
            )
        return codigo


class LancarResultadoForm(forms.ModelForm):
    """ModelForm for recording a match result with Partida validation."""

    dupla1 = forms.ModelChoiceField(
        queryset=Dupla.objects.prefetch_related('jogadores'),
        label='Dupla 1',
        empty_label='Selecione uma dupla...',
    )
    dupla2 = forms.ModelChoiceField(
        queryset=Dupla.objects.prefetch_related('jogadores'),
        label='Dupla 2',
        empty_label='Selecione uma dupla...',
    )
    pontos_dupla1 = forms.IntegerField(
        min_value=0,
        max_value=20,
        label='Pontos Dupla 1',
    )
    pontos_dupla2 = forms.IntegerField(
        min_value=0,
        max_value=20,
        label='Pontos Dupla 2',
    )
    data = forms.DateField(
        required=False,
        label='Data da Partida',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    vai_a_dois = forms.BooleanField(
        required=False,
        label='Vai a 2',
    )

    class Meta:
        model = Partida
        fields = [
            'dupla1',
            'dupla2',
            'pontos_dupla1',
            'pontos_dupla2',
            'data',
            'vai_a_dois',
        ]

    def clean_data(self):
        return self.cleaned_data.get('data') or timezone.now().date()

    def clean(self):
        cleaned_data = super().clean()
        dupla1 = cleaned_data.get('dupla1')
        dupla2 = cleaned_data.get('dupla2')
        if dupla1 and dupla2 and dupla1 == dupla2:
            raise forms.ValidationError(
                'Uma dupla não pode jogar contra si mesma!'
            )
        return cleaned_data

    def _post_clean(self):
        # Avoid running Partida.clean() when field/form errors leave None values.
        if self.errors:
            return
        super()._post_clean()
