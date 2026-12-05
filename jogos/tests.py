from datetime import date, timedelta
import json
import re

from django.conf import settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Dupla, Jogador, LoginToken, Partida, Premiacao
from .utils import filtrar_por_periodo, ranking_duplas, ranking_individual


def _extract_code_and_token(email_body):
    """Extract the 6-digit OTT code and magic link token from an email body."""
    code_match = re.search(r'(?m)^(\d{6})$', email_body)
    token_match = re.search(r'/login/ott/([^/\s]+)/', email_body)
    code = code_match.group(1) if code_match else None
    token = token_match.group(1) if token_match else None
    return code, token


def _post_json(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


def _patch_json(client, url, payload):
    return client.patch(url, data=json.dumps(payload), content_type='application/json')


class OTTAuthenticationAPITestCase(TestCase):
    """Tests for One-Time Token (OTT) authentication API for pre-registered emails."""

    def setUp(self):
        self.client = Client()

    def test_jogador_pre_registered_creates_user_with_unusable_password(self):
        """Pre-registered Jogador without User can log in via 6-digit OTT code."""
        jogador = Jogador.objects.create(
            nome='João da Silva',
            email='  JOAO@Example.com ',
        )
        self.assertEqual(jogador.email, 'joao@example.com')

        resp = _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'JOAO@example.com'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['status'], 'sent')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['joao@example.com'])

        code, token = _extract_code_and_token(mail.outbox[0].body)
        self.assertIsNotNone(code)
        self.assertIsNotNone(token)
        self.assertEqual(LoginToken.objects.filter(email='joao@example.com').count(), 1)

        verify_resp = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'joao@example.com', 'codigo': code},
        )
        self.assertEqual(verify_resp.status_code, 200)
        data = verify_resp.json()
        self.assertTrue(data['authenticated'])
        self.assertEqual(data['user']['jogador']['id'], jogador.pk)

        jogador.refresh_from_db()
        self.assertIsNotNone(jogador.user)
        self.assertEqual(jogador.user.email, 'joao@example.com')
        self.assertEqual(jogador.user.first_name, 'João')
        self.assertEqual(jogador.user.last_name, 'da Silva')
        self.assertFalse(jogador.user.has_usable_password())
        self.assertEqual(int(self.client.session['_auth_user_id']), jogador.user.pk)

    def test_active_user_magic_link_get_does_not_consume_post_consumes(self):
        """GET magic link inspects without consuming; POST consumes & logs in."""
        user = User.objects.create_user(
            username='ativo@example.com',
            email='ativo@example.com',
            password='unused-password',
            is_active=True,
        )

        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'ativo@example.com'})
        self.assertEqual(len(mail.outbox), 1)
        _, raw_token = _extract_code_and_token(mail.outbox[0].body)
        self.assertIsNotNone(raw_token)

        magic_api_url = reverse('api_auth_ott_magic', args=[raw_token])
        get_resp = self.client.get(magic_api_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertTrue(get_resp.json()['valid'])
        self.assertEqual(get_resp.json()['email'], 'ativo@example.com')

        token_obj = LoginToken.objects.get(email='ativo@example.com')
        self.assertIsNone(token_obj.used_at)
        self.assertNotIn('_auth_user_id', self.client.session)

        post_resp = self.client.post(magic_api_url)
        self.assertEqual(post_resp.status_code, 200)
        self.assertTrue(post_resp.json()['authenticated'])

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

        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'maria@example.com'})
        _, raw_token = _extract_code_and_token(mail.outbox[0].body)

        post_resp = self.client.post(reverse('api_auth_ott_magic', args=[raw_token]))
        self.assertEqual(post_resp.status_code, 200)
        jogador.refresh_from_db()
        self.assertEqual(jogador.user, user)

    def test_unregistered_email_does_not_create_token_or_send_email_or_leak(self):
        """Unregistered email returns identical response without token/email."""
        Jogador.objects.create(nome='Outro', email='outro@example.com')

        resp_unreg = _post_json(
            self.client,
            reverse('api_auth_ott_request'),
            {'email': 'desconhecido@example.com'},
        )
        self.assertEqual(resp_unreg.status_code, 200)
        self.assertEqual(LoginToken.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

        resp_reg = _post_json(
            self.client,
            reverse('api_auth_ott_request'),
            {'email': 'outro@example.com'},
        )
        self.assertEqual(resp_reg.status_code, 200)
        self.assertEqual(resp_unreg.json()['message'], resp_reg.json()['message'])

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

        resp = _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'inativo@example.com'})
        self.assertEqual(resp.status_code, 200)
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

        resp = _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'inativo2@example.com'})
        self.assertEqual(resp.status_code, 200)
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

        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'vinculado@example.com'})
        code, _ = _extract_code_and_token(mail.outbox[0].body)
        resp = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'vinculado@example.com', 'codigo': code},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.count(), 1)
        jogador.refresh_from_db()
        self.assertEqual(jogador.user, linked_user)
        self.assertEqual(int(self.client.session['_auth_user_id']), linked_user.pk)

    def test_single_use_code_and_magic_link(self):
        """Reusing the same 6-digit code or magic link fails."""
        Jogador.objects.create(nome='Carlos', email='carlos@example.com')
        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'carlos@example.com'})
        code, raw_token = _extract_code_and_token(mail.outbox[0].body)

        resp1 = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'carlos@example.com', 'codigo': code},
        )
        self.assertEqual(resp1.status_code, 200)

        self.client.post(reverse('api_auth_logout'))
        resp2 = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'carlos@example.com', 'codigo': code},
        )
        self.assertEqual(resp2.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

        magic_url = reverse('api_auth_ott_magic', args=[raw_token])
        get_resp = self.client.get(magic_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertFalse(get_resp.json()['valid'])

        post_resp = self.client.post(magic_url)
        self.assertEqual(post_resp.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_expired_token_fails_code_and_magic_link(self):
        """Expired token fails both code verification and magic link."""
        Jogador.objects.create(nome='Ana', email='ana@example.com')
        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'ana@example.com'})
        code, raw_token = _extract_code_and_token(mail.outbox[0].body)

        LoginToken.objects.filter(email='ana@example.com').update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )

        verify_resp = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'ana@example.com', 'codigo': code},
        )
        self.assertEqual(verify_resp.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

        magic_url = reverse('api_auth_ott_magic', args=[raw_token])
        get_resp = self.client.get(magic_url)
        self.assertFalse(get_resp.json()['valid'])

        post_resp = self.client.post(magic_url)
        self.assertEqual(post_resp.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_brute_force_five_wrong_attempts_invalidates_token(self):
        """5 wrong code attempts invalidate token so even real 6th attempt fails."""
        Jogador.objects.create(nome='Bruno', email='bruno@example.com')
        _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'bruno@example.com'})
        real_code, raw_token = _extract_code_and_token(mail.outbox[0].body)
        wrong_code = '000000' if real_code != '000000' else '111111'

        for _ in range(settings.OTT_MAX_ATTEMPTS):
            resp = _post_json(
                self.client,
                reverse('api_auth_ott_verify'),
                {'email': 'bruno@example.com', 'codigo': wrong_code},
            )
            self.assertEqual(resp.status_code, 400)
            self.assertNotIn('_auth_user_id', self.client.session)

        token_obj = LoginToken.objects.get(email='bruno@example.com')
        self.assertEqual(token_obj.attempts, settings.OTT_MAX_ATTEMPTS)
        self.assertIsNotNone(token_obj.used_at)

        resp_real = _post_json(
            self.client,
            reverse('api_auth_ott_verify'),
            {'email': 'bruno@example.com', 'codigo': real_code},
        )
        self.assertEqual(resp_real.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

        post_magic = self.client.post(reverse('api_auth_ott_magic', args=[raw_token]))
        self.assertEqual(post_magic.status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_cooldown_prevents_second_token_and_email(self):
        """Second request within OTT_COOLDOWN_SECONDS returns 429 and does not issue token."""
        Jogador.objects.create(nome='Pedro', email='pedro@example.com')

        resp1 = _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'pedro@example.com'})
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(LoginToken.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

        resp2 = _post_json(self.client, reverse('api_auth_ott_request'), {'email': 'pedro@example.com'})
        self.assertEqual(resp2.status_code, 429)
        self.assertEqual(resp2.json()['status'], 'rate_limited')
        self.assertEqual(LoginToken.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_post_logout_ends_authenticated_session(self):
        """POST /api/auth/logout/ ends the authenticated session."""
        user = User.objects.create_user(
            username='sair@example.com',
            email='sair@example.com',
            is_active=True,
        )
        self.client.force_login(user)
        self.assertIn('_auth_user_id', self.client.session)

        resp = self.client.post(reverse('api_auth_logout'))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.json()['authenticated'])
        self.assertNotIn('_auth_user_id', self.client.session)


class JogadorModelTestCase(TestCase):
    """Tests for Jogador.email normalization and null/empty handling."""

    def test_email_normalization_on_save(self):
        j = Jogador.objects.create(nome='Lucas', email='  LUCAS.Test@Example.COM  ')
        j.refresh_from_db()
        self.assertEqual(j.email, 'lucas.test@example.com')

    def test_multiple_players_without_email_allowed(self):
        j1 = Jogador.objects.create(nome='Sem Email 1', email='')
        j2 = Jogador.objects.create(nome='Sem Email 2', email='   ')
        j3 = Jogador.objects.create(nome='Sem Email 3', email=None)

        self.assertIsNone(j1.email)
        self.assertIsNone(j2.email)
        self.assertIsNone(j3.email)
        self.assertEqual(Jogador.objects.count(), 3)


class HealthCheckAndSPATestCase(TestCase):
    """Tests for health_check security and SPA catch-all routes."""

    def test_health_check_returns_only_status_and_database(self):
        resp = self.client.get(reverse('jogos:health_check'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(set(data.keys()), {'status', 'database'})
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['database'], 'connected')

    def test_spa_routes_return_200_and_set_csrf_cookie(self):
        for path in ('/', '/ranking/individual', '/premiacoes', '/login/ott/some-token/'):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertIn('csrftoken', resp.cookies)


class PartidaAndDuplaAPITestCase(TestCase):
    """Tests for Partida.clean(), POST /api/partidas/, and POST /api/duplas/."""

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
        partida = Partida(
            dupla1=self.d1,
            dupla2=self.d2,
            pontos_dupla1=None,
            pontos_dupla2=None,
        )
        partida.clean()

    def test_partida_clean_validation_rules(self):
        invalid_cases = [
            Partida(dupla1=self.d1, dupla2=self.d1, pontos_dupla1=20, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d_overlap, pontos_dupla1=20, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=18, pontos_dupla2=18),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=21, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=15, pontos_dupla2=22),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=18, pontos_dupla2=15),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=19, pontos_dupla2=17),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=19, pontos_dupla2=18),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=20, pontos_dupla2=18, vai_a_dois=True),
            Partida(dupla1=self.d1, dupla2=self.d2, pontos_dupla1=20, pontos_dupla2=10, vai_a_dois=True),
        ]
        for partida in invalid_cases:
            with self.assertRaises(ValidationError):
                partida.clean()

    def test_create_partida_requires_auth_returns_401(self):
        resp = _post_json(
            self.client,
            reverse('api_partidas'),
            {
                'dupla1': self.d1.pk,
                'dupla2': self.d2.pk,
                'pontos_dupla1': 20,
                'pontos_dupla2': 15,
            },
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()['code'], 'unauthenticated')

    def test_create_partida_rejects_invalid_submissions(self):
        self.client.force_login(self.user)
        url = reverse('api_partidas')
        bad_payloads = [
            {'dupla1': self.d1.pk, 'dupla2': self.d1.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d_overlap.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 18, 'pontos_dupla2': 18},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 21, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 18, 'pontos_dupla2': 15},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 19, 'pontos_dupla2': 17},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 19, 'pontos_dupla2': 18},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 18, 'vai_a_dois': True},
            {'dupla1': self.d1.pk, 'dupla2': self.d2.pk, 'pontos_dupla1': 20, 'pontos_dupla2': 10, 'vai_a_dois': True},
        ]
        for payload in bad_payloads:
            resp = _post_json(self.client, url, payload)
            self.assertEqual(resp.status_code, 400)
            self.assertEqual(Partida.objects.count(), 0)

    def test_create_partida_vai_a_dois_and_filter(self):
        self.client.force_login(self.user)
        url = reverse('api_partidas')

        # 20 x 19 with vai_a_dois=True
        resp1 = _post_json(
            self.client,
            url,
            {
                'dupla1': self.d1.pk,
                'dupla2': self.d2.pk,
                'pontos_dupla1': 20,
                'pontos_dupla2': 19,
                'vai_a_dois': True,
            },
        )
        self.assertEqual(resp1.status_code, 201)
        self.assertTrue(resp1.json()['partida']['vai_a_dois'])
        self.assertIn('Vai a 2', resp1.json()['message'])

        # 20 x 19 with vai_a_dois=False
        resp2 = _post_json(
            self.client,
            url,
            {
                'dupla1': self.d1.pk,
                'dupla2': self.d2.pk,
                'pontos_dupla1': 19,
                'pontos_dupla2': 20,
                'vai_a_dois': False,
            },
        )
        self.assertEqual(resp2.status_code, 201)
        self.assertFalse(resp2.json()['partida']['vai_a_dois'])

        # Filter by vai_a_dois=true returns only the first match
        filtered = self.client.get(url + '?vai_a_dois=true')
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.json()['total'], 1)
        self.assertTrue(filtered.json()['partidas'][0]['vai_a_dois'])
        self.assertEqual(filtered.json()['partidas'][0]['id'], resp1.json()['partida']['id'])

    def test_create_partida_saves_valid_match_and_capotinho(self):
        self.client.force_login(self.user)
        resp = _post_json(
            self.client,
            reverse('api_partidas'),
            {
                'dupla1': self.d1.pk,
                'dupla2': self.d2.pk,
                'pontos_dupla1': 20,
                'pontos_dupla2': 9,
                'data': '',
            },
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data['partida']['tem_capotinho'])
        self.assertEqual(data['partida']['dupla_capotinho_id'], self.d2.pk)
        self.assertIn('CAPOTINHO', data['message'])
        self.assertEqual(Partida.objects.count(), 1)
        self.assertEqual(Partida.objects.first().data, timezone.now().date())

    def test_create_or_deduplicate_dupla_api(self):
        url = reverse('api_duplas')
        # Anonymous rejected
        anon_resp = _post_json(self.client, url, {'jogador1_id': self.j2.pk, 'jogador2_id': self.j3.pk})
        self.assertEqual(anon_resp.status_code, 401)

        self.client.force_login(self.user)
        # Same player rejected
        same_resp = _post_json(self.client, url, {'jogador1_id': self.j1.pk, 'jogador2_id': self.j1.pk})
        self.assertEqual(same_resp.status_code, 400)

        # Existing dupla returned with created=False (order independent)
        dup_resp = _post_json(self.client, url, {'jogador1_id': self.j2.pk, 'jogador2_id': self.j1.pk})
        self.assertEqual(dup_resp.status_code, 200)
        self.assertFalse(dup_resp.json()['created'])
        self.assertEqual(dup_resp.json()['dupla']['id'], self.d1.pk)

        # New dupla created
        new_resp = _post_json(self.client, url, {'jogador1_id': self.j2.pk, 'jogador2_id': self.j4.pk})
        self.assertEqual(new_resp.status_code, 201)
        self.assertTrue(new_resp.json()['created'])
        self.assertEqual(Dupla.objects.count(), 4)


class PremiacoesAPITestCase(TestCase):
    """Tests for Premiacao model and /api/premiacoes/ endpoints."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='amigo@example.com',
            email='amigo@example.com',
            is_active=True,
        )
        self.j1 = Jogador.objects.create(nome='Theo')
        self.j2 = Jogador.objects.create(nome='Lucas')
        self.j3 = Jogador.objects.create(nome='Rodrigo')

    def test_premiacao_unique_constraint_and_validation(self):
        Premiacao.objects.create(
            ano=2025,
            categoria=Premiacao.CATEGORIA_JUNINHO,
            jogador=self.j1,
            descricao='Evolução absurda',
        )
        with self.assertRaises(IntegrityError):
            Premiacao.objects.create(
                ano=2025,
                categoria=Premiacao.CATEGORIA_JUNINHO,
                jogador=self.j1,
            )

        invalid = Premiacao(ano=1800, categoria=Premiacao.CATEGORIA_MANE, jogador=self.j2)
        with self.assertRaises(ValidationError):
            invalid.clean()

    def test_premiacoes_crud_and_aggregations(self):
        url = reverse('api_premiacoes')
        # Anonymous POST rejected
        self.assertEqual(
            _post_json(
                self.client,
                url,
                {'ano': 2025, 'categoria': 'mane', 'jogador_id': self.j2.pk},
            ).status_code,
            401,
        )

        self.client.force_login(self.user)
        r1 = _post_json(
            self.client,
            url,
            {
                'ano': 2025,
                'categoria': 'juninho',
                'jogador_id': self.j1.pk,
                'descricao': 'Estreante do ano',
            },
        )
        self.assertEqual(r1.status_code, 201)
        p1_id = r1.json()['premiacao']['id']

        _post_json(
            self.client,
            url,
            {'ano': 2025, 'categoria': 'mane', 'jogador_id': self.j2.pk, 'descricao': 'Furou saque'},
        )
        _post_json(
            self.client,
            url,
            {'ano': 2024, 'categoria': 'pior_do_ano', 'jogador_id': self.j2.pk, 'descricao': 'Lanterna'},
        )

        # Duplicate returns 400
        dup = _post_json(
            self.client,
            url,
            {'ano': 2025, 'categoria': 'juninho', 'jogador_id': self.j1.pk},
        )
        self.assertEqual(dup.status_code, 400)

        # GET listing & aggregations
        list_resp = self.client.get(url)
        self.assertEqual(list_resp.status_code, 200)
        body = list_resp.json()
        self.assertEqual(body['anos_disponiveis'], [2025, 2024])
        self.assertEqual(body['por_ano'][0]['ano'], 2025)
        self.assertEqual(len(body['por_ano'][0]['categorias']['juninho']), 1)
        self.assertEqual(body['multi_premiados'][0]['jogador']['id'], self.j2.pk)
        self.assertEqual(body['multi_premiados'][0]['total'], 2)
        self.assertEqual(body['multi_premiados'][0]['mane'], 1)
        self.assertEqual(body['multi_premiados'][0]['pior_do_ano'], 1)

        # PATCH & DELETE
        detail_url = reverse('api_premiacao_detail', args=[p1_id])
        patch_resp = _patch_json(self.client, detail_url, {'descricao': 'Atualizado'})
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json()['premiacao']['descricao'], 'Atualizado')

        del_resp = self.client.delete(detail_url)
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(Premiacao.objects.count(), 2)


class RankingAPIsAndQueryPerformanceTestCase(TestCase):
    """Tests for ranking APIs, dashboard, stats endpoints, and query count."""

    def test_ranking_api_defaults_and_dashboard(self):
        resp_ind = self.client.get(reverse('api_ranking_individual') + '?min_partidas=abc')
        self.assertEqual(resp_ind.status_code, 200)
        self.assertEqual(resp_ind.json()['partidas_minimas'], 3)

        resp_duplas = self.client.get(reverse('api_ranking_duplas') + '?min_partidas=')
        self.assertEqual(resp_duplas.status_code, 200)
        self.assertEqual(resp_duplas.json()['partidas_minimas'], 2)

        dash = self.client.get(reverse('api_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertIn('kpis', dash.json())

    def test_filtrar_por_periodo_with_explicit_year_and_quarter(self):
        j1 = Jogador.objects.create(nome='A')
        j2 = Jogador.objects.create(nome='B')
        j3 = Jogador.objects.create(nome='C')
        j4 = Jogador.objects.create(nome='D')
        d1 = Dupla.objects.create()
        d1.jogadores.set([j1, j2])
        d2 = Dupla.objects.create()
        d2.jogadores.set([j3, j4])

        p_q1 = Partida.objects.create(
            data=date(2024, 2, 15), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=15
        )
        p_q3 = Partida.objects.create(
            data=date(2024, 8, 10), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=10
        )
        p_other = Partida.objects.create(
            data=date(2023, 2, 15), dupla1=d1, dupla2=d2, pontos_dupla1=20, pontos_dupla2=12
        )

        self.assertEqual(list(filtrar_por_periodo(ano=2024)), [p_q3, p_q1])
        self.assertEqual(list(filtrar_por_periodo(ano=2024, trimestre=1)), [p_q1])
        self.assertEqual(list(filtrar_por_periodo(ano=2024, trimestre='3')), [p_q3])
        self.assertEqual(list(filtrar_por_periodo(ano=2023)), [p_other])
        self.assertEqual(list(filtrar_por_periodo(ano=2024, trimestre='abc')), [p_q3, p_q1])

    def test_ranking_calculations_stats_and_no_n_plus_1(self):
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

        with self.assertNumQueries(4):
            resp_ind = self.client.get(reverse('api_ranking_individual'))
        self.assertEqual(resp_ind.status_code, 200)

        with self.assertNumQueries(4):
            resp_duplas = self.client.get(reverse('api_ranking_duplas'))
        self.assertEqual(resp_duplas.status_code, 200)

        # Stats endpoints
        j_stats = self.client.get(reverse('api_jogador_stats', args=[jogadores[0].pk]))
        self.assertEqual(j_stats.status_code, 200)
        self.assertGreater(j_stats.json()['stats']['partidas'], 0)

        d_stats = self.client.get(reverse('api_dupla_stats', args=[duplas[0].pk]))
        self.assertEqual(d_stats.status_code, 200)
        self.assertGreater(d_stats.json()['stats']['partidas'], 0)


class SESv2EmailBackendTestCase(TestCase):
    """Tests for custom Amazon SES v2 HTTP API email backend."""

    def test_send_messages_calls_sesv2_send_email(self):
        from unittest.mock import MagicMock, patch
        from django.core.mail import EmailMessage
        from .email_backend import SESv2EmailBackend

        mock_client = MagicMock()
        with self.settings(
            AWS_SES_REGION_NAME='eu-central-2',
            AWS_SES_ACCESS_KEY_ID='AKIATESTKEY',
            AWS_SES_SECRET_ACCESS_KEY='secrettestkey',
            DEFAULT_FROM_EMAIL='Peteca Scout <petecou@oikoswallet.ch>',
        ), patch('jogos.email_backend.boto3.client', return_value=mock_client) as client_factory:
            backend = SESv2EmailBackend()
            msg = EmailMessage(
                subject='Código OTT',
                body='Seu código é 123456.',
                to=['jogador@example.com'],
            )
            sent = backend.send_messages([msg])

        self.assertEqual(sent, 1)
        client_factory.assert_called_once_with(
            'sesv2',
            region_name='eu-central-2',
            aws_access_key_id='AKIATESTKEY',
            aws_secret_access_key='secrettestkey',
        )
        mock_client.send_email.assert_called_once()
        kwargs = mock_client.send_email.call_args.kwargs
        self.assertEqual(kwargs['FromEmailAddress'], 'Peteca Scout <petecou@oikoswallet.ch>')
        self.assertEqual(kwargs['Destination'], {'ToAddresses': ['jogador@example.com']})
        self.assertIsInstance(kwargs['Content']['Raw']['Data'], bytes)
        self.assertIn(b'jogador@example.com', kwargs['Content']['Raw']['Data'])
