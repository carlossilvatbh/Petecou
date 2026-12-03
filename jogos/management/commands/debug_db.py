from django.core.management.base import BaseCommand
from django.db import connection

from jogos.models import Jogador


class Command(BaseCommand):
    help = 'Debug database tables and migrations'

    def handle(self, *args, **options):
        self.stdout.write('🔍 Debugging database...')

        try:
            tables = connection.introspection.table_names()
            jogador_exists = 'jogos_jogador' in tables

            self.stdout.write(
                f'🎯 jogos_jogador table exists: {jogador_exists}'
            )

            if jogador_exists:
                count = Jogador.objects.count()
                self.stdout.write(f'👥 Jogadores count: {count}')

        except Exception as e:
            self.stdout.write(f'❌ Debug error: {e}')
