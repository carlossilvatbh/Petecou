from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Force reset database in development'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm destructive database reset.',
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                'This command can only be run when DEBUG=True.'
            )

        if not options['confirm']:
            raise CommandError(
                'Destructive operation: pass --confirm to proceed.'
            )

        if connection.vendor != 'postgresql':
            raise CommandError(
                f'Unsupported database backend: {connection.vendor}. '
                'Only PostgreSQL is supported.'
            )

        self.stdout.write('⚠️ RESETTING DATABASE...')

        with connection.cursor() as cursor:
            # Drop all tables in the public schema
            cursor.execute("""
                DO $$ DECLARE
                    r RECORD;
                BEGIN
                    FOR r IN (
                        SELECT tablename FROM pg_tables
                        WHERE schemaname = 'public'
                    ) LOOP
                        EXECUTE 'DROP TABLE IF EXISTS '
                            || quote_ident(r.tablename) || ' CASCADE';
                    END LOOP;
                END $$;
            """)

            self.stdout.write('🗑️ Dropped all existing tables')

            # Clear django_migrations table for our app if it still exists
            if 'django_migrations' in connection.introspection.table_names():
                cursor.execute(
                    "DELETE FROM django_migrations WHERE app = 'jogos';"
                )
                self.stdout.write('🧹 Cleared migration history')

        self.stdout.write('✅ Database reset complete!')
