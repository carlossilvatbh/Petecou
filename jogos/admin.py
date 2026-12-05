from django.contrib import admin
from django.contrib.admin.views.main import ChangeList
from django.db.models import Count, Q
from django.utils.html import format_html
from .models import Dupla, Jogador, LoginToken, Partida, Premiacao
from .utils import ranking_duplas, ranking_individual


def _compute_jogador_stats(partidas, jogador_ids):
    """Calcula total de partidas e vitórias em lote para os jogadores dados."""
    stats = {jid: {'partidas': 0, 'vitorias': 0} for jid in jogador_ids}
    for partida in partidas:
        d1_venceu = partida.pontos_dupla1 > partida.pontos_dupla2
        d2_venceu = partida.pontos_dupla2 > partida.pontos_dupla1
        seen = set()
        for dupla, venceu in (
            (partida.dupla1, d1_venceu),
            (partida.dupla2, d2_venceu),
        ):
            for jogador in dupla.jogadores.all():
                if jogador.pk in jogador_ids and jogador.pk not in seen:
                    seen.add(jogador.pk)
                    stats[jogador.pk]['partidas'] += 1
                    if venceu:
                        stats[jogador.pk]['vitorias'] += 1
    return stats


class JogadorChangeList(ChangeList):
    """ChangeList que pré-computa estatísticas de jogadores em lote."""

    def get_results(self, request):
        super().get_results(request)
        jogadores = list(self.result_list)
        self.result_list = jogadores
        if not jogadores:
            return

        jogador_ids = {j.pk for j in jogadores}
        partidas = (
            Partida.objects.filter(
                Q(dupla1__jogadores__in=jogador_ids)
                | Q(dupla2__jogadores__in=jogador_ids)
            )
            .distinct()
            .select_related('dupla1', 'dupla2')
            .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        )
        stats = _compute_jogador_stats(partidas, jogador_ids)
        for jogador in jogadores:
            jogador._total_partidas = stats[jogador.pk]['partidas']
            jogador._total_vitorias = stats[jogador.pk]['vitorias']


@admin.action(description='Gerar ranking individual no terminal')
def gerar_ranking_individual(modeladmin, request, queryset):
    """Action para gerar ranking individual no terminal."""
    ranking = ranking_individual()
    for pos, item in enumerate(ranking, start=1):
        print(f"{pos}. {item['jogador']} - "
              f"Vitórias: {item['vitorias']}, "
              f"Média: {item['media_pontos']:.2f}, "
              f"Eficiência: {item['eficiencia']:.2f}%")


@admin.action(description='Gerar ranking de duplas no terminal')
def gerar_ranking_duplas(modeladmin, request, queryset):
    """Action para gerar ranking de duplas no terminal."""
    ranking = ranking_duplas()
    for pos, item in enumerate(ranking, start=1):
        print(f"{pos}. {item['dupla']} - "
              f"Vitórias: {item['vitorias']}, "
              f"Partidas: {item['partidas']}")


@admin.register(Jogador)
class JogadorAdmin(admin.ModelAdmin):
    list_display = ('nome', 'email', 'user', 'total_partidas', 'total_vitorias')
    search_fields = ('nome', 'email')

    def get_queryset(self, request):
        """Otimiza queryset com select_related do usuário vinculado."""
        return super().get_queryset(request).select_related('user')

    def get_changelist(self, request, **kwargs):
        """Usa ChangeList otimizado para evitar queries N+1 na listagem."""
        return JogadorChangeList

    def _get_stats_for_obj(self, obj):
        """Fallback em uma única consulta quando chamado fora da ChangeList."""
        partidas = (
            Partida.objects.filter(
                Q(dupla1__jogadores=obj) | Q(dupla2__jogadores=obj)
            )
            .distinct()
            .select_related('dupla1', 'dupla2')
            .prefetch_related('dupla1__jogadores', 'dupla2__jogadores')
        )
        stats = _compute_jogador_stats(partidas, {obj.pk})[obj.pk]
        obj._total_partidas = stats['partidas']
        obj._total_vitorias = stats['vitorias']

    def total_partidas(self, obj):
        """Retorna o total de partidas do jogador."""
        if not hasattr(obj, '_total_partidas'):
            self._get_stats_for_obj(obj)
        return obj._total_partidas
    total_partidas.short_description = 'Total de Partidas'

    def total_vitorias(self, obj):
        """Retorna o total de vitórias do jogador."""
        if not hasattr(obj, '_total_vitorias'):
            self._get_stats_for_obj(obj)
        return obj._total_vitorias
    total_vitorias.short_description = 'Total de Vitórias'


@admin.register(Dupla)
class DuplaAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'jogadores_lista', 'total_partidas_dupla')
    filter_horizontal = ('jogadores',)

    def get_queryset(self, request):
        """Otimiza queries e anota total de partidas por dupla."""
        return (
            super()
            .get_queryset(request)
            .prefetch_related('jogadores')
            .annotate(
                num_partidas_d1=Count('partidas_dupla1', distinct=True),
                num_partidas_d2=Count('partidas_dupla2', distinct=True),
            )
        )

    def jogadores_lista(self, obj):
        """Retorna a lista de jogadores da dupla."""
        return ", ".join([j.nome for j in obj.jogadores.all()])
    jogadores_lista.short_description = 'Jogadores'

    def total_partidas_dupla(self, obj):
        """Retorna o total de partidas da dupla."""
        if hasattr(obj, 'num_partidas_d1') and hasattr(obj, 'num_partidas_d2'):
            return (obj.num_partidas_d1 or 0) + (obj.num_partidas_d2 or 0)
        return Partida.objects.filter(
            Q(dupla1=obj) | Q(dupla2=obj)
        ).count()
    total_partidas_dupla.short_description = 'Total de Partidas'


@admin.register(Partida)
class PartidaAdmin(admin.ModelAdmin):
    list_display = ('data', 'dupla1', 'pontos_dupla1', 'dupla2',
                    'pontos_dupla2', 'vai_a_dois', 'vencedor_display', 'capotinho_display')
    list_filter = ('data', 'vai_a_dois', 'dupla1__jogadores', 'dupla2__jogadores')
    date_hierarchy = 'data'
    actions = [gerar_ranking_individual, gerar_ranking_duplas]
    
    def vencedor_display(self, obj):
        """Exibe o vencedor da partida com destaque."""
        vencedor = obj.vencedor()
        return format_html(
            '<strong style="color: green;">{}</strong>',
            vencedor
        )
    vencedor_display.short_description = 'Vencedor'
    
    def capotinho_display(self, obj):
        """Exibe se houve capotinho."""
        if obj.tem_capotinho():
            dupla_capotinho = obj.dupla_capotinho()
            return format_html(
                '<strong style="color: red;">CAPOTINHO: {}</strong>',
                dupla_capotinho
            )
        return "—"
    capotinho_display.short_description = 'Capotinho'
    
    def get_queryset(self, request):
        """Otimiza queries para o admin."""
        return super().get_queryset(request).select_related(
            'dupla1', 'dupla2'
        ).prefetch_related(
            'dupla1__jogadores', 'dupla2__jogadores'
        )


@admin.register(LoginToken)
class LoginTokenAdmin(admin.ModelAdmin):
    list_display = (
        'email',
        'created_at',
        'expires_at',
        'used_at',
        'attempts',
        'status_display',
    )
    list_filter = ('used_at', 'created_at')
    search_fields = ('email',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def status_display(self, obj):
        """Exibe o status legível do token OTT."""
        if obj.used_at is not None:
            return 'Usado'
        if obj.is_expired():
            return 'Expirado'
        if obj.attempts >= 5:
            return 'Bloqueado'
        return 'Ativo'
    status_display.short_description = 'Status'


@admin.register(Premiacao)
class PremiacaoAdmin(admin.ModelAdmin):
    list_display = ('ano', 'categoria', 'jogador', 'descricao_curta', 'criado_em')
    list_filter = ('ano', 'categoria')
    search_fields = ('jogador__nome', 'descricao')
    ordering = ('-ano', 'categoria')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('jogador')

    def descricao_curta(self, obj):
        if not obj.descricao:
            return '—'
        return obj.descricao[:60] + ('...' if len(obj.descricao) > 60 else '')
    descricao_curta.short_description = 'Descrição'
