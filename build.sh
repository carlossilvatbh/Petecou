#!/usr/bin/env bash
# exit on error
set -o errexit

echo "🚀 Starting build process..."

echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

echo "🎨 Building Vue 3 frontend..."
npm --prefix frontend ci
npm --prefix frontend run build

echo "🔧 Collecting static files..."
python manage.py collectstatic --noinput

echo "🗄️ Running database migrations..."
python manage.py migrate --noinput

echo "🔍 Debugging database..."
python manage.py debug_db || echo "⚠️ Debug failed, continuing..."

echo "👤 Creating superuser if needed..."
# Criar superuser automaticamente se a senha estiver configurada
python manage.py shell -c "
import os
from django.contrib.auth import get_user_model

password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
if not password:
    print(
        '⚠️ DJANGO_SUPERUSER_PASSWORD não definida; '
        'pulando criação de superuser.'
    )
else:
    username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
    email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@petecou.com')
    User = get_user_model()
    if not User.objects.filter(username=username).exists():
        User.objects.create_superuser(username, email, password)
        print(f'✅ Superuser {username} criado com sucesso!')
    else:
        print(f'ℹ️ Superuser {username} já existe.')
"

echo "🎲 Creating sample data if needed..."
# Criar dados de exemplo se não existirem partidas
python manage.py shell -c "
from django.core.management import call_command
from jogos.models import Partida

if not Partida.objects.exists():
    call_command('criar_dados_exemplo')
    print('✅ Dados de exemplo criados!')
else:
    print('ℹ️ Dados já existem, pulando criação de exemplo.')
"

echo "✅ Build completed successfully!"
