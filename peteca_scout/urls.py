"""
URL configuration for peteca_scout project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from jogos import views as jogos_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', jogos_views.ott_login_request_view, name='login'),
    path('login/verificar/', jogos_views.ott_login_verify_view,
         name='ott_verify'),
    path('login/ott/<str:token>/', jogos_views.ott_magic_link_view,
         name='ott_magic_link'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', include('jogos.urls')),
]
