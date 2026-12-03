from django.core.management.base import BaseCommand
from datetime import date, timedelta
import random
from jogos.models import Jogador, Dupla, Partida, Premiacao


class Command(BaseCommand):
    help = 'Popula o banco de dados com dados de exemplo'

    def handle(self, *args, **options):
        self.stdout.write('Criando dados de exemplo...')

        # Criar jogadores
        jogadores_nomes = [
            'José Pinheiro', 'Rodrigo', 'Lucas', 'André Baeta',
            'Pedro', 'André Lara', 'Theo', 'Marcelinho',
            'Diogo', 'Cássio', 'Fernandão', 'Cajuzinho'
        ]

        jogadores = []
        for nome in jogadores_nomes:
            jogador, created = Jogador.objects.get_or_create(nome=nome)
            if created:
                self.stdout.write(f'  Criado jogador: {nome}')
            jogadores.append(jogador)

        # Criar duplas (diferentes combinações)
        duplas = []
        import itertools
        combinacoes = list(itertools.combinations(jogadores, 2))
        
        # Criar algumas duplas aleatórias
        max_duplas = min(10, len(combinacoes))
        duplas_selecionadas = random.sample(combinacoes, max_duplas)
        
        for jog1, jog2 in duplas_selecionadas:
            dupla = Dupla.objects.create()
            dupla.jogadores.set([jog1, jog2])
            dupla.save()
            self.stdout.write(f'  Criada dupla: {dupla}')
            duplas.append(dupla)

        duplas_validas = [
            (d1, d2)
            for d1, d2 in itertools.combinations(duplas, 2)
            if not set(d1.jogadores.values_list('id', flat=True)).intersection(
                d2.jogadores.values_list('id', flat=True)
            )
        ]

        # Criar partidas dos últimos 6 meses
        self.stdout.write('Criando partidas...')
        inicio = date.today() - timedelta(days=180)
        
        for i in range(50):  # Criar 50 partidas
            if not duplas_validas:
                break
            data_partida = inicio + timedelta(days=random.randint(0, 180))
            dupla1, dupla2 = random.choice(duplas_validas)
            
            # Gerar pontuações seguindo as novas regras (máximo 20)
            # 70% das partidas terminam em 20 pontos
            if random.random() < 0.7:
                # Uma dupla chega a 20
                pontos_vencedor = 20
                # Perdedor pode fazer entre 8 e 19 pontos
                pontos_perdedor = random.randint(8, 19)
                # 20% chance de capotinho (perdedor ≤ 10)
                if random.random() < 0.2:
                    pontos_perdedor = random.randint(5, 10)
            else:
                # Jogo termina antes dos 20 com diferença mínima de 2
                pontos_base = random.randint(15, 19)
                diferenca = random.randint(2, 5)
                pontos_vencedor = pontos_base
                pontos_perdedor = pontos_base - diferenca
                # Garantir que não seja negativo
                if pontos_perdedor < 0:
                    pontos_perdedor = 0
            
            # Decidir qual dupla vence aleatoriamente
            if random.random() < 0.5:
                pontos_dupla1 = pontos_vencedor
                pontos_dupla2 = pontos_perdedor
            else:
                pontos_dupla1 = pontos_perdedor
                pontos_dupla2 = pontos_vencedor

            partida, created = Partida.objects.get_or_create(
                data=data_partida,
                dupla1=dupla1,
                dupla2=dupla2,
                defaults={
                    'pontos_dupla1': pontos_dupla1,
                    'pontos_dupla2': pontos_dupla2,
                }
            )
            
            if created:
                capotinho_info = ""
                if partida.tem_capotinho():
                    capotinho_info = " (CAPOTINHO!)"
                
                self.stdout.write(
                    f'  Partida: {dupla1} {pontos_dupla1} x '
                    f'{pontos_dupla2} {dupla2}{capotinho_info}'
                )

        if not Premiacao.objects.exists() and len(jogadores) >= 6:
            ano_atual = date.today().year
            resenhas = {
                Premiacao.CATEGORIA_JUNINHO: [
                    'Chegou tímido na quadra, mas terminou o ano jogando fino e dando trabalho.',
                    'Revelação da temporada, evoluiu mais rápido que todo mundo.',
                    'Primeira temporada completa e já cravou respeito na rede.',
                ],
                Premiacao.CATEGORIA_MANE: [
                    'Cortou na rede com o jogo em 19x19 e ainda pediu revisão no VAR.',
                    'Tomou três capotinhos seguidos na mesma manhã de domingo.',
                    'Esqueceu a peteca, furou o saque decisivo e culpou o vento.',
                ],
                Premiacao.CATEGORIA_PIOR_DO_ANO: [
                    'Liderou a tabela de baixo para cima do primeiro ao último trimestre.',
                    'Eficiência histórica de quem joga pela resenha, não pelo placar.',
                    'Prometeu virar o jogo no último trimestre e só aumentou a dívida de capotinhos.',
                ],
            }
            categorias = [
                Premiacao.CATEGORIA_JUNINHO,
                Premiacao.CATEGORIA_MANE,
                Premiacao.CATEGORIA_PIOR_DO_ANO,
            ]
            for idx, delta in enumerate((1, 2, 3)):
                ano_premio = ano_atual - delta
                escolhidos = random.sample(jogadores, 3)
                for cat, jog in zip(categorias, escolhidos):
                    Premiacao.objects.get_or_create(
                        ano=ano_premio,
                        categoria=cat,
                        jogador=jog,
                        defaults={'descricao': resenhas[cat][idx]},
                    )
            self.stdout.write(
                f'  Premiações de exemplo criadas: {Premiacao.objects.count()}'
            )

        self.stdout.write(
            self.style.SUCCESS('Dados de exemplo criados com sucesso!')
        )
        self.stdout.write(
            f'Total: {Jogador.objects.count()} jogadores, '
            f'{Dupla.objects.count()} duplas, '
            f'{Partida.objects.count()} partidas, '
            f'{Premiacao.objects.count()} premiações'
        )
