from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm


class CadastroUsuarioForm(UserCreationForm):
    """Form for user registration with full name and email."""
    nome_completo = forms.CharField(
        max_length=100,
        required=True,
        label='Nome Completo',
        widget=forms.TextInput(attrs={
            'placeholder': 'Digite seu nome completo'
        })
    )
    email = forms.EmailField(
        required=True,
        label='Email',
        widget=forms.EmailInput(attrs={
            'placeholder': 'Digite seu email'
        })
    )

    class Meta:
        model = User
        fields = ['nome_completo', 'email', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Este email já está cadastrado.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        # Use email as username
        user.username = self.cleaned_data['email']
        # Split full name into first and last name
        nome_completo = self.cleaned_data['nome_completo']
        partes_nome = nome_completo.split(' ', 1)
        user.first_name = partes_nome[0]
        user.last_name = partes_nome[1] if len(partes_nome) > 1 else ''
        if commit:
            user.save()
        return user
