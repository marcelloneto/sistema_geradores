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

- **sistema/settings.py**: carrega vari�veis de ambiente, define apps, middleware, templates/context processors, banco SQLite ou PostgreSQL, idioma/fuso, est�ticos, login e par�metros de seguran�a. Credenciais devem vir do ambiente.
- **sistema/urls.py**: raiz global de rotas; inclui Admin, autentica��o e URLs de Portal, Opera��o, C�lculos, Ensaios, Listagem, Materiais, M�quinas, Organizador, PCP, Or�amento e Usinas.
- **sistema/middleware.py**: AutenticacaoObrigatoriaMiddleware, BarraFlutuanteGlobalMiddleware e auxiliares de identifica��o de rotas p�blicas/requisi��es JSON.
- **sistema/context_processors.py**: fornece react_build_version aos templates para cache busting.
- **sistema/asgi.py**: inicializa a aplica��o ASGI.
- **sistema/wsgi.py**: inicializa a aplica��o WSGI.
- **sistema/__init__.py**: marcador do pacote Python.

## Fluxo de requisi��o

1. **settings.py** define as configura��es e a ordem dos middlewares.
2. **urls.py** seleciona o app pela rota.
3. O middleware de autentica��o exige sess�o ou responde com redirect/401 conforme a requisi��o.
4. A view retorna HTML ou JSON; respostas HTML autenticadas podem receber a barra global.
5. Templates usam **react_build_version** para versionar assets.

## Integra��es e cuidados

- Registrar novo app exige revisar **INSTALLED_APPS** e incluir URLs em **sistema/urls.py**.
- Mudan�as de autentica��o, CSRF, middleware, banco ou assets afetam todos os m�dulos; preserve a ordem dos middlewares e valide fluxos HTML/JSON.
- N�o coloque credenciais em c�digo.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos globais e responsabilidades afetadas.
