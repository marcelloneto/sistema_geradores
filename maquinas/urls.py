from django.urls import path
from . import views

app_name = 'maquinas'

urlpatterns = [
    path('', views.MaquinaListView.as_view(), name='lista'),
    path('nova/', views.NovaMaquinaView.as_view(), name='nova_maquina'), # <- Nova Rota
    path('api/nova/', views.NovaMaquinaApiView.as_view(), name='api_nova_maquina'),
    path('api/clientes/novo/', views.ClienteApiCriarMaquinasView.as_view(), name='api_cliente_criar'),
    path('api/usinas/nova/', views.UsinaApiCriarMaquinasView.as_view(), name='api_usina_criar'),
    
    path('<int:pk>/', views.MaquinaHomeView.as_view(), name='home'),
    path('<int:pk>/os/', views.ListaOSView.as_view(), name='lista_os'),
    path('<int:pk>/estator/', views.EstatorView.as_view(), name='estator'),
    path('<int:pk>/geometricos/', views.GeometricosView.as_view(), name='geometricos'),
    path('<int:pk>/perifericos/', views.PerifericosView.as_view(), name='perifericos'),
    path('<int:pk>/construtivos/', views.ConstrutivosView.as_view(), name='construtivos'),
    path('<int:pk>/ensaios/', views.EnsaiosView.as_view(), name='ensaios'),
    path('<int:pk>/bobinagem-roebel/', views.BobinagemRoebelView.as_view(), name='bobinagem_roebel'),
    path('<int:pk>/bobinagem/', views.BobinagemRoebelView.as_view(), name='bobinagem'),
    path('<int:pk>/fabricacao/', views.FabricacaoView.as_view(), name='fabricacao'),
    path('<int:pk>/ir-calculos/', views.IrParaCalculosView.as_view(), name='ir_calculos'),
    path('<int:pk>/api/listagem-materiais/', views.ListagemMateriaisMaquinaApiView.as_view(), name='api_listagem_materiais'),
    path('<int:pk>/api/prontuario/salvar/', views.ProntuarioSalvarApiView.as_view(), name='api_prontuario_salvar'),
    path('<int:pk>/api/bobinagem/calcular/', views.BobinagemCalcularApiView.as_view(), name='api_bobinagem_calcular'),
    path('<int:pk>/deletar/', views.DeletarMaquinaView.as_view(), name='deletar_maquina'),
    path("usinas/<int:usina_id>/unidades/", views.UnidadesPorUsinaView.as_view(), name="unidades_por_usina"),
]