from functools import wraps
import json
import logging

from django.conf import settings
from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import LancarResultadoForm, SolicitarOTTForm, VerificarOTTForm
from .models import Dupla, Jogador, Partida, Premiacao
from .ott import (
    buscar_token_magic_link,
    consumir_magic_link_ott,
    emitir_token_ott,
    normalize_email,
    verificar_codigo_ott,
)
from .utils import filtrar_por_periodo, ranking_duplas, ranking_individual

logger = logging.getLogger(__name__)


def _parse_json_body(request):
    """Parse JSON request body safely, returning (data, error_response)."""
    if not request.body:
        return {}, None
    try:
        data = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, JsonResponse({'error': 'Payload JSON inválido.'}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({'error': 'Objeto JSON esperado.'}, status=400)
    return data, None


def _api_login_required(view_func):
    """Return 401 JSON for unauthenticated API calls instead of 302 redirect."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {'error': 'Autenticação necessária.', 'code': 'unauthenticated'},
                status=401,
            )
        return view_func(request, *args, **kwargs)
    return wrapper


def _serialize_jogador(jogador: Jogador) -> dict:
    return {
        'id': jogador.id,
        'nome': jogador.nome,
    }


def _serialize_dupla(dupla: Dupla) -> dict:
    jogadores = sorted(dupla.jogadores.all(), key=lambda j: (j.nome.lower(), j.id))
    return {
        'id': dupla.id,
        'nome': ' & '.join(j.nome for j in jogadores),
        'jogadores': [_serialize_jogador(j) for j in jogadores],
    }


def _serialize_partida(partida: Partida) -> dict:
    vencedor = partida.vencedor()
    perdedor = partida.perdedor()
    capotinho = partida.tem_capotinho()
    dupla_cap = partida.dupla_capotinho() if capotinho else None
    return {
        'id': partida.id,
        'data': partida.data.isoformat(),
        'dupla1': _serialize_dupla(partida.dupla1),
        'dupla2': _serialize_dupla(partida.dupla2),
        'pontos_dupla1': partida.pontos_dupla1,
        'pontos_dupla2': partida.pontos_dupla2,
        'vai_a_dois': partida.vai_a_dois,
        'vencedor_id': vencedor.id,
        'perdedor_id': perdedor.id,
        'tem_capotinho': capotinho,
        'dupla_capotinho_id': dupla_cap.id if dupla_cap else None,
    }


def _serialize_premiacao(premiacao: Premiacao) -> dict:
    return {
        'id': premiacao.id,
        'ano': premiacao.ano,
        'categoria': premiacao.categoria,
        'categoria_label': premiacao.get_categoria_display(),
        'jogador': _serialize_jogador(premiacao.jogador),
        'descricao': premiacao.descricao,
        'criado_em': premiacao.criado_em.isoformat() if premiacao.criado_em else None,
    }


def _serialize_user(user) -> dict | None:
    if not user or not user.is_authenticated:
        return None
    jogador = getattr(user, 'jogador', None)
    return {
        'id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'is_staff': user.is_staff,
        'jogador': _serialize_jogador(jogador) if jogador else None,
    }


def _get_available_match_years() -> list[int]:
    current_year = timezone.now().year
    years = {d.year for d in Partida.objects.dates('data', 'year', order='DESC')}
    years.add(current_year)
    return sorted(years, reverse=True)


def _parse_int_param(value, default, min_value=None, max_value=None):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    if min_value is not None and parsed < min_value:
        parsed = min_value
    if max_value is not None and parsed > max_value:
        parsed = max_value
    return parsed


def _filter_matches_by_period(ano_param, trimestre_param):
    """Filter Partida queryset supporting ano='todos' or a specific integer year."""
    current_year = timezone.now().year
    trimestre_str = str(trimestre_param or '').strip()
    trimestre_val = None
    if trimestre_str in {'1', '2', '3', '4'}:
        trimestre_val = int(trimestre_str)

    if str(ano_param or '').strip().lower() == 'todos':
        qs = Partida.objects.all()
        if trimestre_val is not None:
            trimestres = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 12)}
            inicio, fim = trimestres[trimestre_val]
            qs = qs.filter(data__month__gte=inicio, data__month__lte=fim)
        return qs, 'todos', str(trimestre_val) if trimestre_val else ''

    ano = _parse_int_param(ano_param, current_year, min_value=1900, max_value=2100)
    qs = filtrar_por_periodo(ano=ano, trimestre=trimestre_val)
    return qs, ano, str(trimestre_val) if trimestre_val else ''


def _flatten_form_errors(form) -> str:
    """Extract a readable primary error message from a Django form."""
    if form.non_field_errors():
        return str(form.non_field_errors()[0])
    for errors in form.errors.values():
        if errors:
            return str(errors[0])
    return 'Dados inválidos.'


@ensure_csrf_cookie
@require_GET
def api_auth_me(request):
    return JsonResponse({
        'authenticated': request.user.is_authenticated,
        'user': _serialize_user(request.user),
    })


@require_POST
def api_auth_ott_request(request):
    if request.user.is_authenticated:
        return JsonResponse({
            'authenticated': True,
            'user': _serialize_user(request.user),
        })

    data, err = _parse_json_body(request)
    if err:
        return err

    form = SolicitarOTTForm(data)
    if not form.is_valid():
        return JsonResponse(
            {
                'error': _flatten_form_errors(form),
                'errors': form.errors.get_json_data(),
            },
            status=400,
        )

    email = normalize_email(form.cleaned_data['email'])
    _, _, _, rate_limited = emitir_token_ott(email, request)
    cooldown = getattr(settings, 'OTT_COOLDOWN_SECONDS', 60)
    exp_minutes = getattr(settings, 'OTT_EXPIRATION_MINUTES', 10)

    if rate_limited:
        return JsonResponse(
            {
                'status': 'rate_limited',
                'message': 'Aguarde alguns segundos antes de solicitar um novo código.',
                'cooldown_seconds': cooldown,
            },
            status=429,
        )

    return JsonResponse({
        'status': 'sent',
        'message': (
            'Se o email estiver previamente cadastrado, enviamos um código de '
            f'acesso único válido por {exp_minutes} minutos.'
        ),
        'email': email,
        'expiration_minutes': exp_minutes,
        'cooldown_seconds': cooldown,
    })


@require_POST
def api_auth_ott_verify(request):
    if request.user.is_authenticated:
        return JsonResponse({
            'authenticated': True,
            'user': _serialize_user(request.user),
        })

    data, err = _parse_json_body(request)
    if err:
        return err

    form = VerificarOTTForm(data)
    if not form.is_valid():
        return JsonResponse(
            {
                'error': _flatten_form_errors(form),
                'errors': form.errors.get_json_data(),
            },
            status=400,
        )

    email = form.cleaned_data['email']
    codigo = form.cleaned_data['codigo']
    user, error_msg = verificar_codigo_ott(email, codigo)
    if user is None:
        return JsonResponse({'error': error_msg}, status=400)

    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    return JsonResponse({
        'authenticated': True,
        'user': _serialize_user(user),
    })


@require_http_methods(['GET', 'POST'])
def api_auth_ott_magic(request, token):
    if request.method == 'GET':
        token_obj = buscar_token_magic_link(token)
        return JsonResponse({
            'valid': token_obj is not None,
            'email': token_obj.email if token_obj else None,
        })

    user, error_msg = consumir_magic_link_ott(token)
    if user is None:
        return JsonResponse({'error': error_msg}, status=400)

    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    return JsonResponse({
        'authenticated': True,
        'user': _serialize_user(user),
    })


@require_POST
def api_auth_logout(request):
    logout(request)
    return JsonResponse({'authenticated': False, 'user': None})


@require_GET
def api_dashboard(request):
    now = timezone.now()
    partidas_qs, ano, _ = _filter_matches_by_period(request.GET.get('ano'), None)
    partidas_list = list(
        partidas_qs.select_related('dupla1', 'dupla2')
        .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        .order_by('-data', '-id')
    )

    ind_all = ranking_individual(partidas_qs)
    duplas_all = ranking_duplas(partidas_qs)

    ind_qual = [item for item in ind_all if item['partidas'] >= 3] or ind_all
    duplas_qual = [item for item in duplas_all if item['partidas'] >= 2] or duplas_all

    lider_ind = None
    if ind_qual:
        top = ind_qual[0]
        lider_ind = {
            'jogador': _serialize_jogador(top['jogador']),
            'partidas': top['partidas'],
            'vitorias': top['vitorias'],
            'pontos': top['pontos'],
            'media_pontos': round(top['media_pontos'], 2),
            'eficiencia': round(top['eficiencia'], 1),
            'capotinhos_dados': top['capotinhos_dados'],
        }

    lider_dupla = None
    if duplas_qual:
        top_d = duplas_qual[0]
        lider_dupla = {
            'dupla': _serialize_dupla(top_d['dupla']),
            'partidas': top_d['partidas'],
            'vitorias': top_d['vitorias'],
            'eficiencia': round(top_d['eficiencia'], 1),
            'capotinhos_dados': top_d['capotinhos_dados'],
        }

    total_capotinhos = sum(1 for p in partidas_list if p.tem_capotinho())

    latest_award_year = (
        Premiacao.objects.order_by('-ano').values_list('ano', flat=True).first()
    )
    ultimas_premiacoes = []
    if latest_award_year is not None:
        ultimas_premiacoes = [
            _serialize_premiacao(pr)
            for pr in Premiacao.objects.filter(ano=latest_award_year).select_related('jogador')
        ]

    trimestre_atual = ((now.month - 1) // 3) + 1

    return JsonResponse({
        'ano': ano,
        'anos_disponiveis': _get_available_match_years(),
        'trimestre_atual': trimestre_atual,
        'kpis': {
            'total_partidas': len(partidas_list),
            'total_jogadores_ativos': len(ind_all),
            'total_duplas_ativas': len(duplas_all),
            'total_capotinhos': total_capotinhos,
        },
        'lider_individual': lider_ind,
        'lider_dupla': lider_dupla,
        'ultimas_partidas': [_serialize_partida(p) for p in partidas_list[:6]],
        'ultimo_ano_premiacoes': latest_award_year,
        'ultimas_premiacoes': ultimas_premiacoes,
    })


@require_GET
def api_ranking_individual(request):
    partidas_qs, ano, trimestre = _filter_matches_by_period(
        request.GET.get('ano'),
        request.GET.get('trimestre'),
    )
    min_partidas = _parse_int_param(request.GET.get('min_partidas'), 3, min_value=1, max_value=200)

    raw_ranking = ranking_individual(partidas_qs)
    filtered = [item for item in raw_ranking if item['partidas'] >= min_partidas]

    ranking_data = [
        {
            'posicao': idx,
            'jogador': _serialize_jogador(item['jogador']),
            'partidas': item['partidas'],
            'pontos': item['pontos'],
            'vitorias': item['vitorias'],
            'derrotas': item['partidas'] - item['vitorias'],
            'media_pontos': round(item['media_pontos'], 2),
            'eficiencia': round(item['eficiencia'], 1),
            'capotinhos_dados': item['capotinhos_dados'],
            'capotinhos_tomados': item['capotinhos_tomados'],
        }
        for idx, item in enumerate(filtered, start=1)
    ]

    return JsonResponse({
        'ano': ano,
        'trimestre': trimestre,
        'partidas_minimas': min_partidas,
        'anos_disponiveis': _get_available_match_years(),
        'total': len(ranking_data),
        'ranking': ranking_data,
    })


@require_GET
def api_ranking_duplas(request):
    partidas_qs, ano, trimestre = _filter_matches_by_period(
        request.GET.get('ano'),
        request.GET.get('trimestre'),
    )
    min_partidas = _parse_int_param(request.GET.get('min_partidas'), 2, min_value=1, max_value=200)

    raw_ranking = ranking_duplas(partidas_qs)
    filtered = [item for item in raw_ranking if item['partidas'] >= min_partidas]

    ranking_data = [
        {
            'posicao': idx,
            'dupla': _serialize_dupla(item['dupla']),
            'partidas': item['partidas'],
            'vitorias': item['vitorias'],
            'derrotas': item['partidas'] - item['vitorias'],
            'eficiencia': round(item['eficiencia'], 1),
            'capotinhos_dados': item['capotinhos_dados'],
            'capotinhos_tomados': item['capotinhos_tomados'],
        }
        for idx, item in enumerate(filtered, start=1)
    ]

    return JsonResponse({
        'ano': ano,
        'trimestre': trimestre,
        'partidas_minimas': min_partidas,
        'anos_disponiveis': _get_available_match_years(),
        'total': len(ranking_data),
        'ranking': ranking_data,
    })


@require_http_methods(['GET', 'POST'])
def api_partidas(request):
    if request.method == 'POST':
        return _create_partida(request)

    partidas_qs, _, _ = _filter_matches_by_period(
        request.GET.get('ano') or 'todos',
        request.GET.get('trimestre'),
    )

    jogador_id = request.GET.get('jogador_id')
    if jogador_id:
        jid = _parse_int_param(jogador_id, 0)
        if jid > 0:
            partidas_qs = partidas_qs.filter(
                Q(dupla1__jogadores__id=jid) | Q(dupla2__jogadores__id=jid)
            ).distinct()

    dupla_id = request.GET.get('dupla_id')
    if dupla_id:
        did = _parse_int_param(dupla_id, 0)
        if did > 0:
            partidas_qs = partidas_qs.filter(Q(dupla1_id=did) | Q(dupla2_id=did))

    only_capotinho = str(request.GET.get('capotinho', '')).lower() in {'1', 'true', 'yes'}
    only_vai_a_dois = str(request.GET.get('vai_a_dois', '')).lower() in {'1', 'true', 'yes'}
    if only_vai_a_dois:
        partidas_qs = partidas_qs.filter(vai_a_dois=True)
    limit = _parse_int_param(request.GET.get('limit'), 40, min_value=1, max_value=200)
    offset = _parse_int_param(request.GET.get('offset'), 0, min_value=0)

    qs = (
        partidas_qs.select_related('dupla1', 'dupla2')
        .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        .order_by('-data', '-id')
    )

    if only_capotinho:
        matched = [p for p in qs if p.tem_capotinho()]
        total = len(matched)
        page = matched[offset:offset + limit]
    else:
        total = qs.count()
        page = list(qs[offset:offset + limit])

    return JsonResponse({
        'total': total,
        'limit': limit,
        'offset': offset,
        'has_more': (offset + len(page)) < total,
        'anos_disponiveis': _get_available_match_years(),
        'partidas': [_serialize_partida(p) for p in page],
    })


@_api_login_required
def _create_partida(request):
    data, err = _parse_json_body(request)
    if err:
        return err

    form = LancarResultadoForm(data)
    if not form.is_valid():
        return JsonResponse(
            {
                'error': _flatten_form_errors(form),
                'errors': form.errors.get_json_data(),
            },
            status=400,
        )

    partida = form.save()
    partida = (
        Partida.objects.select_related('dupla1', 'dupla2')
        .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        .get(pk=partida.pk)
    )
    vencedor = partida.vencedor()
    msg = (
        f'Partida registrada: {partida.dupla1} '
        f'{partida.pontos_dupla1} x {partida.pontos_dupla2} '
        f'{partida.dupla2}. Vencedor: {vencedor}'
    )
    if partida.tem_capotinho():
        msg += f' - CAPOTINHO para {partida.dupla_capotinho()}!'
    elif partida.vai_a_dois:
        msg += ' (Vai a 2!)'

    return JsonResponse(
        {
            'partida': _serialize_partida(partida),
            'message': msg,
        },
        status=201,
    )


@require_http_methods(['GET', 'POST'])
def api_duplas(request):
    if request.method == 'POST':
        return _create_or_get_dupla(request)

    duplas = Dupla.objects.prefetch_related('jogadores').all()
    serialized = [_serialize_dupla(d) for d in duplas]
    serialized.sort(key=lambda d: d['nome'].lower())
    return JsonResponse({'duplas': serialized})


@_api_login_required
def _create_or_get_dupla(request):
    data, err = _parse_json_body(request)
    if err:
        return err

    j1_id = _parse_int_param(data.get('jogador1_id'), 0)
    j2_id = _parse_int_param(data.get('jogador2_id'), 0)

    if j1_id <= 0 or j2_id <= 0:
        return JsonResponse({'error': 'Selecione dois jogadores válidos.'}, status=400)
    if j1_id == j2_id:
        return JsonResponse(
            {'error': 'Uma dupla precisa de dois jogadores diferentes.'},
            status=400,
        )

    jogadores = {j.id: j for j in Jogador.objects.filter(id__in=[j1_id, j2_id])}
    if j1_id not in jogadores or j2_id not in jogadores:
        return JsonResponse({'error': 'Jogador não encontrado.'}, status=404)

    existente = (
        Dupla.objects.annotate(num_jogadores=Count('jogadores'))
        .filter(num_jogadores=2, jogadores=jogadores[j1_id])
        .filter(jogadores=jogadores[j2_id])
        .prefetch_related('jogadores')
        .first()
    )
    if existente is not None:
        return JsonResponse(
            {
                'dupla': _serialize_dupla(existente),
                'created': False,
                'message': 'Dupla já cadastrada e selecionada.',
            },
            status=200,
        )

    with transaction.atomic():
        dupla = Dupla.objects.create()
        dupla.jogadores.set([jogadores[j1_id], jogadores[j2_id]])
    dupla = Dupla.objects.prefetch_related('jogadores').get(pk=dupla.pk)

    return JsonResponse(
        {
            'dupla': _serialize_dupla(dupla),
            'created': True,
            'message': f'Dupla {dupla} criada com sucesso!',
        },
        status=201,
    )


@require_GET
def api_jogadores(request):
    jogadores = Jogador.objects.order_by('nome', 'id')
    return JsonResponse({
        'jogadores': [_serialize_jogador(j) for j in jogadores],
    })


@require_GET
def api_jogador_stats(request, jogador_id):
    jogador = Jogador.objects.filter(pk=jogador_id).first()
    if jogador is None:
        return JsonResponse({'error': 'Jogador não encontrado.'}, status=404)

    partidas_qs, ano, trimestre = _filter_matches_by_period(
        request.GET.get('ano') or 'todos',
        request.GET.get('trimestre'),
    )
    partidas_jogador = list(
        partidas_qs.filter(
            Q(dupla1__jogadores=jogador) | Q(dupla2__jogadores=jogador)
        )
        .distinct()
        .select_related('dupla1', 'dupla2')
        .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        .order_by('-data', '-id')
    )

    stats = {
        'partidas': 0,
        'pontos': 0,
        'vitorias': 0,
        'derrotas': 0,
        'media_pontos': 0.0,
        'eficiencia': 0.0,
        'capotinhos_dados': 0,
        'capotinhos_tomados': 0,
    }
    parceiros_map = {}

    for partida in partidas_jogador:
        d1_jogadores = list(partida.dupla1.jogadores.all())
        d2_jogadores = list(partida.dupla2.jogadores.all())
        in_d1 = any(j.id == jogador.id for j in d1_jogadores)
        dupla_jogadores = d1_jogadores if in_d1 else d2_jogadores
        pontos = partida.pontos_dupla1 if in_d1 else partida.pontos_dupla2
        venceu = (
            (partida.pontos_dupla1 > partida.pontos_dupla2)
            if in_d1
            else (partida.pontos_dupla2 > partida.pontos_dupla1)
        )
        cap = partida.tem_capotinho()

        stats['partidas'] += 1
        stats['pontos'] += pontos
        if venceu:
            stats['vitorias'] += 1
            if cap:
                stats['capotinhos_dados'] += 1
        else:
            stats['derrotas'] += 1
            if cap:
                stats['capotinhos_tomados'] += 1

        for parceiro in dupla_jogadores:
            if parceiro.id == jogador.id:
                continue
            entry = parceiros_map.setdefault(
                parceiro.id,
                {'jogador': _serialize_jogador(parceiro), 'partidas': 0, 'vitorias': 0},
            )
            entry['partidas'] += 1
            if venceu:
                entry['vitorias'] += 1

    if stats['partidas'] > 0:
        stats['media_pontos'] = round(stats['pontos'] / stats['partidas'], 2)
        stats['eficiencia'] = round((stats['vitorias'] / stats['partidas']) * 100, 1)

    parceiros = []
    for entry in parceiros_map.values():
        eff = (entry['vitorias'] / entry['partidas']) * 100 if entry['partidas'] else 0
        parceiros.append({
            **entry,
            'eficiencia': round(eff, 1),
        })
    parceiros.sort(key=lambda p: (p['partidas'], p['eficiencia']), reverse=True)

    premiacoes = [
        _serialize_premiacao(pr)
        for pr in Premiacao.objects.filter(jogador=jogador).select_related('jogador')
    ]

    return JsonResponse({
        'jogador': _serialize_jogador(jogador),
        'ano': ano,
        'trimestre': trimestre,
        'stats': stats,
        'parceiros': parceiros,
        'ultimas_partidas': [_serialize_partida(p) for p in partidas_jogador[:10]],
        'premiacoes': premiacoes,
    })


@require_GET
def api_dupla_stats(request, dupla_id):
    dupla = Dupla.objects.prefetch_related('jogadores').filter(pk=dupla_id).first()
    if dupla is None:
        return JsonResponse({'error': 'Dupla não encontrada.'}, status=404)

    partidas_qs, ano, trimestre = _filter_matches_by_period(
        request.GET.get('ano') or 'todos',
        request.GET.get('trimestre'),
    )
    partidas_dupla = list(
        partidas_qs.filter(Q(dupla1=dupla) | Q(dupla2=dupla))
        .select_related('dupla1', 'dupla2')
        .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        .order_by('-data', '-id')
    )

    stats = {
        'partidas': 0,
        'vitorias': 0,
        'derrotas': 0,
        'eficiencia': 0.0,
        'capotinhos_dados': 0,
        'capotinhos_tomados': 0,
    }

    for partida in partidas_dupla:
        venceu = partida.vencedor().id == dupla.id
        cap = partida.tem_capotinho()
        stats['partidas'] += 1
        if venceu:
            stats['vitorias'] += 1
            if cap:
                stats['capotinhos_dados'] += 1
        else:
            stats['derrotas'] += 1
            if cap:
                stats['capotinhos_tomados'] += 1

    if stats['partidas'] > 0:
        stats['eficiencia'] = round((stats['vitorias'] / stats['partidas']) * 100, 1)

    return JsonResponse({
        'dupla': _serialize_dupla(dupla),
        'ano': ano,
        'trimestre': trimestre,
        'stats': stats,
        'ultimas_partidas': [_serialize_partida(p) for p in partidas_dupla[:10]],
    })


@require_http_methods(['GET', 'POST'])
def api_premiacoes(request):
    if request.method == 'POST':
        return _create_premiacao(request)

    qs = Premiacao.objects.select_related('jogador').all()

    ano_param = request.GET.get('ano')
    if ano_param and str(ano_param).lower() != 'todos':
        ano = _parse_int_param(ano_param, 0)
        if ano > 0:
            qs = qs.filter(ano=ano)

    categoria = request.GET.get('categoria')
    valid_cats = {choice[0] for choice in Premiacao.CATEGORIA_CHOICES}
    if categoria and categoria in valid_cats:
        qs = qs.filter(categoria=categoria)

    jogador_id = request.GET.get('jogador_id')
    if jogador_id:
        jid = _parse_int_param(jogador_id, 0)
        if jid > 0:
            qs = qs.filter(jogador_id=jid)

    premiacoes_list = list(qs)
    serialized = [_serialize_premiacao(pr) for pr in premiacoes_list]

    # Agrupamento por ano (com todas as categorias explicitadas)
    por_ano_map = {}
    for pr in premiacoes_list:
        bucket = por_ano_map.setdefault(
            pr.ano,
            {
                'ano': pr.ano,
                'categorias': {
                    Premiacao.CATEGORIA_JUNINHO: [],
                    Premiacao.CATEGORIA_MANE: [],
                    Premiacao.CATEGORIA_PIOR_DO_ANO: [],
                },
            },
        )
        bucket['categorias'][pr.categoria].append(_serialize_premiacao(pr))

    por_ano = [por_ano_map[ano_key] for ano_key in sorted(por_ano_map.keys(), reverse=True)]

    # Agregado histórico de colecionadores (sobre todas as premiações cadastradas)
    all_awards = list(Premiacao.objects.select_related('jogador').all())
    collectors_map = {}
    anos_set = set()
    for pr in all_awards:
        anos_set.add(pr.ano)
        entry = collectors_map.setdefault(
            pr.jogador_id,
            {
                'jogador': _serialize_jogador(pr.jogador),
                'total': 0,
                'juninho': 0,
                'mane': 0,
                'pior_do_ano': 0,
            },
        )
        entry['total'] += 1
        entry[pr.categoria] += 1

    multi_premiados = sorted(
        collectors_map.values(),
        key=lambda item: (-item['total'], item['jogador']['nome'].lower()),
    )

    return JsonResponse({
        'premiacoes': serialized,
        'por_ano': por_ano,
        'multi_premiados': multi_premiados,
        'anos_disponiveis': sorted(anos_set, reverse=True),
        'categorias': [
            {'value': value, 'label': label}
            for value, label in Premiacao.CATEGORIA_CHOICES
        ],
    })


def _validate_and_save_premiacao(premiacao: Premiacao, data: dict, partial=False):
    valid_cats = {choice[0] for choice in Premiacao.CATEGORIA_CHOICES}

    if not partial or 'ano' in data:
        ano = _parse_int_param(data.get('ano'), 0)
        if ano < 1900 or ano > 2100:
            return None, JsonResponse(
                {'error': 'Informe um ano válido entre 1900 e 2100.'},
                status=400,
            )
        premiacao.ano = ano

    if not partial or 'categoria' in data:
        categoria = (data.get('categoria') or '').strip()
        if categoria not in valid_cats:
            return None, JsonResponse(
                {'error': 'Categoria inválida. Use juninho, mane ou pior_do_ano.'},
                status=400,
            )
        premiacao.categoria = categoria

    if not partial or 'jogador_id' in data:
        jogador_id = _parse_int_param(data.get('jogador_id'), 0)
        jogador = Jogador.objects.filter(pk=jogador_id).first()
        if jogador is None:
            return None, JsonResponse({'error': 'Jogador não encontrado.'}, status=404)
        premiacao.jogador = jogador

    if not partial or 'descricao' in data:
        premiacao.descricao = str(data.get('descricao') or '')

    if (
        premiacao.ano is not None
        and premiacao.categoria
        and premiacao.jogador_id
        and Premiacao.objects.filter(
            ano=premiacao.ano,
            categoria=premiacao.categoria,
            jogador_id=premiacao.jogador_id,
        )
        .exclude(pk=premiacao.pk)
        .exists()
    ):
        return None, JsonResponse(
            {'error': 'Este jogador já recebeu essa mesma categoria neste ano.'},
            status=400,
        )

    try:
        with transaction.atomic():
            premiacao.save()
    except ValidationError as exc:
        msg = exc.messages[0] if getattr(exc, 'messages', None) else 'Dados inválidos.'
        return None, JsonResponse({'error': msg}, status=400)
    except IntegrityError:
        return None, JsonResponse(
            {'error': 'Este jogador já recebeu essa mesma categoria neste ano.'},
            status=400,
        )

    return premiacao, None


@_api_login_required
def _create_premiacao(request):
    data, err = _parse_json_body(request)
    if err:
        return err

    premiacao = Premiacao()
    saved, err_resp = _validate_and_save_premiacao(premiacao, data, partial=False)
    if err_resp:
        return err_resp

    saved = Premiacao.objects.select_related('jogador').get(pk=saved.pk)
    return JsonResponse(
        {
            'premiacao': _serialize_premiacao(saved),
            'message': f'Premiação {saved.get_categoria_display()} ({saved.ano}) registrada!',
        },
        status=201,
    )


@require_http_methods(['PATCH', 'DELETE'])
@_api_login_required
def api_premiacao_detail(request, pk):
    premiacao = Premiacao.objects.select_related('jogador').filter(pk=pk).first()
    if premiacao is None:
        return JsonResponse({'error': 'Premiação não encontrada.'}, status=404)

    if request.method == 'DELETE':
        premiacao.delete()
        return JsonResponse({'deleted': True, 'id': pk})

    data, err = _parse_json_body(request)
    if err:
        return err

    saved, err_resp = _validate_and_save_premiacao(premiacao, data, partial=True)
    if err_resp:
        return err_resp

    saved = Premiacao.objects.select_related('jogador').get(pk=saved.pk)
    return JsonResponse({
        'premiacao': _serialize_premiacao(saved),
        'message': 'Premiação atualizada com sucesso!',
    })
