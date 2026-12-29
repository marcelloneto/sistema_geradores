# App Portal

## Escopo

P�gina inicial autenticada do Sistema de Geradores. Apresenta indicadores resumidos e atalhos aos m�dulos. N�o mant�m dom�nio de dados pr�prio; consulta contagens nos apps integrados.

## Funcionalidades principais

- Exibe totais de máquinas, usinas, materiais ativos, ordens de serviço e orçamentos ativos. O cartão Projetos reúne os atalhos de trabalho por OS. Máquinas, Usinas, Orçamentos, Materiais e PCP conservam as entradas gerais.
- Mostra a data local e fornece URLs dos m�dulos.
- Apresenta cart�es de acesso com busca e filtros por categoria no React.
- Fornece a tela de autentica��o do Django e o template da barra flutuante global.

## Rotas

A rota raiz global (/), declarada em **portal/urls.py**, renderiza a home. Login e outras rotas de autentica��o v�m de **django.contrib.auth.urls**, inclu�das em **sistema/urls.py** sob /accounts/.

## Arquivos e responsabilidades

### Django e templates

- **portal/views.py**: view home; consulta totais em Cadastros, Materiais e Orçamento e monta os dados e as URLs iniciais, incluindo portal:projetos:entrada.
- **portal/urls.py**: liga a rota raiz � home.
- **portal/models.py**: scaffold sem modelos pr�prios; dados pertencem aos apps de dom�nio.
- **portal/templates/portal/home.html**: shell da home; injeta JSON e carrega portal.js e styles.css.
- **portal/templates/portal/partials/barra_flutuante.html**: HTML da barra global de usu�rio, navega��o e prefer�ncias visuais.
- **portal/templates/registration/login.html**: tela de autentica��o.
- **portal/apps.py** e **portal/admin.py**: configura��o do app e scaffold administrativo.

### React

- **frontend/src/entries/portal.tsx**: l� os dados iniciais e monta PortalApp.
- **frontend/src/apps/portal/PortalApp.tsx**: contratos dos dados iniciais, cards, busca, categorias e interação da home; inclui o cartão Projetos e as entradas gerais.
- **frontend/vite.config.ts**: registra/compila a entrada portal para o bundle est�tico.
- frontend/vite.config.ts também registra as entradas fotos_lista e fotos_os para compilar os bundles do app Fotos.

## Central de Projetos — Etapas 1 a 4

- `portal/urls.py` inclui `portal/projetos/urls.py`. `/projetos/` abre sempre `/projetos/documentos/` em Todos os projetos. Os destinos com OS usam `/projetos/os/<id>/<seção>/`. A lista de OS fica em `/projetos/os/`.
- `portal/projetos/contexto.py` usa `cadastros.OrdemServico` para resolver seleção e busca paginada. A URL escolhe a OS da aba. A sessão guarda até oito OS recentes e usa uma chave própria, independente da simulação de Cálculos.
- `portal/projetos/documentos.py` lista acervos do Organizador e conta documentos pela hierarquia registrada. A página filtra acervos por OS, nome, cliente ou usina e mantém os acervos sem OS vinculada visíveis no modo global. Com um acervo vinculado, a página da OS abre a árvore existente do Organizador no layout de Projetos. Acervos legados mantêm acesso pelo detalhe original.
- `portal/projetos/views.py` monta Visão geral, Documentos e lista de OS. `integracao.py` encaminha ao Prontuário, à árvore do Organizador, a Fotos, a Ensaios, a Modelos 3D e a Cálculos. Cálculos resolve a máquina e o escopo da simulação no próprio app. `destinos.py` fornece mensagens para telas sem OS ou máquina.
- `layout.py` e os includes `layout_assets.html`, `layout_inicio.html` e `layout_fim.html` montam a trilha e o menu quando a view define `request.navegacao_projeto`. Templates Django e shells React reaproveitam o mesmo layout. Os módulos gerais continuam usando o menu global atual.
- `portal/projetos/consulta_documentos.py` monta a consulta global de Documentos em Hierarquia e Lista. Ambas usam os mesmos filtros de código/título, OS, tipo, disciplina, revisão e situação. Hierarquia pagina OS/projetos e carrega cada ramo pela rota autenticada `/projetos/api/documentos/ramo/<tipo>/<id>/`. Lista pagina documentos individuais no servidor.
- O bundle `projetos_documentos` monta a consulta global em React no conteúdo central do layout de Projetos. Em `frontend/src/apps/projetos/documentos/`, o componente principal organiza cabeçalho e paginação, `FiltrosDocumentos.tsx` apresenta o formulário validado no Django e `ResultadosDocumentos.tsx` apresenta Lista e Hierarquia, incluindo Sem OS vinculada.
- `portal/projetos/serializacao_documentos.py` expõe a página inicial e os níveis dos modelos de codificação para o React. A rota de ramos negocia JSON pelo cabeçalho `Accept` e mantém o fragmento HTML para os consumidores existentes. O retorno do gerenciamento restaura busca, filtros, modo, página e o projeto aberto na Hierarquia.
- A Visão geral da OS apresenta diretamente o resumo cadastral e o escopo do serviço, além da identificação e dos dados nominais de cada máquina vinculada, com a principal primeiro. A Visão geral renderiza o mesmo `operacao/partials/resumo_os.html` da tela de Operação. O cabeçalho apresenta número e nome da OS, cliente e localização. Abaixo do resumo, os dados técnicos de cada máquina seguem o padrão de cards do Prontuário. **Editar Dados e Escopo** abre o formulário de Operação.
- O cabeçalho da Visão geral concentra os botões de Cálculos e Modelos 3D. `views.py` fornece as rotas com `janela=1` conforme as permissões da seção. `layout.py` omite essas ferramentas do menu lateral e `navegacao.js` solicita uma janela separada com fallback para aba. A troca de máquina continua dentro da mesma OS.
- `portal/test_projetos.py` verifica entrada, troca de OS e permissões. `portal/test_documentos_globais.py` cobre a consulta dos dois modelos, filtros, paginação, retorno e leitura de acervos legados.

## Integra��es e cuidados

- Indicadores e atalhos dependem de consultas de dom�nio e nomes de rotas revers�veis; alinhe a view e PortalInitialData ao alter�-los.
- A barra � inserida globalmente por **sistema.middleware.BarraFlutuanteGlobalMiddleware**; evite duplic�-la em templates de apps.
- O contexto **react_build_version** do Sistema versiona os assets.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos e responsabilidades afetadas.
