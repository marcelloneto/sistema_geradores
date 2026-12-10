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
- `api/materiais/`: `GET` JSON sob demanda (`?listas=...`) retornando apenas as listas de materiais exigidas pelo escopo da Etapa 4 (`api_materiais_editor`).
- `api/simular/`: `POST` JSON que simula cálculo técnico e custos por setor em memória (`api_simular_orcamento`).
- `api/criar/`: `POST` JSON para criar novo orçamento modular (`api_criar_orcamento`).
- `api/<int:pk>/salvar/`: `POST` JSON para atualizar orçamento existente (`api_salvar_orcamento`).

## Arquivos e responsabilidades

### Django
- **orcamento/__init__.py** e **orcamento/apps.py:** inicialização e configuração do app.
- **orcamento/models.py:** modelos `Orcamento` (dados gerais, `tipo_bobina`, `tipo_bobinado`, `status`, `escopo_setores`, `escopo_itens`), `DadosGeometricosRoebel` (cotas Roebel fundo/topo, cotas Multiespira `croqui_j/k/l/ponta`, ranhura, folga/espessura de isolação e seção manual do feixe) e `MateriaisOrcamentoRoebel` (FKs de materiais elétricos/consumíveis, parâmetros de sobreposição, sobressalente, coeficiente de segurança e `itens_manuais` extensível para acessórios).
- **orcamento/escopo.py:** catálogo declarativo (fonte única da verdade) dos 6 setores, itens selecionáveis com `lista_materiais` específicas por finalidade tanto para `Isolacao` (`mat_isolacao_principal`, `mat_isolacao_panqueca`, `mat_isolacao_condutores`, `mat_iso_antiaderente`) quanto para `Fita` (`mat_fita_condutiva`, `mat_fita_semicondutiva`, `mat_fita_sacrificio`, `mat_fita_acabamento`, `mat_cadarco`), delegando regras de finalidades para `materiais.services.finalidades_service`, além de requisitos geométricos, presets (`PRESETS_ESCOPO`) e fallback retrocompatível para orçamentos legados (`inferir_escopo_legado`, `resolver_escopo_orcamento`).
- **orcamento/custos.py:** memória financeira (`calcular_valores_orcamento`) que converte quantitativos do compilador e `itens_manuais` em linhas precificadas (incluindo explosão de sistemas químicos bicomponentes, conversão de rolos/embalagens e agrupamento por setor com subtotais em `setores_resumo`).
- **orcamento/editor_service.py:** serialização de materiais e orçamento para o editor React (`construir_bootstrap_editor`, incluindo metadados mínimos `selecoes_legadas` para `Isolacao` e `Fita` salvas incompatíveis no modo de edição), validação de finalidade de todos os 9 campos técnicos (`Isolacao` e `Fita`) na simulação e no salvamento (`ValidacaoMateriaisError`, `_validar_finalidades_materiais`), persistência transacional (`salvar_orcamento_payload`) e simulação em memória sem tocar o banco (`simular_orcamento_payload`).
- **orcamento/views.py:** listagem (`lista_orcamentos`), abertura de novo orçamento (`novo_orcamento`), drawer de detalhe (`detalhe_orcamento`), agrupamento seletivo de materiais (`get_materiais_agrupados` com consulta base única de `Isolacao` ativa e de `Fita` ativa derivadas exclusivamente por finalidade via `finalidades_service`, sem fallback por categoria/substrato, preservando `mat_isolacao` e `mat_fita` para compatibilidade) e endpoints JSON (`api_calculo_rapido_condutor`, `api_materiais_editor`, `api_simular_orcamento`, `api_criar_orcamento`, `api_salvar_orcamento`).
- **orcamento/views_edicao.py:** view de edição (`editar_orcamento`) que monta o bootstrap do editor React.
- **orcamento/urls.py:** declaração das rotas de páginas e APIs do app.
- **orcamento/admin.py:** registro e administração dos modelos no Django Admin.
- **orcamento/calculos/calculo_rapido_condutor.py:** validação e cálculo puro de área, comprimento total, volume e massa para múltiplas instâncias de condutor (`calcular_condutor_externo`).
- **orcamento/calculos/calculos.py:** vazio no estado atual (mantido apenas por histórico do pacote).
- **orcamento/migrations/:** histórico `0001`–`0011` do esquema, incluindo `0011_orcamento_modular_escopo_e_multiespira.py`. Não reescreva migrações aplicadas.
- **orcamento/tests.py:** testes automatizados cobrindo `CalculoRapidoCondutorTests`, `LinhasSistemaQuimicoTests`, `OrcamentoModularTests` (Roebel só condutor, Multiespira, reisolação sem condutor e acessórios manuais), `FiltroFinalidadeIsolacaoTests` e `FiltroFinalidadeFitaTests`.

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
- **frontend/src/apps/orcamento/OrcamentoEditorApp.tsx:** composição geral das 5 etapas do editor modular (`EtapaCadastro` estática e etapas 2–5 carregadas sob demanda via `React.lazy` + `Suspense`).
- **frontend/src/apps/orcamento/editorTypes.ts:** tipos do bootstrap, estado do formulário, catálogo de escopo e retorno da simulação.
- **frontend/src/apps/orcamento/editor/:**
  - `hooks/useOrcamentoEditor.ts`: estado do formulário, seleções derivadas, navegação entre etapas, simulação e salvamento.
  - `hooks/useMateriaisEditor.ts`: carregamento sob demanda e cache incremental em sessão das listas de materiais na Etapa 4 (com `AbortController` e retry).
  - `services/orcamentoEditorApi.ts`: chamadas HTTP (`buscarMateriaisEditorApi`, `simularOrcamentoApi`, `salvarOrcamentoApi`, CSRF).
  - `components/`: `EditorHeader.tsx`, `StepperEtapas.tsx`, `NavegacaoEtapas.tsx`, `EtapaCadastro.tsx`, `EtapaSetores.tsx`, `EtapaItens.tsx`, `EtapaDados.tsx` e `EtapaResultados.tsx`.
  - `dados/`: `GeometriaFields.tsx` (campos deduplicados Roebel, Multiespira, ranhura e feixe manual) e `MateriaisSetor.tsx` (parâmetros de processo, seletores de material com exibição de seleção legada incompatível e erros por campo retornados pelo backend, e quantidades manuais de acessórios).
- **frontend/vite.config.ts:** registra as entradas `orcamento` e `orcamento_editor` e gera os bundles/chunks em `static/react/`.

## Dependências e integrações importantes
- **App `calculos`:** consome `CompiladorCalculosOrcamento` (`calculos/calculos/compilador.py`), que executa `BarraRoebelOndulada` e `BobinaMultiespira` com suporte a `escopo_itens`. Alterações nas chaves de resultado consolidado afetam `custos.py` e `editor_service.py`.
- **App `materiais`:** consome os modelos tipados (`Condutor`, `Isolacao`, `Fita`, `ResinaVerniz`, `Termorretratil`, `MaterialSolda`, `CordaoPavio`, `Calco`, `Cunha`, `SensorTemperatura`, `MaterialAuxiliar`) e suas cotações (`precos_fornecedores`) e composições (`componentes_mistura`).
- **App `cadastros`:** utiliza `Cliente`, `Usinas`, `TipoPlanta` e `TipoAcionamento`.
- **Autenticação:** todas as rotas e APIs de `/orcamento/` estão sujeitas ao middleware global de login do sistema; testes de endpoint HTTP devem autenticar o cliente (`force_login`).

## Bobinagem de Multiespiras e Barras Roebel
- **frontend/src/apps/orcamento/editor/dados/MateriaisSetor.tsx**: exibe rótulos explícitos para os quatro campos de isolação, evitando depender dos nomes recebidos no bootstrap.

- `orcamento/models.py` e a migração `orcamento/migrations/0012_dadosgeometricosroebel_fundo_comprimento_transposicao_mm_and_more.py` armazenam, por lado, a variante Roebel (`simples`/`dupla`), o comprimento de transposição e sua quantidade, além do material opcional de isolação entre colunas. Os valores iniciais são 40 mm e `2 × número de condutores`; valores editados são preservados.
- A geometria e as regras físicas ficam nos módulos de `calculos/calculos/`, consumidos por `orcamento/editor_service.py` e `orcamento/custos.py`. Em Multiespiras, `isolacao_panqueca` é a aplicação preliminar (uma camada, sobreposição inicial de 50%), `isolacao_condutores` atua nas interfaces entre espiras e `isolacao_principal` forma o envelope externo. `isolacao_antiaderente` permanece independente. A panqueca não substitui a isolação entre espiras nem aparece no desenho final.
- No seletor de materiais, nomear `isolacao_condutores` como “Isolação da transposição” em Roebel e “Isolação entre espiras” em Multiespiras; os rótulos devem preservar caracteres Unicode.
- Em Roebel, `isolacao_condutores` é a fita de transposição. O consumo antes da margem é `comprimento_transposicao_mm × n_transposicao / 1000` por barra, consolidado pelas barras calculadas. `isolacao_entre_colunas` pode compor a geometria quando selecionada, mas não recebe consumo ou custo automático sem regra de quantidade definida.
- Roebel simples mantém a altura reta anterior. Roebel dupla redistribui um par de condutores para as extremidades sem alterar o total e acrescenta à altura reta uma altura isolada do condutor e duas espessuras da isolação de transposição. O backend serializa a distribuição; o React não recalcula dimensões físicas.
- `frontend/src/components/BobinagemSecaoSvg.tsx` é a visualização vetorial compartilhada, com cantos de raio físico 0,25 mm, resumo, abertura ampliada por seção e download DXF. No editor, `EtapaDados.tsx` exibe controles e prévia; `EtapaResultados.tsx` exibe o resultado serializado. Geometria inválida ou informação insuficiente não deve produzir um desenho enganoso.
- `frontend/src/components/bobinagemDxf.ts` gera o DXF R12 da seção usando somente o DTO calculado: contornos LINE/ARC em milímetros, camada 0 e cores distintas. Não exporta textos, cotas, layers adicionais nem legenda; Roebel de topo e fundo diferentes geram downloads individuais.
- `orcamento/tests.py` cobre salvamento/reabertura, defaults, material entre colunas sem custo inventado e rejeição de Cavalete em Roebel. `calculos/tests.py` cobre quantitativos, dimensões e distribuição SVG.

## Atualização destas instruções

Quando uma alteração envolver vários arquivos deste app, atualize esta documentação uma única vez ao concluir o conjunto, reunindo as responsabilidades alteradas. Não gere uma atualização documental para cada arquivo.
