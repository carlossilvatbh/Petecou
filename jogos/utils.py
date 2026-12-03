from django.utils import timezone
from .models import Partida


def _fetch_partidas_com_duplas(partidas_queryset=None):
    """Retorna queryset de partidas com duplas e jogadores pré-carregados."""
    if partidas_queryset is None:
        partidas_queryset = Partida.objects.all()
    return partidas_queryset.select_related(
        'dupla1', 'dupla2'
    ).prefetch_related(
        'dupla1__jogadores', 'dupla2__jogadores'
    )


def ranking_individual(partidas_queryset=None):
    """
    Calcula o ranking individual dos jogadores.

    Args:
        partidas_queryset: QuerySet de partidas para filtrar (opcional)

    Returns:
        Lista de dicionários com estatísticas dos jogadores
    """
    partidas = _fetch_partidas_com_duplas(partidas_queryset)
    stats = {}

    for partida in partidas:
        dupla1_jogadores = list(partida.dupla1.jogadores.all())
        dupla2_jogadores = list(partida.dupla2.jogadores.all())
        d1_venceu = partida.pontos_dupla1 > partida.pontos_dupla2
        d2_venceu = partida.pontos_dupla2 > partida.pontos_dupla1
        houve_capotinho = partida.tem_capotinho()
        dupla_cap = partida.dupla_capotinho() if houve_capotinho else None

        seen_in_match = set()
        for dupla, jogadores, pontos, venceu in (
            (partida.dupla1, dupla1_jogadores, partida.pontos_dupla1, d1_venceu),
            (partida.dupla2, dupla2_jogadores, partida.pontos_dupla2, d2_venceu),
        ):
            deu_capotinho = venceu and houve_capotinho
            tomou_capotinho = (
                not venceu and houve_capotinho and dupla_cap == dupla
            )
            for jogador in jogadores:
                if jogador.id in seen_in_match:
                    continue
                seen_in_match.add(jogador.id)

                entry = stats.setdefault(
                    jogador.id,
                    {
                        'jogador': jogador,
                        'partidas': 0,
                        'pontos': 0,
                        'vitorias': 0,
                        'capotinhos_dados': 0,
                        'capotinhos_tomados': 0,
                    },
                )
                entry['partidas'] += 1
                entry['pontos'] += pontos
                if venceu:
                    entry['vitorias'] += 1
                    if deu_capotinho:
                        entry['capotinhos_dados'] += 1
                elif tomou_capotinho:
                    entry['capotinhos_tomados'] += 1

    ranking = []
    for entry in stats.values():
        total_partidas = entry['partidas']
        media_pontos = (
            entry['pontos'] / total_partidas if total_partidas > 0 else 0
        )
        eficiencia = (
            (entry['vitorias'] / total_partidas) * 100
            if total_partidas > 0 else 0
        )
        ranking.append({
            'jogador': entry['jogador'],
            'partidas': total_partidas,
            'pontos': entry['pontos'],
            'vitorias': entry['vitorias'],
            'media_pontos': media_pontos,
            'eficiencia': eficiencia,
            'capotinhos_dados': entry['capotinhos_dados'],
            'capotinhos_tomados': entry['capotinhos_tomados'],
        })

    # Ordena por eficiência e depois por média de pontos
    ranking.sort(
        key=lambda x: (x['eficiencia'], x['media_pontos']),
        reverse=True,
    )
    return ranking


def ranking_duplas(partidas_queryset=None):
    """
    Calcula o ranking das duplas.

    Args:
        partidas_queryset: QuerySet de partidas para filtrar (opcional)

    Returns:
        Lista de dicionários com estatísticas das duplas
    """
    partidas = _fetch_partidas_com_duplas(partidas_queryset)
    stats = {}

    for partida in partidas:
        vencedor = partida.vencedor()
        houve_capotinho = partida.tem_capotinho()
        dupla_cap = partida.dupla_capotinho() if houve_capotinho else None

        seen_duplas = set()
        for dupla in (partida.dupla1, partida.dupla2):
            if dupla is None or dupla.id in seen_duplas:
                continue
            seen_duplas.add(dupla.id)

            entry = stats.setdefault(
                dupla.id,
                {
                    'dupla': dupla,
                    'partidas': 0,
                    'vitorias': 0,
                    'capotinhos_dados': 0,
                    'capotinhos_tomados': 0,
                },
            )
            entry['partidas'] += 1
            if vencedor == dupla:
                entry['vitorias'] += 1
                if houve_capotinho:
                    entry['capotinhos_dados'] += 1
            elif dupla_cap == dupla:
                entry['capotinhos_tomados'] += 1

    ranking = []
    for entry in stats.values():
        total_partidas = entry['partidas']
        eficiencia = (
            (entry['vitorias'] / total_partidas) * 100
            if total_partidas > 0 else 0
        )
        ranking.append({
            'dupla': entry['dupla'],
            'partidas': total_partidas,
            'vitorias': entry['vitorias'],
            'eficiencia': eficiencia,
            'capotinhos_dados': entry['capotinhos_dados'],
            'capotinhos_tomados': entry['capotinhos_tomados'],
        })

    # Ordena por número de vitórias e depois por eficiência
    ranking.sort(key=lambda x: (x['vitorias'], x['eficiencia']), reverse=True)
    return ranking


def filtrar_por_periodo(ano=None, trimestre=None):
    """
    Filtra partidas por período (ano e trimestre opcional).

    Args:
        ano: Ano para filtrar (default: ano atual)
        trimestre: Trimestre (1, 2, 3, 4) - opcional

    Returns:
        QuerySet de partidas filtradas
    """
    if ano is None:
        ano = timezone.now().year
    partidas = Partida.objects.filter(data__year=ano)

    if trimestre:
        trimestres = {
            1: (1, 3),
            2: (4, 6),
            3: (7, 9),
            4: (10, 12),
        }
        try:
            trimestre_int = int(trimestre)
        except (ValueError, TypeError):
            trimestre_int = None

        if trimestre_int in trimestres:
            inicio, fim = trimestres[trimestre_int]
            partidas = partidas.filter(
                data__month__gte=inicio,
                data__month__lte=fim,
            )

    return partidas
