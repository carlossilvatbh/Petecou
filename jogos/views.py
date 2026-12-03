import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import LancarResultadoForm, SolicitarOTTForm, VerificarOTTForm
from .models import Dupla
from .ott import (
    buscar_token_magic_link,
    consumir_magic_link_ott,
    emitir_token_ott,
    normalize_email,
    verificar_codigo_ott,
)
from .utils import filtrar_por_periodo, ranking_duplas, ranking_individual

logger = logging.getLogger(__name__)


def _get_safe_redirect_url(request, candidate):
    """Return candidate URL only if it targets this host safely."""
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return None


def ranking_individual_view(request):
    """View para exibir o ranking individual com filtros."""
    ano = timezone.now().year
    trimestre = request.GET.get('trimestre')
    try:
        partidas_minimas = int(request.GET.get('min_partidas', 3))
    except (ValueError, TypeError):
        partidas_minimas = 3

    partidas = filtrar_por_periodo(ano=ano, trimestre=trimestre)
    ranking = ranking_individual(partidas)
    ranking = [j for j in ranking if j['partidas'] >= partidas_minimas]

    context = {
        'ranking': ranking,
        'ano': ano,
        'trimestre': trimestre,
        'partidas_minimas': partidas_minimas,
        'trimestres': [
            {'valor': '1', 'nome': '1º Trimestre'},
            {'valor': '2', 'nome': '2º Trimestre'},
            {'valor': '3', 'nome': '3º Trimestre'},
            {'valor': '4', 'nome': '4º Trimestre'},
        ],
    }

    return render(request, 'jogos/ranking_individual.html', context)


def ranking_duplas_view(request):
    """View para exibir o ranking de duplas com filtros."""
    ano = timezone.now().year
    trimestre = request.GET.get('trimestre')
    try:
        partidas_minimas = int(request.GET.get('min_partidas', 2))
    except (ValueError, TypeError):
        partidas_minimas = 2

    partidas = filtrar_por_periodo(ano=ano, trimestre=trimestre)
    ranking = ranking_duplas(partidas)
    ranking = [d for d in ranking if d['partidas'] >= partidas_minimas]

    context = {
        'ranking': ranking,
        'ano': ano,
        'trimestre': trimestre,
        'partidas_minimas': partidas_minimas,
        'trimestres': [
            {'valor': '1', 'nome': '1º Trimestre'},
            {'valor': '2', 'nome': '2º Trimestre'},
            {'valor': '3', 'nome': '3º Trimestre'},
            {'valor': '4', 'nome': '4º Trimestre'},
        ],
    }

    return render(request, 'jogos/ranking_duplas.html', context)


def home_view(request):
    """View para a página inicial."""
    return render(request, 'jogos/home.html')


def ott_login_request_view(request):
    """Request a one-time access code/link for a pre-registered email."""
    if request.user.is_authenticated:
        return redirect('jogos:home')

    next_url = _get_safe_redirect_url(
        request,
        request.GET.get('next') or request.POST.get('next'),
    )
    if next_url:
        request.session['ott_next'] = next_url

    if request.method == 'POST':
        form = SolicitarOTTForm(request.POST)
        if form.is_valid():
            email = normalize_email(form.cleaned_data['email'])
            _, _, _, rate_limited = emitir_token_ott(email, request)
            request.session['ott_email'] = email

            if rate_limited:
                messages.warning(
                    request,
                    'Aguarde alguns segundos antes de solicitar um novo código.',
                )
            else:
                exp_minutes = getattr(settings, 'OTT_EXPIRATION_MINUTES', 10)
                messages.info(
                    request,
                    'Se o email estiver previamente cadastrado, enviamos um '
                    f'código de acesso único válido por {exp_minutes} minutos.',
                )
            return redirect('ott_verify')
    else:
        form = SolicitarOTTForm()

    return render(request, 'jogos/login.html', {'form': form})


def ott_login_verify_view(request):
    """Verify a 6-digit OTT code and sign the user in."""
    if request.user.is_authenticated:
        return redirect('jogos:home')

    initial_email = request.session.get('ott_email', '')

    if request.method == 'POST':
        form = VerificarOTTForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            codigo = form.cleaned_data['codigo']
            user, error_msg = verificar_codigo_ott(email, codigo)
            if user:
                login(
                    request,
                    user,
                    backend='django.contrib.auth.backends.ModelBackend',
                )
                request.session.pop('ott_email', None)
                next_url = _get_safe_redirect_url(
                    request,
                    request.session.pop('ott_next', None),
                )
                messages.success(request, 'Login realizado com sucesso!')
                return redirect(next_url or 'jogos:home')
            messages.error(request, error_msg)
    else:
        form = VerificarOTTForm(
            initial={'email': initial_email} if initial_email else None
        )

    return render(request, 'jogos/verificar_ott.html', {'form': form})


def ott_magic_link_view(request, token):
    """Confirm (GET) and consume (POST) a one-time magic login link."""
    if request.method == 'POST':
        user, error_msg = consumir_magic_link_ott(token)
        if user:
            login(
                request,
                user,
                backend='django.contrib.auth.backends.ModelBackend',
            )
            request.session.pop('ott_email', None)
            next_url = _get_safe_redirect_url(
                request,
                request.session.pop('ott_next', None),
            )
            messages.success(request, 'Login realizado com sucesso!')
            return redirect(next_url or 'jogos:home')
        messages.error(request, error_msg)
        return render(
            request,
            'jogos/confirmar_ott.html',
            {'token_obj': None, 'token': token},
        )

    token_obj = buscar_token_magic_link(token)
    return render(
        request,
        'jogos/confirmar_ott.html',
        {'token_obj': token_obj, 'token': token},
    )


def cadastro_view(request):
    """Redirect legacy registration route to OTT login."""
    messages.info(
        request,
        'O acesso é exclusivo para emails previamente cadastrados via código '
        'de acesso único (OTT).',
    )
    return redirect('login')


@login_required
def lancar_resultado_view(request):
    """View para jogadores autenticados lançarem resultados de partidas."""
    duplas = Dupla.objects.prefetch_related('jogadores')

    if request.method == 'POST':
        form = LancarResultadoForm(request.POST)
        if form.is_valid():
            partida = form.save()
            vencedor = partida.vencedor()
            msg = (
                f'Partida registrada: {partida.dupla1} '
                f'{partida.pontos_dupla1} x {partida.pontos_dupla2} '
                f'{partida.dupla2}. Vencedor: {vencedor}'
            )
            if partida.tem_capotinho():
                msg += f' - CAPOTINHO para {partida.dupla_capotinho()}!'

            messages.success(request, msg)
            return redirect('jogos:lancar_resultado')
    else:
        form = LancarResultadoForm(initial={'data': timezone.now().date()})

    context = {
        'duplas': duplas,
        'hoje': timezone.now().date(),
        'form': form,
    }

    return render(request, 'jogos/lancar_resultado.html', context)


def health_check(request):
    """Health check endpoint verifying database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({'status': 'ok', 'database': 'connected'})
    except Exception:
        logger.exception("Database health check failed")
        return JsonResponse(
            {'status': 'error', 'database': 'disconnected'},
            status=503,
        )
