"""URL configuration for peteca_scout project."""
from django.contrib import admin
from django.urls import include, path, re_path

from jogos import views as jogos_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('jogos.api_urls')),
    path('health/', jogos_views.health_check, name='health_check'),
    path(
        'login/ott/<str:token>/',
        jogos_views.spa_index_view,
        name='ott_magic_link',
    ),
    path('', include('jogos.urls')),
    re_path(
        r'^(?!api/|admin/|static/|health/).*$',
        jogos_views.spa_index_view,
        name='spa_catchall',
    ),
]
