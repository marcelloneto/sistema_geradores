# App Portal

## Escopo

P�gina inicial autenticada do Sistema de Geradores. Apresenta indicadores resumidos e atalhos aos m�dulos. N�o mant�m dom�nio de dados pr�prio; consulta contagens nos apps integrados.

## Funcionalidades principais

- Exibe totais de máquinas, usinas, materiais ativos, Ordens de Serviço e orçamentos ativos; oferece card para abrir fotos e vídeos de campo/oficina.
- Mostra a data local e fornece URLs dos m�dulos.
- Apresenta cart�es de acesso com busca e filtros por categoria no React.
- Fornece a tela de autentica��o do Django e o template da barra flutuante global.

## Rotas

A rota raiz global (/), declarada em **portal/urls.py**, renderiza a home. Login e outras rotas de autentica��o v�m de **django.contrib.auth.urls**, inclu�das em **sistema/urls.py** sob /accounts/.

## Arquivos e responsabilidades

### Django e templates

- **portal/views.py**: view home; consulta totais em Cadastros, Materiais e Orçamento e monta dados/URLs iniciais, incluindo fotos:lista_os.
- **portal/urls.py**: liga a rota raiz � home.
- **portal/models.py**: scaffold sem modelos pr�prios; dados pertencem aos apps de dom�nio.
- **portal/templates/portal/home.html**: shell da home; injeta JSON e carrega portal.js e styles.css.
- **portal/templates/portal/partials/barra_flutuante.html**: HTML da barra global de usu�rio, navega��o e prefer�ncias visuais.
- **portal/templates/registration/login.html**: tela de autentica��o.
- **portal/apps.py** e **portal/admin.py**: configura��o do app e scaffold administrativo.

### React

- **frontend/src/entries/portal.tsx**: l� os dados iniciais e monta PortalApp.
- **frontend/src/apps/portal/PortalApp.tsx**: contratos dos dados iniciais, cards, busca, categorias e interação da home; inclui o card Registro Fotográfico com ícone Camera e acesso às galerias de fotos e vídeos.
- **frontend/vite.config.ts**: registra/compila a entrada portal para o bundle est�tico.
- frontend/vite.config.ts também registra as entradas fotos_lista e fotos_os para compilar os bundles do app Fotos.

## Integra��es e cuidados

- Indicadores e atalhos dependem de consultas de dom�nio e nomes de rotas revers�veis; alinhe a view e PortalInitialData ao alter�-los.
- A barra � inserida globalmente por **sistema.middleware.BarraFlutuanteGlobalMiddleware**; evite duplic�-la em templates de apps.
- O contexto **react_build_version** do Sistema versiona os assets.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos e responsabilidades afetadas.
