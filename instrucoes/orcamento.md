# App Orçamento

## Escopo
App Django com interface React para criação, edição, listagem, visualização detalhada e cálculo financeiro de orçamentos de bobinagem (Barras Roebel e Bobinas Multiespiras), além de uma ferramenta de Cálculos Rápidos preliminares em sessão (Condutor, Fitas e Tintas/Resinas/Vernizes).

O app opera com dois bundles React principais:
- **Listagem e Cálculos Rápidos (`orcamento.js`):** acompanhamento de propostas (ativos, vencidos, todos), filtros, ordenação, drawer de detalhe técnico/financeiro e modal modular de Cálculos Rápidos com carregamento sob demanda por aba.
- **Editor Modular de Orçamentos (`orcamento_editor.js`):** fluxo em 5 etapas (Informações Cadastrais, Seleção de Setores, Seleção de Itens, Entrada de Dados por Setor e Resultados & Valores) com simulação em tempo real antes de salvar.

## Fluxo principal
1. **Listagem (`/orcamento/`):** `lista_orcamentos` serializa os orçamentos e opções de filtro em `initial_data` no template `lista.html`, que monta `OrcamentosApp`.
2. **Detalhe em Drawer (`/<id>/detalhe/`):** `OrcamentosApp` busca o HTML parcial `detalhe_orcamento.html`, calculado via `CompiladorCalculosOrcamento` e `calcular_valores_orcamento`, respeitando o escopo salvo do orçamento.
3. **Cálculos Rápidos (Modal em sessão):** `CalculosRapidosModal` mantém em memória o estado das abas Condutor, Fitas e Químicos (sem gravar no banco) e carrega cada aba sob demanda via `React.lazy`. Apenas a aba Condutor consulta `POST /orcamento/api/calculo-rapido-condutor/`.
4. **Criação e Edição Modular (`/orcamento/novo/` e `/<id>/editar/`):** as views injetam `construir_bootstrap_editor(...)` em `novo.html` / `editar.html`, montando `OrcamentoEditorApp`. O usuário escolhe setores e itens; na etapa final, `POST /orcamento/api/simular/` executa o compilador e os custos em memória; ao salvar, `POST /orcamento/api/criar/` ou `POST /orcamento/api/<id>/salvar/` persiste o orçamento, a geometria e os materiais em transação atômica.

## Rotas
Prefixo global: `/orcamento/`.
- Raiz (`""`): listagem React (`lista_orcamentos`).
- `novo/`: editor modular React em modo criação (`novo_orcamento`).
- `<int:pk>/editar/`: editor modular React em modo edição (`editar_orcamento`).
- `<int:pk>/detalhe/`: HTML parcial do drawer com especificações, cálculos e valores (`detalhe_orcamento`).
- `api/calculo-rapido-condutor/`: `POST` JSON para cálculo rápido de condutor (`api_calculo_rapido_condutor`).
- `api/simular/`: `POST` JSON que simula cálculo técnico e custos por setor em memória (`api_simular_orcamento`).
- `api/criar/`: `POST` JSON para criar novo orçamento modular (`api_criar_orcamento`).
- `api/<int:pk>/salvar/`: `POST` JSON para atualizar orçamento existente (`api_salvar_orcamento`).

## Arquivos e responsabilidades

### Django
- **orcamento/__init__.py** e **orcamento/apps.py:** inicialização e configuração do app.
- **orcamento/models.py:** modelos `Orcamento` (dados gerais, `tipo_bobina`, `tipo_bobinado`, `status`, `escopo_setores`, `escopo_itens`), `DadosGeometricosRoebel` (cotas Roebel fundo/topo, cotas Multiespira `croqui_j/k/l/ponta`, ranhura, folga/espessura de isolação e seção manual do feixe) e `MateriaisOrcamentoRoebel` (FKs de materiais elétricos/consumíveis, parâmetros de sobreposição, sobressalente, coeficiente de segurança e `itens_manuais` extensível para acessórios).
- **orcamento/escopo.py:** catálogo declarativo (fonte única da verdade) dos 6 setores, itens selecionáveis, compatibilidade por tipo de bobina, requisitos geométricos, presets (`PRESETS_ESCOPO`) e fallback retrocompatível para orçamentos legados (`inferir_escopo_legado`, `resolver_escopo_orcamento`).
- **orcamento/custos.py:** memória financeira (`calcular_valores_orcamento`) que converte quantitativos do compilador e `itens_manuais` em linhas precificadas (incluindo explosão de sistemas químicos bicomponentes, conversão de rolos/embalagens e agrupamento por setor com subtotais em `setores_resumo`).
- **orcamento/editor_service.py:** serialização de materiais e orçamento para o editor React (`construir_bootstrap_editor`), persistência transacional (`salvar_orcamento_payload`) e simulação em memória sem tocar o banco (`simular_orcamento_payload`).
- **orcamento/views.py:** listagem (`lista_orcamentos`), abertura de novo orçamento (`novo_orcamento`), drawer de detalhe (`detalhe_orcamento`), agrupamento de materiais (`get_materiais_agrupados`) e endpoints JSON (`api_calculo_rapido_condutor`, `api_simular_orcamento`, `api_criar_orcamento`, `api_salvar_orcamento`).
- **orcamento/views_edicao.py:** view de edição (`editar_orcamento`) que monta o bootstrap do editor React.
- **orcamento/urls.py:** declaração das rotas de páginas e APIs do app.
- **orcamento/admin.py:** registro e administração dos modelos no Django Admin.
- **orcamento/calculos/calculo_rapido_condutor.py:** validação e cálculo puro de área, comprimento total, volume e massa para múltiplas instâncias de condutor (`calcular_condutor_externo`).
- **orcamento/calculos/calculos.py:** vazio no estado atual (mantido apenas por histórico do pacote).
- **orcamento/migrations/:** histórico `0001`–`0011` do esquema, incluindo `0011_orcamento_modular_escopo_e_multiespira.py`. Não reescreva migrações aplicadas.
- **orcamento/tests.py:** testes automatizados cobrindo `CalculoRapidoCondutorTests`, `LinhasSistemaQuimicoTests` e `OrcamentoModularTests` (Roebel só condutor, Multiespira, reisolação sem condutor e acessórios manuais).

### Templates e estáticos
- **orcamento/templates/orcamento/lista.html:** shell da listagem; injeta `#orcamento-initial-data` e carrega `static/react/orcamento.js`.
- **orcamento/templates/orcamento/novo.html** e **editar.html:** shells do editor modular; injetam `#orcamento-editor-initial-data` e carregam `static/react/orcamento_editor.js`.
- **orcamento/templates/orcamento/partials/detalhe_orcamento.html** e **aba_valores_orcamento.html:** HTML parcial exibido no drawer de detalhes com resumo técnico e memória financeira.
- **orcamento/static/orcamento/img/:** croquis de referência (`barra_roebel_ondulada.png`, `condutor_medidas.png`, `ranhura_medidas.png`).

### React
- **frontend/src/entries/orcamento.tsx:** monta `OrcamentosApp` em `#react-orcamento-root`.
- **frontend/src/entries/orcamento_editor.tsx:** monta `OrcamentoEditorApp` em `#react-orcamento-editor-root`.
- **frontend/src/apps/orcamento/OrcamentosApp.tsx:** tela principal de listagem, KPIs, filtros, ordenação, drawer de detalhes e acionamento do modal de Cálculos Rápidos.
- **frontend/src/apps/orcamento/types.ts:** tipos da listagem e do contrato JSON do cálculo rápido de condutor.
- **frontend/src/apps/orcamento/calculos-rapidos/:**
  - `CalculosRapidosModal.tsx`: shell do modal com `React.lazy` + `Suspense` por aba e preservação de estado em sessão.
  - `tipos.ts` e `compartilhado/formatacao.ts`: tipos locais e helpers compartilhados (`parseNumero`, `getCsrfToken`).
  - `condutor/`: `useCalculoCondutor.ts` (estado, validação, `AbortController`/sequenciamento e chamada à API), `CondutorForm.tsx`, `CondutorResultado.tsx` e `CondutorModule.tsx`.
  - `fitas/`: `useCalculoFitas.ts` e `FitasModule.tsx` (cálculo helicoidal em sessão com presets Isolante, Condutiva, Semicondutiva e Acabamento).
  - `quimicos/`: `useCalculoQuimicos.ts` e `QuimicosModule.tsx` (cálculo em sessão por `kg/m`, `kg/m²` e `g/peça`).
  - `resumo/`: `ResumoGeralModule.tsx` (consolidação dos dados das demais abas via props).
- **frontend/src/apps/orcamento/OrcamentoEditorApp.tsx:** composição geral das 5 etapas do editor modular.
- **frontend/src/apps/orcamento/editorTypes.ts:** tipos do bootstrap, estado do formulário, catálogo de escopo e retorno da simulação.
- **frontend/src/apps/orcamento/editor/:**
  - `hooks/useOrcamentoEditor.ts`: estado do formulário, seleções derivadas, navegação entre etapas, simulação e salvamento.
  - `services/orcamentoEditorApi.ts`: chamadas HTTP (`simularOrcamentoApi`, `salvarOrcamentoApi`, CSRF).
  - `components/`: `EditorHeader.tsx`, `StepperEtapas.tsx`, `NavegacaoEtapas.tsx`, `EtapaCadastro.tsx`, `EtapaSetores.tsx`, `EtapaItens.tsx`, `EtapaDados.tsx` e `EtapaResultados.tsx`.
  - `dados/`: `GeometriaFields.tsx` (campos deduplicados Roebel, Multiespira, ranhura e feixe manual) e `MateriaisSetor.tsx` (parâmetros de processo, seletores de material e quantidades manuais de acessórios).
- **frontend/vite.config.ts:** registra as entradas `orcamento` e `orcamento_editor` e gera os bundles/chunks em `static/react/`.

## Dependências e integrações importantes
- **App `calculos`:** consome `CompiladorCalculosOrcamento` (`calculos/calculos/compilador.py`), que executa `BarraRoebelOndulada` e `BobinaMultiespira` com suporte a `escopo_itens`. Alterações nas chaves de resultado consolidado afetam `custos.py` e `editor_service.py`.
- **App `materiais`:** consome os modelos tipados (`Condutor`, `Isolacao`, `Fita`, `ResinaVerniz`, `Termorretratil`, `MaterialSolda`, `CordaoPavio`, `Calco`, `Cunha`, `SensorTemperatura`, `MaterialAuxiliar`) e suas cotações (`precos_fornecedores`) e composições (`componentes_mistura`).
- **App `cadastros`:** utiliza `Cliente`, `Usinas`, `TipoPlanta` e `TipoAcionamento`.
- **Autenticação:** todas as rotas e APIs de `/orcamento/` estão sujeitas ao middleware global de login do sistema; testes de endpoint HTTP devem autenticar o cliente (`force_login`).
