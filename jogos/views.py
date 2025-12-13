from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.conf import settings
from .utils import ranking_individual, ranking_duplas, filtrar_por_periodo
from .models import Dupla, Partida, Jogador
from .forms import CadastroUsuarioForm


def ranking_individual_view(request):
    """View para exibir o ranking individual com filtros."""
    ano = timezone.now().year
    trimestre = request.GET.get('trimestre')
    try:
        partidas_minimas = int(request.GET.get('min_partidas', 3))
    except (ValueError, TypeError):
        partidas_minimas = 3

    # Filtra partidas por período
    partidas = filtrar_por_periodo(ano=ano, trimestre=trimestre)

    # Calcula ranking
    ranking = ranking_individual(partidas)

    # Filtra por número mínimo de partidas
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
        ]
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

    # Filtra partidas por período
    partidas = filtrar_por_periodo(ano=ano, trimestre=trimestre)

    # Calcula ranking
    ranking = ranking_duplas(partidas)

    # Filtra por número mínimo de partidas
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
        ]
    }

    return render(request, 'jogos/ranking_duplas.html', context)


def home_view(request):
    """View para a página inicial."""
    return render(request, 'jogos/home.html')


def lancar_resultado_view(request):
    """View para jogadores lançarem resultados de partidas."""
    duplas = Dupla.objects.all()

    if request.method == 'POST':
        try:
            dupla1_id = request.POST.get('dupla1')
            dupla2_id = request.POST.get('dupla2')
            pontos_dupla1 = int(request.POST.get('pontos_dupla1'))
            pontos_dupla2 = int(request.POST.get('pontos_dupla2'))
            data = request.POST.get('data')

            if dupla1_id == dupla2_id:
                messages.error(request,
                               'Uma dupla não pode jogar contra si mesma!')
                return render(request, 'jogos/lancar_resultado.html',
                              {'duplas': duplas})

            dupla1 = Dupla.objects.get(id=dupla1_id)
            dupla2 = Dupla.objects.get(id=dupla2_id)

            partida = Partida(
                dupla1=dupla1,
                dupla2=dupla2,
                pontos_dupla1=pontos_dupla1,
                pontos_dupla2=pontos_dupla2,
                data=data if data else timezone.now().date()
            )

            partida.clean()  # Valida as regras
            partida.save()

            # Mensagem de sucesso com informação sobre capotinho
            vencedor = partida.vencedor()
            msg = (f'Partida registrada: {partida.dupla1} '
                   f'{partida.pontos_dupla1} x {partida.pontos_dupla2} '
                   f'{partida.dupla2}. Vencedor: {vencedor}')

            if partida.tem_capotinho():
                msg += f' - CAPOTINHO para {partida.dupla_capotinho()}!'

            messages.success(request, msg)
            return redirect('jogos:lancar_resultado')

        except ValidationError as e:
            error_msg = e.message if hasattr(e, 'message') else str(e)
            messages.error(request, f'Erro na validação: {error_msg}')
        except Exception as e:
            messages.error(request, f'Erro ao registrar partida: {str(e)}')

    context = {
        'duplas': duplas,
        'hoje': timezone.now().date()
    }

    return render(request, 'jogos/lancar_resultado.html', context)


def health_check(request):
    """View para verificar se o app está funcionando"""
    import os

    try:
        # Test database connection
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'

    return JsonResponse({
        'status': 'ok',
        'debug': settings.DEBUG,
        'database': db_status,
        'database_url_configured': bool(os.environ.get('DATABASE_URL')),
        'secret_key_configured': bool(os.environ.get('SECRET_KEY')),
        'render_hostname': (os.environ.get('RENDER_EXTERNAL_HOSTNAME') or
                            'not set'),
        'allowed_hosts': settings.ALLOWED_HOSTS,
    })


def _test_db_connection():
    """Testa conexão com banco de dados"""
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return True
    except Exception:
        return False


def cadastro_view(request):
    """View para cadastro de novos usuários/jogadores."""
    if request.user.is_authenticated:
        return redirect('jogos:home')

    if request.method == 'POST':
        form = CadastroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create associated Jogador
            nome_completo = form.cleaned_data['nome_completo']
            Jogador.objects.create(nome=nome_completo, user=user)
            messages.success(
                request,
                'Cadastro realizado com sucesso! Faça login para continuar.'
            )
            return redirect('login')
    else:
        form = CadastroUsuarioForm()

    return render(request, 'jogos/cadastro.html', {'form': form})
