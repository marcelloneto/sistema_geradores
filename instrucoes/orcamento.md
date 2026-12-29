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
- `isolacao_panqueca` e `isolacao_entre_colunas` usam o mesmo filtro de materiais: finalidade `panqueca` ou `entre_colunas`. A apresentação e a validação de salvamento compartilham esse conjunto.
- No seletor de materiais, nomear `isolacao_condutores` como “Isolação da transposição” em Roebel e “Isolação entre espiras” em Multiespiras; os rótulos devem preservar caracteres Unicode.
- Em Roebel, `isolacao_condutores` é o isolante da transposição, calculado pelo módulo compartilhado `calculos/calculos/isolacao_transposicao.py` (corte transversal em tiras de 16 mm, com consolidação de cortes compatíveis entre fundo e topo antes do teto das tiras e rolos equivalentes fracionários). `isolacao_entre_colunas` recebe quantitativo técnico automático em metros lineares via `calculos/calculos/isolacao_entre_colunas.py` (exibido na etapa de resultados técnicos), enquanto a quantidade comercial para custo permanece manual em `itens_manuais` (`modo_calculo = "manual_extensivel"`).
- Roebel simples mantém a altura reta anterior. Roebel dupla redistribui um par de condutores para as extremidades sem alterar o total e acrescenta à altura reta uma altura isolada do condutor e duas espessuras da isolação de transposição. O backend serializa a distribuição; o React não recalcula dimensões físicas.
- `frontend/src/components/BobinagemSecaoSvg.tsx` é a visualização vetorial compartilhada, com cantos de raio físico 0,25 mm, resumo, abertura ampliada por seção e download DXF. No editor, `EtapaDados.tsx` exibe controles e prévia; `EtapaResultados.tsx` exibe o resultado serializado. Geometria inválida ou informação insuficiente não deve produzir um desenho enganoso.
- `frontend/src/components/bobinagemDxf.ts` gera o DXF R12 da seção usando somente o DTO calculado: contornos LINE/ARC em milímetros, camada 0 e cores distintas. Não exporta textos, cotas, layers adicionais nem legenda; Roebel de topo e fundo diferentes geram downloads individuais.
- `orcamento/tests.py` cobre salvamento/reabertura, defaults, material entre colunas sem custo inventado e rejeição de Cavalete em Roebel. `calculos/tests.py` cobre quantitativos, dimensões e distribuição SVG.

## Atualização destas instruções

Quando uma alteração envolver vários arquivos deste app, atualize esta documentação uma única vez ao concluir o conjunto, reunindo as responsabilidades alteradas. Não gere uma atualização documental para cada arquivo.

## Vínculo de máquina e visualização do enchimento
- `Orcamento.maquina` é uma associação opcional a `cadastros.Maquina`, usada para obter a ranhura, a cunha e os calços do prontuário sem duplicar esses dados.
- A etapa cadastral carrega a lista de máquinas e filtra as opções pelo cliente; a escolha é mantida ao editar o orçamento e validada no salvamento/simulação.
- `simular_orcamento_payload` combina a visualização calculada com a geometria da máquina vinculada. Sem vínculo ou sem dados geométricos suficientes, o cálculo do orçamento continua independente do desenho da ranhura.
- A migração `0013_orcamento_maquina` adiciona o vínculo opcional sem modificar orçamentos existentes. O componente SVG/DXF da ranhura é compartilhado com o prontuário de máquinas.
- Regra para futuras alterações: atualize este documento uma vez ao concluir o conjunto de mudanças deste app; alterar vários arquivos do mesmo app não exige revisões repetidas, uma por arquivo.

## Quantitativo e custo de manta antiaderente / Armalon
- `orcamento/custos.py` aceita substituições opcionais de quantidade de rolos calculadas pelo backend. Para unidade de preço `rl`/`un`, usa as contagens discretas de rolos do Armalon; para unidade `m`, mantém o preço sobre os metros equivalentes calculados e recomendados.
- O card técnico do editor mostra metros líquidos, rolos estimados, rendimento por rolo quando homogêneo e dimensões da tira. Se fundo e topo tiverem dimensões diferentes, identifica a tira de cada lado.
- As fórmulas são compartilhadas com Cálculos e Máquinas por `calculos/calculos/armalon.py`; custos existentes de outros materiais e o FK de antiaderente não são alterados.
- Assim, alterar dez arquivos do mesmo app não gera dez atualizações: gera uma revisão da documentação ao concluir o conjunto.

## Etapas de fabricação e importação do prontuário
- `orcamento/escopo.py` classifica itens em `fabricacao`, `ferramentas` ou `bobinagem`, com etapa produtiva. O ID antigo `fita_acabamento` continua sendo normalizado para `cadarco_fibra_vidro` para orçamentos legados.
- `MateriaisOrcamentoRoebel` inclui `protecao_forma_sem_adesivo`, `tinta_acabamento` e `lamina_solda`; ferramentas e fixações ficam no JSON validado `ferramentas_fabricacao`.
- `orcamento/custos.py` inclui Armalon sem adesivo, Tinta, componentes químicos e ferramentas complementares (incluindo, em Roebel na Etapa 4 `ferr_cura_condutores`, o cálculo automático por lote de 50 barras para **Barra roscada 1"** e **Porca 1"** sem margem de segurança e com substituição opcional via `cura_cond_barra_roscada_qtd`/`cura_cond_porca_qtd`). Ferramentas são informativas e não entram no subtotal de materiais sem preço configurado.
- `POST /orcamento/api/importar-maquina/` fornece materiais, parâmetros, ferramentas e fixações. A ação ocorre por botão explícito. Valores topo/fundo conflitantes são omitidos e retornam aviso, sem escolha silenciosa.
- `editor_service.py` valida finalidades e conserva os dados importados no estado do editor; o botão informa que os valores correspondentes serão substituídos antes de importar.
- Migrações aditivas: `orcamento` 0014 e 0015. Não aplicar migrações ao banco de desenvolvimento durante verificações.
- Após concluir um conjunto de alterações deste app, atualize este documento uma vez para o conjunto, não uma vez por arquivo.


## Variacoes de bobina por passo no editor
- `DadosGeometricosRoebel` guarda `possui_varios_tamanhos_bobina`, passo legado e `tipo_canal`; `BobinaVariacaoOrcamento` guarda passo, quantidade e medidas de cada tamanho. A migracao e `orcamento/migrations/0016_dadosgeometricosroebel_passo_and_more.py`. `tipo_canal` e `cheia` (uma perna) ou `duplo` (duas), padrao `duplo`, sem ajuste automatico por Cavalete.
- `orcamento/editor_service.py` serializa, valida soma das quantidades com `quantidade_barras`, salva transacionalmente e simula usando variacoes em memoria. IDs existentes sao validados para nao aceitar registros de outro orcamento.
- `VariacoesBobinaFields.tsx`, `GeometriaFields.tsx`, `editorTypes.ts` e `useOrcamentoEditor.ts` formam a edicao; `EtapaResultados.tsx` mostra comprimento e quantidade por variacao.
- Armalon por tira: Cavalete = parte reta + 250 mm; Roebel = parte reta + cabeceira A + cabeceira B; Multiespira convencional = parte reta + metade de cada cabeceira. O compilador consolida todas as variacoes antes de arredondar rolos.
- `orcamento/tests.py` cobre validacao da quantidade, reordenacao e persistencia das variacoes Cavalete.
- Atualize este documento uma unica vez ao concluir alteracoes em varios arquivos do app.

## Isolação da transposição no orçamento (Roebel exclusivo)
- `orcamento/custos.py` trata a isolação da transposição exclusivamente no ramo Roebel (`_montar_linha_transposicao`), consumindo `consolidado.iso_transposicao` por material. Em cotação por metro usa a metragem consolidada (até 3 casas); em cotação por rolo (`rl` ou `un`), multiplica o preço unitário pelo equivalente fracionário exato sem arredondamento de exibição (`metros × preço ÷ comprimento_rolo_m`) e exibe o equivalente arredondado para até 1 casa decimal (`ROUND_HALF_UP`). Sem `comprimento_rolo_m`, preserva a metragem, não contabiliza custo em rolos e informa a pendência de conversão.
- `orcamento/editor_service.py` apresenta o card técnico da transposição apenas para Roebel com metros (até 3 casas) e rolos equivalentes (até 1 casa ou aviso de cadastro).
- Em Multiespiras (incluindo Cavalete), `EtapaSetores.tsx`, `EtapaItens.tsx`, `MateriaisSetor.tsx`, `editor_service.py` e `custos.py` omitem por completo a designação e os fluxos de transposição, exibindo `isolacao_condutores` exclusivamente como **Isolação entre espiras**. Coberto por `OrcamentoIsolacaoTransposicaoTests` em `orcamento/tests.py`.

## Resina de consolidação

O detalhe, os custos e a prévia usam `resultado_resina_consolidacao` e os totais `resina_consolidacao_*` do compilador para o material `consolidacao_condutores`. A dosagem no detalhe vem do cálculo e apresenta a unidade por barra ou por bobina conforme o tipo.

## Fita crepe e escova rotativa (Ferramentas — Etapa 1)
- `orcamento/escopo.py` classifica `fita_crepe` (Roebel e Multiespiras/Cavalete) e `escova_rotativa` (exclusivo Roebel) no setor `ferramentas_fabricacao` (`grupo_processo = "ferramentas"`) e na Etapa 1 (**Corte de condutores + Limpeza de pontas**), incluídos nos presets completos (`roebel_completa`, `multiespira_completa`, `fabricacao_completa` e `fabricacao_bobinagem_completa`).
- `orcamento/custos.py`, `orcamento/editor_service.py` e `MateriaisSetor.tsx` consomem `calculos["insumos_corte_condutores"]` para exibir a prévia automática, os cartões técnicos e as linhas complementares em rolos (**Fita crepe**) e unidades (**Escova rotativa**, `pares × 2 un./par`) sem margem de segurança adicional, sinalizando indisponibilidade quando faltar contagem de condutores em Roebel.

## Massa (kg) e custeio de Papel / Filme Isolante (`metros_por_kg`)
- `orcamento/custos.py` (`_montar_linha_fita_ou_manta` e `_montar_linha_transposicao`) consulta `obter_metros_por_kg_isolacao(inst)` para materiais `Isolacao` da categoria `papel_filme`: quando preenchido, substitui a unidade exibida na linha financeira por **`kg`** (com a base linear `m ÷ m/kg` no detalhe) e calcula automaticamente o subtotal por massa quando a cotação está em `kg` ou `g` (preservando a conversão por `m` ou `rl` caso o fornecedor cote nessas unidades).
- `orcamento/editor_service.py` (`_serializar_resumo_tecnico`) exibe **`kg`** como `valor_principal` nos cards técnicos das isolações quando `unidade_principal == "kg"`, mantendo o líquido em kg e a base linear em `detalhes`. Coberto por `OrcamentoPapelFilmeMassaKgTests` em `orcamento/tests.py`.

## Ranhura vinculada à máquina
- `orcamento/editor_service.py` (`simular_orcamento_payload`) reutiliza `anexar_enchimento_ranhura()` com a geometria e os calços da máquina vinculada, expondo os mesmos perfis parametrizados Tipo 1 e Tipo 2 (`calculos/calculos/perfis_ranhura.py`) para `EnchimentoRanhuraSvg.tsx` e `bobinagemDxf.ts` (SVG e DXF R12 sem textos/cotas). O orçamento apresenta o perfil completo do Tipo 1 após preencher F na máquina. Se o cadastro geométrico estiver inválido, `enchimento_ranhura` informa a pendência e a prévia avulsa continua disponível. O orçamento também pode ser simulado sem vínculo com máquina. Coberto por `OrcamentoRanhuraTipo2Tests` em `orcamento/tests.py`.

## Isolação entre colunas no orçamento (Roebel exclusivo)
- `orcamento/escopo.py` mantém `isolacao_entre_colunas` exclusivo para `barra_roebel` com `modo_calculo = "manual_extensivel"` e requisitos `["croqui_base", "feixe_ou_condutor", "ranhura"]`, permitindo informar `feixe_altura_mm` manual e as pontas `C`/`D` (`GeometriaFields.tsx`) mesmo em orçamentos sem condutor.
- `orcamento/editor_service.py` (`_serializar_resumo_tecnico`) exibe o card técnico da Etapa 2 (`isolacao_entre_colunas`) em metros lineares (`m`) a partir de `consolidado.iso_entre_colunas`, distinguindo explicitamente a estimativa técnica automática em metros da quantidade manual comercial usada em `orcamento/custos.py` (que permanece intocada em `itens_manuais`). `MateriaisSetor.tsx` destaca essa separação no editor. No quantitativo técnico, cada tira usa a parte reta (L) com 20 mm de excedente em cada extremidade. O card só aparece em Roebel. Coberto por `OrcamentoIsolacaoEntreColunasTests` em `orcamento/tests.py`.

## Cabeçalho e ordenação compartilhados na listagem
- `OrcamentosApp.tsx` utiliza `frontend/src/components/CabecalhoListagem.tsx` (variante `indigo`, largura `padrao` / `max-w-7xl`, link **Voltar ao Portal** via `initialData.urls.portal_home`, ação secundária **Cálculo Rápido de Condutor** abrindo `CalculosRapidosModal` e ação principal **Novo Orçamento** como link), `frontend/src/components/ColunaOrdenavel.tsx` (mantendo **Status** e **Ações** estáticas) e `frontend/src/utils/useOrdenacaoTabela.ts`.
- **Ordenação inicial e política de direção:** inicia por código decrescente (`id`, `desc`); ao retornar à coluna `id` após ordenar outra coluna, reinicia em `desc` (demais colunas iniciam em `asc`).
- **Responsabilidades mantidas na tela:** abas (`ativos`, `vencidos`, `todos`), filtros com `CountFilterDropdown`, comparadores pt-BR/numéricos/ISO com nulos ao final, KPIs e drawer de detalhes técnicos/financeiros.

## Seleção de materiais por categoria, busca e medidas no Editor
- `orcamento/views.py` (`get_materiais_agrupados`) e `orcamento/editor_service.py` (`_validar_finalidades_materiais`, `_extrair_selecoes_legadas`, `_serializar_opcao_material`) delegam elegibilidade e validação ao serviço compartilhado `materiais/services/selecao_service.py`: removem bloqueios por finalidade (permitindo inclusive reutilizar o mesmo ID elegível em múltiplas aplicações), mantêm isolamento estrito por tipo concreto (ex.: campos de `Fita` rejeitam `ResinaVerniz`), preservam `adesivado=False` em `protecao_forma_sem_adesivo`, mantêm o mesmo inativo já salvo no orçamento como **Inativo — seleção atual** (bloqueando novos inativos) e expõem `urls.api_selecao_material` no bootstrap.
- `GeometriaFields.tsx` (`SelectCondutor`) e `MateriaisSetor.tsx` adotam `SeletorMaterial` com busca direta, modal **Selecionar material** e atalhos **Usar medida do projeto** para isolação da transposição e entre colunas. Coberto por `FiltroFinalidadeIsolacaoTests` e `FiltroFinalidadeFitaTests` em `orcamento/tests.py`.

## Tensão nominal e processo de impregnação no Orçamento
- **Modelo (`orcamento/models.py`, migração aditiva `0017_orcamento_processo_impregnacao_and_more.py`)**: adiciona os campos opcionais `Orcamento.tensao_nominal_v` (`DecimalField`, em volts) e `Orcamento.processo_impregnacao` (`ProcessoImpregnacao`), preservando orçamentos legados e orçamentos sem `isolacao_principal` no escopo.
- **Serviço, importação e validação (`orcamento/editor_service.py`)**: serializa e persiste `tensao_nominal_v` e `processo_impregnacao`, sugere ambos na importação da máquina (`construir_importacao_maquina`, omitindo `isolacao_principal` incompatível com aviso), valida processo × tensão e fita × processo na simulação e no salvamento quando `isolacao_principal` está no escopo (sem exigir tensão/processo fora desse escopo) e exibe processo, compactação, camadas e parede final estimada no resumo técnico.
- **Custos (`orcamento/custos.py`)**: omite completamente `resina_impregnacao` das linhas de custo no processo **Resin Rich** (preservando o FK salvo e mantendo `consolidacao_condutores` intacta); em **VPI** / **Impregnação manual**, não usa a dosagem legada fixa e aceita quantidade manual explícita em `itens_manuais` ou mantém o item como complementar pendente; fita incompatível não gera custo confirmado.
- **Interface (`EtapaCadastro.tsx`, `EtapaDados.tsx`, `MateriaisSetor.tsx`, `EtapaResultados.tsx`, `useOrcamentoEditor.ts`, `detalhe_orcamento.html`)**: expõe tensão nominal (V) e processo de impregnação sincronizados entre cadastro e parâmetros de isolação principal, filtra `isolacao_principal` pelo `tipo_fita_isolante` exigido e exibe processo/compactação nos resultados e no drawer de detalhe. Coberto por `ProcessoImpregnacaoOrcamentoTests` em `orcamento/tests.py`.

## Seleção contextual, estados técnicos e subtotal parcial no Orçamento
- **Validação contextual (`orcamento/editor_service.py`, `MateriaisSetor.tsx`)**: `_validar_finalidades_materiais` encaminha `processo_efetivo` e `familia_construtiva` para `validar_material_para_campo` (bloqueando revestimentos anti-corona/tintas/partes de sistema em `resina_impregnacao` e respeitando a ativação controlada de `MATERIAIS_FILTRO_APTIDAO_ATIVO`); `MateriaisSetor.tsx` envia `aplicacao` e `processo` ao `SeletorMaterial`.
- **Fechamento de custos e proteção contra duplicidade (`orcamento/custos.py`, `editor_service.py`, `EtapaResultados.tsx`)**:
  - `_montar_linhas_sistema_quimico` utiliza `explodir_componentes_quimico_detalhado`: quando há decomposição válida, precifica somente os componentes (nunca somando pacote completo + componentes); quando há erro de integridade ou volume sem densidade (`componentes_pendentes`), impede o fechamento do custo.
  - Itens provisórios (como `resina_cy` legada sem processo) e revestimentos anti-corona sem unidade/conversão válida (`verificar_parametros_consumo_revestimento`) seguem para `itens_complementares` com `pendente_tecnico = True`, sinalizando `subtotal_parcial = True` e `qtd_pendentes_tecnicos` sem alterar o custo dos itens não afetados. Quantidade manual explícita em `resina_impregnacao` para VPI/manual permanece suportada. Coberto por `ProcessoImpregnacaoOrcamentoTests` em `orcamento/tests.py`.
