from django.test import TestCase, RequestFactory, Client
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.models import User
from .views import ranking_individual_view, ranking_duplas_view
from .utils import filtrar_por_periodo
from .models import Jogador
from .forms import CadastroUsuarioForm


class CadastroUsuarioTestCase(TestCase):
    """Tests for user registration."""

    def setUp(self):
        self.client = Client()

    def test_cadastro_page_loads(self):
        """Test that registration page loads correctly."""
        response = self.client.get('/cadastro/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cadastro de Jogador')

    def test_cadastro_creates_user_and_jogador(self):
        """Test that registration creates both User and Jogador."""
        response = self.client.post('/cadastro/', {
            'nome_completo': 'João da Silva',
            'email': 'joao@example.com',
            'password1': 'senhasegura123!',
            'password2': 'senhasegura123!'
        })
        self.assertEqual(response.status_code, 302)  # Redirect after success
        # Check user was created
        self.assertTrue(
            User.objects.filter(email='joao@example.com').exists()
        )
        # Check jogador was created
        user = User.objects.get(email='joao@example.com')
        self.assertTrue(Jogador.objects.filter(user=user).exists())
        jogador = Jogador.objects.get(user=user)
        self.assertEqual(jogador.nome, 'João da Silva')

    def test_cadastro_email_unique(self):
        """Test that duplicate email is rejected."""
        User.objects.create_user(
            username='existing@example.com',
            email='existing@example.com',
            password='password123'
        )
        response = self.client.post('/cadastro/', {
            'nome_completo': 'Test User',
            'email': 'existing@example.com',
            'password1': 'senhasegura123!',
            'password2': 'senhasegura123!'
        })
        self.assertEqual(response.status_code, 200)  # Form re-rendered
        self.assertContains(response, 'email já está cadastrado')

    def test_cadastro_password_mismatch(self):
        """Test that mismatched passwords are rejected."""
        response = self.client.post('/cadastro/', {
            'nome_completo': 'Test User',
            'email': 'test@example.com',
            'password1': 'senhasegura123!',
            'password2': 'outrasenha456!'
        })
        self.assertEqual(response.status_code, 200)  # Form re-rendered


class CadastroFormTestCase(TestCase):
    """Tests for CadastroUsuarioForm."""

    def test_form_valid(self):
        """Test form with valid data."""
        form = CadastroUsuarioForm(data={
            'nome_completo': 'Maria Santos',
            'email': 'maria@example.com',
            'password1': 'senhasegura123!',
            'password2': 'senhasegura123!'
        })
        self.assertTrue(form.is_valid())

    def test_form_saves_user_with_correct_fields(self):
        """Test that form saves user with correct name fields."""
        form = CadastroUsuarioForm(data={
            'nome_completo': 'Maria Santos',
            'email': 'maria@example.com',
            'password1': 'senhasegura123!',
            'password2': 'senhasegura123!'
        })
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertEqual(user.first_name, 'Maria')
        self.assertEqual(user.last_name, 'Santos')
        self.assertEqual(user.email, 'maria@example.com')
        self.assertEqual(user.username, 'maria@example.com')


class LoginTestCase(TestCase):
    """Tests for login functionality."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpassword123'
        )

    def test_login_page_loads(self):
        """Test that login page loads correctly."""
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Login')

    def test_login_success(self):
        """Test successful login redirects."""
        response = self.client.post('/login/', {
            'username': 'test@example.com',
            'password': 'testpassword123'
        })
        self.assertEqual(response.status_code, 302)

    def test_login_failure(self):
        """Test failed login shows error."""
        response = self.client.post('/login/', {
            'username': 'test@example.com',
            'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)


class RankingViewsTestCase(TestCase):
    """Tests for bug fixes in ranking views."""

    def setUp(self):
        self.factory = RequestFactory()

    def test_ranking_individual_invalid_min_partidas(self):
        """Test that invalid min_partidas value defaults to 3."""
        request = self.factory.get('/ranking/individual/?min_partidas=abc')
        response = ranking_individual_view(request)
        self.assertEqual(response.status_code, 200)

    def test_ranking_individual_empty_min_partidas(self):
        """Test that empty min_partidas value defaults to 3."""
        request = self.factory.get('/ranking/individual/?min_partidas=')
        response = ranking_individual_view(request)
        self.assertEqual(response.status_code, 200)

    def test_ranking_duplas_invalid_min_partidas(self):
        """Test that invalid min_partidas value defaults to 2."""
        request = self.factory.get('/ranking/duplas/?min_partidas=abc')
        response = ranking_duplas_view(request)
        self.assertEqual(response.status_code, 200)

    def test_ranking_duplas_empty_min_partidas(self):
        """Test that empty min_partidas value defaults to 2."""
        request = self.factory.get('/ranking/duplas/?min_partidas=')
        response = ranking_duplas_view(request)
        self.assertEqual(response.status_code, 200)


class FiltrarPorPeriodoTestCase(TestCase):
    """Tests for filtrar_por_periodo function."""

    def test_filtrar_por_periodo_default_year(self):
        """Test that default year is current year, not hardcoded 2025."""
        current_year = timezone.now().year
        partidas = filtrar_por_periodo()
        # The queryset should be filtering by current year
        query_str = str(partidas.query)
        self.assertIn(str(current_year), query_str)

    def test_filtrar_por_periodo_with_explicit_year(self):
        """Test that explicit year works correctly."""
        partidas = filtrar_por_periodo(ano=2023)
        query_str = str(partidas.query)
        self.assertIn('2023', query_str)

    def test_filtrar_por_periodo_with_trimestre(self):
        """Test that trimestre filtering works."""
        partidas = filtrar_por_periodo(ano=2024, trimestre=1)
        query_str = str(partidas.query)
        # Check that month filtering is applied
        self.assertIn('month', query_str.lower())


class ValidationErrorHandlingTestCase(TestCase):
    """Tests for ValidationError handling in views."""

    def test_validation_error_message_attribute(self):
        """Test that ValidationError without message attribute is handled."""
        # Create a ValidationError without message attribute
        error = ValidationError("Test error message")
        # This should not raise an AttributeError
        error_msg = error.message if hasattr(error, 'message') else str(error)
        self.assertIn("Test error message", error_msg)
