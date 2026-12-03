from django.urls import path

from . import views

app_name = 'jogos'

urlpatterns = [
    path('', views.spa_index_view, name='home'),
    path('health/', views.health_check, name='health_check'),
]
