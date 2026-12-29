"""
URL configuration for sistema project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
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

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path("", include("portal.urls")),
    path('operacao/', include("operacao.urls")),
    path('calculos/', include("calculos.urls")),
    path('ensaios/', include("ensaios.urls")),
    path('listagem/', include("listagem.urls")),
    path("materiais/", include("materiais.urls")),
    path("maquinas/", include("maquinas.urls")),
    path('organizador/', include('organizador.urls')),
    path('pcp/', include('pcp.urls')),
    path('orcamento/', include('orcamento.urls')),
    path("usinas/", include("usinas.urls")),
    path("fotos/", include("fotos.urls")),
    path("solidworks/", include("solidworks.urls")),
]
