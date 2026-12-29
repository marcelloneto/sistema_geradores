# App Sistema

## Escopo

Pacote de configura��o do projeto Django. Define settings globais, roteamento, pontos de entrada ASGI/WSGI, controle global de autentica��o e suporte de template para versionar bundles React.

## Responsabilidades principais

- Carregar configura��es de ambiente e compor os settings do Django.
- Registrar apps, middleware, templates, autentica��o, banco de dados e arquivos est�ticos.
- Direcionar URLs globais aos apps.
- Exigir autentica��o em p�ginas e APIs, liberando login, est�ticos e rotas p�blicas configuradas.
- Redirecionar HTML an�nimo ao login e responder 401 JSON para chamadas an�nimas de API.
- Inserir a barra flutuante e inicializa��o do tema escuro em respostas HTML eleg�veis.
- Fornecer vers�o de cache dos assets React baseada no timestamp do build.

## Arquivos e responsabilidades

- **sistema/settings.py**: carrega variáveis de ambiente, define apps, middleware, templates/context processors, banco SQLite ou PostgreSQL, idioma/fuso, estáticos, login e segurança. FOTOS_LIMITE_VIDEO_BYTES define o limite do app Fotos (padrão 500 MB) e pode vir do ambiente.
- **sistema/urls.py**: raiz global de rotas; inclui Admin, autenticação e URLs de Portal, Operação, Cálculos, Ensaios, Listagem, Materiais, Máquinas, Organizador, PCP, Orçamento, Usinas e Fotos (/fotos/).
- **sistema/middleware.py**: AutenticacaoObrigatoriaMiddleware, BarraFlutuanteGlobalMiddleware e auxiliares de identifica��o de rotas p�blicas/requisi��es JSON.
- **sistema/context_processors.py**: fornece react_build_version aos templates para cache busting.
- **sistema/asgi.py**: inicializa a aplica��o ASGI.
- **sistema/wsgi.py**: inicializa a aplica��o WSGI.
- **sistema/__init__.py**: marcador do pacote Python.

## Fluxo de requisi��o

1. **settings.py** define as configura��es e a ordem dos middlewares.
2. **urls.py** seleciona o app pela rota.
3. O middleware de autentica��o exige sess�o ou responde com redirect/401 conforme a requisi��o.
4. A view retorna HTML ou JSON. Respostas HTML autenticadas podem receber a barra global. A janela avulsa de Projetos, sinalizada pela view em `request.janela_projeto`, mantém a preferência de tema e omite a barra.
5. Templates usam **react_build_version** para versionar assets.

## Integra��es e cuidados

- Registrar novo app exige revisar **INSTALLED_APPS** e incluir URLs em **sistema/urls.py**.
- Mudan�as de autentica��o, CSRF, middleware, banco ou assets afetam todos os m�dulos; preserve a ordem dos middlewares e valide fluxos HTML/JSON.
- N�o coloque credenciais em c�digo.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos globais e responsabilidades afetadas.


## React asset cache version

- sistema/context_processors.py computes react_build_version from the highest nanosecond modification time across JavaScript and CSS bundles/chunks in static/react, so JavaScript-only rebuilds and builds within the same second invalidate cached entrypoints.
