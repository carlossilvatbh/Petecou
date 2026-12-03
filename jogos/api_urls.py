from django.urls import path

from . import api_views

urlpatterns = [
    path('auth/me/', api_views.api_auth_me, name='api_auth_me'),
    path('auth/ott/request/', api_views.api_auth_ott_request, name='api_auth_ott_request'),
    path('auth/ott/verify/', api_views.api_auth_ott_verify, name='api_auth_ott_verify'),
    path('auth/ott/magic/<str:token>/', api_views.api_auth_ott_magic, name='api_auth_ott_magic'),
    path('auth/logout/', api_views.api_auth_logout, name='api_auth_logout'),
    path('dashboard/', api_views.api_dashboard, name='api_dashboard'),
    path('rankings/individual/', api_views.api_ranking_individual, name='api_ranking_individual'),
    path('rankings/duplas/', api_views.api_ranking_duplas, name='api_ranking_duplas'),
    path('partidas/', api_views.api_partidas, name='api_partidas'),
    path('duplas/', api_views.api_duplas, name='api_duplas'),
    path('duplas/<int:dupla_id>/stats/', api_views.api_dupla_stats, name='api_dupla_stats'),
    path('jogadores/', api_views.api_jogadores, name='api_jogadores'),
    path('jogadores/<int:jogador_id>/stats/', api_views.api_jogador_stats, name='api_jogador_stats'),
    path('premiacoes/', api_views.api_premiacoes, name='api_premiacoes'),
    path('premiacoes/<int:pk>/', api_views.api_premiacao_detail, name='api_premiacao_detail'),
]
