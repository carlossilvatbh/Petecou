import logging

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie

logger = logging.getLogger(__name__)


@ensure_csrf_cookie
def spa_index_view(request, *args, **kwargs):
    """Serve the compiled Vue 3 SPA entrypoint and ensure CSRF cookie is set."""
    index_path = settings.BASE_DIR / 'frontend' / 'dist' / 'index.html'
    if index_path.exists():
        html = index_path.read_text(encoding='utf-8')
        return HttpResponse(html, content_type='text/html; charset=utf-8')

    fallback_html = (
        '<!DOCTYPE html><html lang="pt-br"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Peteca Scout</title>'
        '<style>body{font-family:-apple-system,BlinkMacSystemFont,sans-serif;'
        'padding:48px 24px;max-width:560px;margin:0 auto;background:#F2F2F7;color:#1C1C1E;}'
        'code{background:#E5E5EA;padding:2px 6px;border-radius:6px;}</style></head>'
        '<body><h1>Peteca Scout</h1>'
        '<p>O bundle do frontend Vue ainda não foi compilado. Execute '
        '<code>npm --prefix frontend run build</code> ou inicie o servidor Vite em '
        '<code>npm --prefix frontend run dev</code>.</p></body></html>'
    )
    return HttpResponse(fallback_html, content_type='text/html; charset=utf-8')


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
