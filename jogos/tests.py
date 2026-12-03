from datetime import date, timedelta
import re

from django.conf import settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Dupla, Jogador, LoginToken, Partida
from .utils import filtrar_por_periodo, ranking_duplas, ranking_individual
from .views import ranking_duplas_view, ranking_individual_view


def _extract_code_and_token(email_body):
    """Extract the 6-digit OTT code and magic link token from an email body."""
    code_match = re.search(r'(?m)^(\d{6})$', email_body)
    token_match = re.search(r'/login/ott/([^/\s]+)/', email_body)
    code = code_match.group(1) if code_match else None
    token = token_match.group(1) if token_match else None
    return code, token


class OTTAuthenticationTestCase(TestCase):
    """Tests for One-Time Token (OTT) authentication for pre-registered emails."""

    def setUp(self):
        self.client = Client()

    def test_jogador_pre_registered_creates_user_with_unusable_password(self):
        """Pre-registered Jogador without User can log in via 6-digit OTT code."""
        jogador = Jogador.objects.create(
            nome='João da Silva',
            email='  JOAO@Example.com ',
        )
        self.assertEqual(jogador.email, 'joao@example.com')

        resp = self.client.post(reverse('login'), {'email': 'JOAO@example.com'})
        self.assertRedirects(resp, reverse('ott_verify'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['joao@example.com'])

        code, token = _extract_code_and_token(mail.outbox[0].body)
        self.assertIsNotNone(code)
        self.assertIsNotNone(token)
        self.assertEqual(LoginToken.objects.filter(email='joao@example.com').count(), 1)

        verify_resp = self.client.post(
            reverse('ott_verify'),
            {'email': 'joao@example.com', 'codigo': code},
        )
        self.assertRedirects(verify_resp, reverse('jogos:home'))

        jogador.refresh_from_db()
        self.assertIsNotNone(jogador.user)
        self.assertEqual(jogador.user.email, 'joao@example.com')
        self.assertEqual(jogador.user.first_name, 'João')
        self.assertEqual(jogador.user.last_name, 'da Silva')
        self.assertFalse(jogador.user.has_usable_password())

        # Session is authenticated
        self.assertEqual(int(self.client.session['_auth_user_id']), jogador.user.pk)

    def test_active_user_magic_link_get_does_not_consume_post_consumes(self):
        """GET magic link renders confirmation without consuming; POST consumes & logs in."""
        user = User.objects.create_user(
            username='ativo@example.com',
            email='ativo@example.com',
            password='unused-password',
            is_active=True,
        )

        self.client.post(reverse('login'), {'email': 'ativo@example.com'})
        self.assertEqual(len(mail.outbox), 1)
        _, raw_token = _extract_code_and_token(mail.outbox[0].body)
        self.assertIsNotNone(raw_token)

        magic_url = reverse('ott_magic_link', args=[raw_token])
        get_resp = self.client.get(magic_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'ativo@example.com')

        token_obj = LoginToken.objects.get(email='ativo@example.com')
        self.assertIsNone(token_obj.used_at)
        self.assertNotIn('_auth_user_id', self.client.session)

        post_resp = self.client.post(magic_url)
        self.assertRedirects(post_resp, reverse('jogos:home'))

        token_obj.refresh_from_db()
        self.assertIsNotNone(token_obj.used_at)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_active_user_with_jogador_magic_link_links_jogador(self):
        """Active pre-registered User without linked Jogador links on OTT login."""
        user = User.objects.create_user(
            username='maria@example.com',
            email='maria@example.com',
            is_active=True,
        )
        jogador = Jogador.objects.create(nome='Maria', email='maria@example.com')

        self.client.post(reverse('login'), {'email': 'maria@example.com'})
        _, raw_token = _extract_code_and_token(mail.outbox[0].body)

        post_resp = self.client.post(reverse('ott_magic_link', args=[raw_token]))
        self.assertRedirects(post_resp, reverse('jogos:home'))
        jogador.refresh_from_db()
        self.assertEqual(jogador.user, user)

    def test_unregistered_email_does_not_create_token_or_send_email_or_leak(self):
        """Unregistered email redirects to ott_verify identically without token/email."""
        Jogador.objects.create(nome='Outro', email='outro@example.com')

        resp_unreg = self.client.post(
            reverse('login'),
            {'email': 'desconhecido@example.com'},
            follow=True,
        )
        self.assertEqual(resp_unreg.redirect_chain[-1][0], reverse('ott_verify'))
        self.assertEqual(LoginToken.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        unreg_msgs = [m.message for m in resp_unreg.context['messages']]

        # Compare against registered email response message to ensure no enumeration leak
        resp_reg = self.client.post(
            reverse('login'),
            {'email': 'outro@example.com'},
            follow=True,
        )
        reg_msgs = [m.message for m in resp_reg.context['messages']]
        self.assertEqual(unreg_msgs, reg_msgs)

    def test_inactive_user_cannot_request_or_login_via_ott(self):
        """Inactive User does not receive token/email and cannot log in."""
        inactive_user = User.objects.create_user(
            username='inativo@example.com',
            email='inativo@example.com',
            is_active=False,
        )
        Jogador.objects.create(
            nome='Inativo',
            email='inativo@example.com',
            user=inactive_user,
        )

        resp = self.client.post(reverse('login'), {'email': 'inativo@example.com'})
        self.assertRedirects(resp, reverse('ott_verify'))
        self.assertEqual(LoginToken.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_inactive_linked_user_without_user_email_cannot_login_via_ott(self):
        """Inactive linked User (even without User.email) cannot request OTT."""
        inactive_user = User.objects.create_user(
            username='inativo_sem_email',
            email='',
            is_active=False,
        )
        Jogador.objects.create(
            nome='Inativo Sem Email',
            email='inativo2@example.com',
            user=inactive_user,
        )

        resp = self.client.post(reverse('login'), {'email': 'inativo2@example.com'})
        self.assertRedirects(resp, reverse('ott_verify'))
        self.assertEqual(LoginToken.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_active_linked_user_without_user_email_reused_not_duplicated(self):
        """Active linked User without User.email is reused rather than duplicated."""
        linked_user = User.objects.create_user(
            username='vinculado',
            email='',
            is_active=True,
        )
        jogador = Jogador.objects.create(
            nome='Vinculado',
            email='vinculado@example.com',
            user=linked_user,
        )

        self.client.post(reverse('login'), {'email': 'vinculado@example.com'})
        code, _ = _extract_code_and_token(mail.outbox[0].body)
        resp = self.client.post(
            reverse('ott_verify'),
            {'email': 'vinculado@example.com', 'codigo': code},
        )
        self.assertRedirects(resp, reverse('jogos:home'))
        self.assertEqual(User.objects.count(), 1)
        jogador.refresh_from_db()
        self.assertEqual(jogador.user, linked_user)
        self.assertEqual(int(self.client.session['_auth_user_id']), linked_user.pk)

    def test_single_use_code_and_magic_link(self):
        """Reusing the same 6-digit code or magic link fails."""
        Jogador.objects.create(nome='Carlos', email='carlos@example.com')
        self.client.post(reverse('login'), {'email': 'carlos@example.com'})
        code, raw_token = _extract_code_and_token(mail.outbox[0].body)

        # First verification succeeds
        resp1 = self.client.post(
            reverse('ott_verify'),
            {'email': 'carlos@example.com', 'codigo': code},
        )
        self.assertRedirects(resp1, reverse('jogos:home'))

        # Logout and attempt to reuse same code
        self.client.post(reverse('logout'))
        resp2 = self.client.post(
            reverse('ott_verify'),
            {'email': 'carlos@example.com', 'codigo': code},
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Attempt to reuse magic link from same token
        magic_url = reverse('ott_magic_link', args=[raw_token])
        get_resp = self.client.get(magic_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertIsNone(get_resp.context['token_obj'])

        post_resp = self.client.post(magic_url)
        self.assertEqual(post_resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_expired_token_fails_code_and_magic_link(self):
        """Expired token fails both code verification and magic link."""
        Jogador.objects.create(nome='Ana', email='ana@example.com')
        self.client.post(reverse('login'), {'email': 'ana@example.com'})
        code, raw_token = _extract_code_and_token(mail.outbox[0].body)

        LoginToken.objects.filter(email='ana@example.com').update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )

        verify_resp = self.client.post(
            reverse('ott_verify'),
            {'email': 'ana@example.com', 'codigo': code},
        )
        self.assertEqual(verify_resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        magic_url = reverse('ott_magic_link', args=[raw_token])
        get_resp = self.client.get(magic_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertIsNone(get_resp.context['token_obj'])

        post_resp = self.client.post(magic_url)
        self.assertEqual(post_resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_brute_force_five_wrong_attempts_invalidates_token(self):
        """5 wrong code attempts invalidate token so even real 6th attempt fails."""
        Jogador.objects.create(nome='Bruno', email='bruno@example.com')
        self.client.post(reverse('login'), {'email': 'bruno@example.com'})
        real_code, raw_token = _extract_code_and_token(mail.outbox[0].body)
        wrong_code = '000000' if real_code != '000000' else '111111'

        for _ in range(settings.OTT_MAX_ATTEMPTS):
            resp = self.client.post(
                reverse('ott_verify'),
                {'email': 'bruno@example.com', 'codigo': wrong_code},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertNotIn('_auth_user_id', self.client.session)

        token_obj = LoginToken.objects.get(email='bruno@example.com')
        self.assertEqual(token_obj.attempts, settings.OTT_MAX_ATTEMPTS)
        self.assertIsNotNone(token_obj.used_at)

        # 6th attempt with the real code must still be rejected
        resp_real = self.client.post(
            reverse('ott_verify'),
            {'email': 'bruno@example.com', 'codigo': real_code},
        )
        self.assertEqual(resp_real.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Magic link for invalidated token must also fail
        post_magic = self.client.post(reverse('ott_magic_link', args=[raw_token]))
        self.assertEqual(post_magic.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_cooldown_prevents_second_token_and_email(self):
        """Second request within OTT_COOLDOWN_SECONDS does not issue new token/email."""
        Jogador.objects.create(nome='Pedro', email='pedro@example.com')

        resp1 = self.client.post(reverse('login'), {'email': 'pedro@example.com'})
        self.assertRedirects(resp1, reverse('ott_verify'))
        self.assertEqual(LoginToken.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

        resp2 = self.client.post(reverse('login'), {'email': 'pedro@example.com'})
        self.assertRedirects(resp2, reverse('ott_verify'))
        self.assertEqual(LoginToken.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_cadastro_redirects_to_login_without_creating_user(self):
        """GET and POST to /cadastro/ redirect to /login/ without creating any user."""
        get_resp = self.client.get(reverse('jogos:cadastro'))
        self.assertRedirects(get_resp, reverse('login'))

        post_resp = self.client.post(
            reverse('jogos:cadastro'),
            {
                'nome_completo': 'Novo Usuário',
                'email': 'novo@example.com',
                'password1': 'senhasegura123!',
                'password2': 'senhasegura123!',
            },
        )
        self.assertRedirects(post_resp, reverse('login'))
        self.assertFalse(User.objects.exists())

    def test_post_logout_ends_authenticated_session(self):
        """POST /logout/ ends the authenticated session."""
        user = User.objects.create_user(
            username='sair@example.com',
            email='sair@example.com',
            is_active=True,
        )
        self.client.force_login(user)
        self.assertIn('_auth_user_id', self.client.session)

        resp = self.client.post(reverse('logout'))
        self.assertRedirects(resp, reverse('jogos:home'))
        self.assertNotIn('_auth_user_id', self.client.session)


class JogadorModelTestCase(TestCase):
    """Tests for Jogador.email normalization and null/empty handling."""

    def test_email_normalization_on_save(self):
        """Whitespace and uppercase in Jogador.email are normalized on save."""
        j = Jogador.objects.create(nome='Lucas', email='  LUCAS.Test@Example.COM  ')
        j.refresh_from_db()
        self.assertEqual(j.email, 'lucas.test@example.com')

    def test_multiple_players_without_email_allowed(self):
        """Multiple players with email='' or None can be saved without IntegrityError."""
        j1 = Jogador.objects.create(nome='Sem Email 1', email='')
        j2 = Jogador.objects.create(nome='Sem Email 2', email='   ')
        j3 = Jogador.objects.create(nome='Sem Email 3', email=None)

        self.assertIsNone(j1.email)
        self.assertIsNone(j2.email)
        self.assertIsNone(j3.email)
        self.assertEqual(Jogador.objects.count(), 3)


class HealthCheckTestCase(TestCase):
    """Tests for health_check endpoint security."""

    def test_health_check_returns_only_status_and_database(self):
        """health_check must not expose sensitive configuration fields."""
        resp = self.client.get(reverse('jogos:health_check'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(set(data.keys()), {'status', 'database'})
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['database'], 'connected')
        for forbidden_key in (
            'allowed_hosts',
            'debug',
            'secret_key_configured',
            'render_hostname',
        ):
            self.assertNotIn(forbidden_key, data)


class PartidaValidationAndLancarResultadoTestCase(TestCase):
    """Tests for Partida.clean() and lancar_resultado_view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='player@example.com',
            email='player@example.com',
            is_active=True,
        )
        self.j1 = Jogador.objects.create(nome='Jogador 1')
        self.j2 = Jogador.objects.create(nome='Jogador 2')
        self.j3 = Jogador.objects.create(nome='Jogador 3')
        self.j4 = Jogador.objects.create(nome='Jogador 4')

        self.d1 = Dupla.objects.create()
        self.d1.jogadores.set([self.j1, self.j2])

        self.d2 = Dupla.objects.create()
        self.d2.jogadores.set([self.j3, self.j4])

        self.d_overlap = Dupla.objects.create()
        self.d_overlap.jogadores.set([self.j1, self.j3])

    def test_partida_clean_none_scores_does_not_raise_type_error(self):
        """Partida.clean() handles None scores without raising TypeError."""
        partida = Partida(
            dupla1=self.d1,
            dupla2=self.d2,
            pontos_dupla1=None,
            pontos_dupla2=None,
        )
        partida.clean()

    def test_partida_clean_validation_rules(self):
        """Partida.clean() rejects ties, >20, <20 with diff <2, same dupla, and overlap."""
        invalid_cases = [
            Partida(dupla1=self.d1, dupla2=self.d1, pontos_dupla1=20, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d_overlap, pontos_dupla1=20, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=18, pontos_dupla2=18),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=21, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=15, pontos_dupla2=22),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=19, pontos_dupla2=18),
        ]
        for partida in invalid_cases:
            with self.assertRaises(ValidationError):
                partida.clean()

    def test_lancar_resultado_requires_login(self):
        """Anonymous user is redirected to /login/?next=/lancar-resultado/."""
        url = reverse('jogos:lancar_resultado')
        resp = self.client.get(url)
        self.assertRedirects(resp, f"{reverse('login')}?next={url}")

    def test_lancar_resultado_rejects_invalid_submissions(self):
        """lancar_resultado_view rejects same dupla, shared player, and invalid scores."""
        self.client.force_login(self.user)
        url = reverse('jogos:lancar_resultado')

        bad_payloads = [
            {'dupla1': self.d1.pk, 'dupla2': self.d1.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d_overlap.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 18, 'pontos_dupla2': 18},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 21, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 19, 'pontos_dupla2': 18},
        ]
        for payload in bad_payloads:
            resp = self.client.post(url, payload)
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(resp.context['form'].is_valid())
            self.assertEqual(Partida.objects.count(), 0)

    def test_lancar_resultado_saves_valid_match_and_capotinho_message(self):
        """Valid submission saves Partida and displays success & capotinho messages."""
        self.client.force_login(self.user)
        url = reverse('jogos:lancar_resultado')

        resp = self.client.post(
            url,
            {
                'dupla1': self.d1.pk,
                'dupla2': self.d2.pk,
                'pontos_dupla1': 20,
                'pontos_dupla2': 9,
                'data': '',
            },
            follow=True,
        )
        self.assertRedirects(resp, url)
        self.assertEqual(Partida.objects.count(), 1)
        partida = Partida.objects.first()
        self.assertEqual(partida.data, timezone.now().date())

        msgs = ' '.join(m.message for m in resp.context['messages'])
        self.assertIn('Partida registrada:', msgs)
        self.assertIn('CAPOTINHO', msgs)


class RankingViewsTestCase(TestCase):
    """Tests for ranking view parameter handling."""

    def setUp(self):
        self.factory = RequestFactory()

    def test_ranking_individual_invalid_min_partidas(self):
        """Test that invalid min_partidas value defaults to 3."""
        request = self.factory.get('/ranking/individual/?min_partidas=abc')
        response = ranking_individual_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="3"')

    def test_ranking_individual_empty_min_partidas(self):
        """Test that empty min_partidas value defaults to 3."""
        request = self.factory.get('/ranking/individual/?min_partidas=')
        response = ranking_individual_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="3"')

    def test_ranking_duplas_invalid_min_partidas(self):
        """Test that invalid min_partidas value defaults to 2."""
        request = self.factory.get('/ranking/duplas/?min_partidas=abc')
        response = ranking_duplas_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="2"')

    def test_ranking_duplas_empty_min_partidas(self):
        """Test that empty min_partidas value defaults to 2."""
        request = self.factory.get('/ranking/duplas/?min_partidas=')
        response = ranking_duplas_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="2"')


class FiltrarPorPeriodoTestCase(TestCase):
    """Tests for filtrar_por_periodo function."""

    def setUp(self):
        j1 = Jogador.objects.create(nome='A')
        j2 = Jogador.objects.create(nome='B')
        j3 = Jogador.objects.create(nome='C')
        j4 = Jogador.objects.create(nome='D')
        d1 = Dupla.objects.create()
        d1.jogadores.set([j1, j2])
        d2 = Dupla.objects.create()
        d2.jogadores.set([j3, j4])

        self.p_q1 = Partida.objects.create(
            data=date(2024, 2, 15), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=15
        )
        self.p_q3 = Partida.objects.create(
            data=date(2024, 8, 10), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=10
        )
        self.p_other_year = Partida.objects.create(
            data=date(2023, 2, 15), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=12
        )

    def test_filtrar_por_periodo_default_year(self):
        """Default year is current year, not hardcoded."""
        current_year = timezone.now().year
        partidas = filtrar_por_periodo()
        self.assertIn(str(current_year), str(partidas.query))

    def test_filtrar_por_periodo_with_explicit_year_and_quarter(self):
        """Explicit year and valid quarter filter matching matches accurately."""
        self.assertEqual(list(filtrar_por_periodo(ano=2024)), [self.p_q3, self.p_q1])
        self.assertEqual(list(filtrar_por_periodo(ano=2024, trimestre=1)), [self.p_q1])
        self.assertEqual(list(filtrar_por_periodo(ano=2024, trimestre='3')), [self.p_q3])
        self.assertEqual(list(filtrar_por_periodo(ano=2023)), [self.p_other_year])

    def test_filtrar_por_periodo_invalid_and_out_of_range_trimestre(self):
        """Invalid trimestre='abc' or out-of-range '9' does not raise and returns year matches."""
        self.assertEqual(
            list(filtrar_por_periodo(ano=2024, trimestre='abc')),
            [self.p_q3, self.p_q1],
        )
        self.assertEqual(
            list(filtrar_por_periodo(ano=2024, trimestre='9')),
            [self.p_q3, self.p_q1],
        )


class RankingCalculationsAndQueryPerformanceTestCase(TestCase):
    """Tests for ranking accuracy and N+1 query elimination."""

    def test_ranking_individual_and_duplas_exact_calculations(self):
        """Verify points, wins, efficiency, capotinhos_dados, and capotinhos_tomados."""
        j1 = Jogador.objects.create(nome='J1')
        j2 = Jogador.objects.create(nome='J2')
        j3 = Jogador.objects.create(nome='J3')
        j4 = Jogador.objects.create(nome='J4')

        d1 = Dupla.objects.create()
        d1.jogadores.set([j1, j2])
        d2 = Dupla.objects.create()
        d2.jogadores.set([j3, j4])

        # Match 1: d1 wins 20-10 (capotinho!)
        Partida.objects.create(dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=10)
        # Match 2: d2 wins 20-15 (no capotinho)
        Partida.objects.create(dupla1=d1, dupla2=d2, pontos_dupla1=15, pontos_dupla2=20)
        # Match 3: d1 wins 20-18 (no capotinho)
        Partida.objects.create(dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=18)

        ind = {row['jogador'].pk: row for row in ranking_individual()}
        # J1/J2: 3 matches, 2 wins, 55 pts, 66.666...% efficiency, 1 capotinho dado, 0 tomados
        for j in (j1, j2):
            self.assertEqual(ind[j.pk]['partidas'], 3)
            self.assertEqual(ind[j.pk]['pontos'], 55)
            self.assertEqual(ind[j.pk]['vitorias'], 2)
            self.assertAlmostEqual(ind[j.pk]['media_pontos'], 55 / 3)
            self.assertAlmostEqual(ind[j.pk]['eficiencia'], (2 / 3) * 100)
            self.assertEqual(ind[j.pk]['capotinhos_dados'], 1)
            self.assertEqual(ind[j.pk]['capotinhos_tomados'], 0)

        # J3/J4: 3 matches, 1 win, 48 pts, 33.333...% efficiency, 0 dados, 1 tomado
        for j in (j3, j4):
            self.assertEqual(ind[j.pk]['partidas'], 3)
            self.assertEqual(ind[j.pk]['pontos'], 48)
            self.assertEqual(ind[j.pk]['vitorias'], 1)
            self.assertAlmostEqual(ind[j.pk]['media_pontos'], 16.0)
            self.assertAlmostEqual(ind[j.pk]['eficiencia'], (1 / 3) * 100)
            self.assertEqual(ind[j.pk]['capotinhos_dados'], 0)
            self.assertEqual(ind[j.pk]['capotinhos_tomados'], 1)

        duplas_res = ranking_duplas()
        self.assertEqual(duplas_res[0]['dupla'], d1)
        self.assertEqual(duplas_res[0]['vitorias'], 2)
        self.assertEqual(duplas_res[0]['partidas'], 3)
        self.assertAlmostEqual(duplas_res[0]['eficiencia'], (2 / 3) * 100)
        self.assertEqual(duplas_res[0]['capotinhos_dados'], 1)
        self.assertEqual(duplas_res[0]['capotinhos_tomados'], 0)

        self.assertEqual(duplas_res[1]['dupla'], d2)
        self.assertEqual(duplas_res[1]['vitorias'], 1)
        self.assertEqual(duplas_res[1]['partidas'], 3)
        self.assertAlmostEqual(duplas_res[1]['eficiencia'], (1 / 3) * 100)
        self.assertEqual(duplas_res[1]['capotinhos_dados'], 0)
        self.assertEqual(duplas_res[1]['capotinhos_tomados'], 1)

    def test_ranking_queries_constant_without_n_plus_1(self):
        """With 10 players and 20 matches, ranking queries must stay <= 4 (no N+1)."""
        jogadores = [Jogador.objects.create(nome=f'Jogador {i}') for i in range(10)]
        duplas = []
        for i in range(0, 10, 2):
            d = Dupla.objects.create()
            d.jogadores.set([jogadores[i], jogadores[i + 1]])
            duplas.append(d)

        for i in range(20):
            d1 = duplas[i % len(duplas)]
            d2 = duplas[(i + 1) % len(duplas)]
            Partida.objects.create(
                dupla1=d1,
                dupla2=d2,
                pontos_dupla1=20,
                pontos_dupla2=10 + (i % 9),
            )

        with self.assertNumQueries(3):
            ind = ranking_individual()
        self.assertEqual(len(ind), 10)

        with self.assertNumQueries(3):
            duplas_res = ranking_duplas()
        self.assertEqual(len(duplas_res), 5)

        # Also verify the views render with constant queries (<= 4)
        with self.assertNumQueries(3):
            resp_ind = self.client.get(reverse('jogos:ranking_individual'))
        self.assertEqual(resp_ind.status_code, 200)

        with self.assertNumQueries(3):
            resp_duplas = self.client.get(reverse('jogos:ranking_duplas'))
        self.assertEqual(resp_duplas.status_code, 200)
