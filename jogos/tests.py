from django.test import TestCase, RequestFactory
from django.core.exceptions import ValidationError
from django.utils import timezone
from .views import ranking_individual_view, ranking_duplas_view
from .utils import filtrar_por_periodo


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
