# App Materiais

## Escopo

Catálogo tipado de materiais elétricos e mecânicos, com dados técnicos, cotações por fornecedor, configurações dinâmicas e interface React. Os modelos são modulares dentro de materiais/models/; não existe um único materiais/models.py.

## Funcionalidades principais

- Consulta, busca, filtros, ordenação, paginação e seleção em lote do catálogo.
- Criação, edição, visualização em drawer e exclusão individual ou em lote.
- Registro de múltiplas cotações/preços por fornecedor e composição de misturas de resina.
- Administração de materiais elétricos e mecânicos com formulários próprios.
- Configuração de ligas/densidades, bitolas, normas, opções técnicas e regras de codificação.
- Cadastro rápido de configurações durante o preenchimento do drawer.

## Modelos e domínio

- **base.py:** Material comum, categorias/grupos, finalidades múltiplas, dados comerciais e PrecoFornecedorMaterial.
- **eletricos.py** (fachada) e **eletricos_parts/:** Condutor (`condutores.py`), Isolacao, Fita e Termorretratil (`isolacoes.py`), ResinaVerniz e ComponenteMistura (`resinas.py`), MaterialSolda e CordaoPavio (`consumiveis.py`), Calco, Cunha, SensorTemperatura e MaterialAuxiliar (`auxiliares.py`).
- **mecanicos.py:** Chapa, BarraChata, Cantoneira, TuboPerfil, Fixador e TransmissaoMovimentacao.
- **configuracoes.py:** NormaTecnica, LigaMetalicaConfig, BitolaComercial, RegraCodificacaoMaterial e OpcaoTecnicaMaterial.
- **models/__init__.py:** reexporta os modelos públicos usados por admin, serviços e outros apps.

## Rotas

Prefixo global: /materiais/.

- Raiz: catálogo React; api/lista/ recarrega dados; api/lote/ aplica ação em materiais selecionados.
- api/configuracoes/ e api/configuracoes/<entidade>/: leitura e mutação das tabelas configuráveis.
- api/ligas/criar/, api/bitolas/criar/, api/opcoes-tecnicas/criar/ e api/normas/criar/: cadastro rápido durante edição.
- novo/, <id>/editar/, <id>/remover/ e excluir-lote/: CRUD tradicional de página inteira.
- novo/painel/ e <id>/painel/: conteúdo parcial do drawer de criação/edição/visualização.

## Arquivos e responsabilidades

### Django

- **materiais/__init__.py** e **materiais/apps.py:** pacote e configuração; apps.py registra a invalidação do cache de configurações.
- **materiais/models/__init__.py:** API pública dos modelos.
- **materiais/models/base.py:** base de materiais, finalidades e cotações/preços por fornecedor, incluindo propriedades de preço vigente/principal.
- **materiais/models/eletricos.py** e **materiais/models/eletricos_parts/:** `eletricos.py` atua como fachada de compatibilidade reexportando os 12 modelos elétricos divididos por família em `eletricos_parts/` (`condutores.py`, `isolacoes.py`, `resinas.py`, `consumiveis.py`, `auxiliares.py` e `__init__.py`).
- **materiais/models/mecanicos.py:** modelos e campos técnicos de peças/estruturais mecânicos.
- **materiais/models/configuracoes.py:** tabelas configuráveis consumidas pelos formulários, códigos e leitores.
- **materiais/forms.py:** widget/campo de múltiplas finalidades, formulários por tipo de material, formsets de preços e componentes de mistura.
- **materiais/admin.py** e **materiais/admin_modules/:** `admin.py` é o ponto de autodiscovery do Django Admin e reexporta as classes registradas em `admin_modules/` (`base.py` para filtros/inlines/base/Material/PrecoFornecedorMaterial, `eletricos.py`, `mecanicos.py` e `configuracoes.py`).
- **materiais/urls.py:** declara as rotas; **materiais/views/__init__.py** reexporta as views separadas por responsabilidade.
- **materiais/views/catalogo.py:** shell do catálogo, serialização JSON, ações em lote e criação rápida de liga, bitola, opção técnica e norma.
- **materiais/views/configuracoes.py:** serialização e operações de leitura/criação/edição/ativação/exclusão das configurações.
- **materiais/views/crud.py:** criação, edição e exclusão tradicionais, individuais e em lote.
- **materiais/views/painel.py:** HTML parcial do drawer; carrega/salva formulários, cotações e componentes de misturas em transação.
- **materiais/services/catalogo_service.py:** monta o catálogo serializado, executa ações em lote e recupera valores pré-preenchidos.
- **materiais/services/config_service.py:** leitura/cache de configurações técnicas (densidades, normas, bitolas, regras e opções); signals limpam o cache quando a configuração muda.
- **materiais/services/resumo_service.py:** formata o resumo técnico e os campos de especificação do drawer.
- **materiais/services/cadastro_rapido_service.py:** valida e cria material estrutural/fixador/transmissão via payload JSON.
- **materiais/services/finalidades_service.py:** serviço compartilhado (fonte única da verdade) para filtragem e validação por finalidade de `Isolacao` e `Fita`. Define `MAPA_FINALIDADES_CAMPO_TECNICO`, os mapas por lista e helpers (`obter_spec_campo_tecnico`, `material_compativel_com_campo`, `filtrar_materiais_por_campo`, `ids_compativeis_para_campo`, `descrever_incompatibilidade`) com suporte opcional a `posicao` para diferenciar `isolacao_condutores` entre Roebel (`condutores`) e Multiespiras (`entre_espiras`). Isolação da panqueca e entre colunas compartilham as finalidades `panqueca` e `entre_colunas`, tanto na apresentação como na validação.
- **materiais/migrations/:** histórico 0001–0026 do esquema; inclui criação/expansão de materiais e tabelas de configuração, dados iniciais de opções/bitolas, migração de preços para cotações por fornecedor e o campo `Isolacao.metros_por_kg` (`0026_isolacao_metros_por_kg.py`). Não reescreva migrações aplicadas.
- **materiais/tests.py:** testes automatizados cobrindo o serviço compartilhado de finalidades (`FinalidadesServiceTests`: precedência de `finalidades` sobre campo legado singular, rejeição de valores vazios/desconhecidos, ausência de inferência por categoria/substrato e filtragem por campo técnico).

### Templates, scripts e React

- **materiais/templates/materiais/lista.html:** shell do catálogo; injeta JSON e carrega static/react/materiais.js e o widget de múltiplas finalidades.
- **materiais/templates/materiais/partials/detalhe_material.html** e **detalhe_material/:** composição do conteúdo HTML do drawer, delegando blocos independentes para `_visualizar.html` (resumo técnico, mistura, cotações e controle em modo leitura), `_form_especificacoes.html` (config JSON, cascata de fixadores, campos técnicos e resumo derivado), `_form_mistura.html` (formset de componentes da mistura) e `_form_precos.html` (formset inline de preços por fornecedor e template vazio).
- **materiais/templates/materiais/material_form.html** e **material_confirm_delete.html:** telas CRUD tradicionais.
- **materiais/templates/materiais/widgets/multi_finalidades.html** e **materiais/static/materiais/js/multi_finalidades.js:** marcação e comportamento do campo de múltiplas finalidades.
- **frontend/src/entries/materiais.tsx:** monta MateriaisApp com o payload inicial.
- **frontend/src/apps/materiais/MateriaisApp.tsx:** coordenador da página do catálogo (cabeçalho, KPIs, atalhos de teclado, shell do drawer, modais e toast), composto pelos módulos abaixo:
  - **hooks/catalogo/useMateriaisCatalogo.ts:** estado de listagem, busca, filtros, contagens dinâmicas, ordenação, paginação, KPIs e seleção/ações em lote.
  - **hooks/drawer/usePainelMaterial.ts:** abertura/carregamento do HTML do drawer, reinicialização de widgets (`multi_finalidades.js`, condutor, mistura, mecânica, formset de preços), delegação de eventos e envio do formulário.
  - **components/catalogo/:** `CatalogoSidebar.tsx` (navegação por tipo com contagens), `FiltrosCatalogo.tsx` (busca, dropdowns e chips de filtros ativos), `TabelaMateriais.tsx` (tabela ordenável, estado vazio e paginação) e `AcoesLote.tsx` (barra contextual e modal de confirmação de exclusão em lote).
  - **components/cadastro-rapido/:** modais de criação rápida acionados pelo drawer (`CadastroRapidoLigaModal.tsx`, `CadastroRapidoBitolaModal.tsx`, `CadastroRapidoOpcaoModal.tsx` e `CadastroRapidoNormaModal.tsx`).
- **frontend/src/apps/materiais/ConfiguracoesMateriaisModal.tsx** e **configuracoes/:** coordenador do modal de configurações do catálogo, apoiado por `configuracoes/types.ts`, `configuracoes/useConfiguracoesMateriais.ts` (carga, filtros, estado do formulário e CRUD), `configuracoes/TabelaConfiguracoes.tsx` (listagem compartilhada com ações) e formulários por entidade em `configuracoes/forms/` (`BitolaFormFields.tsx`, `LigaFormFields.tsx`, `NormaFormFields.tsx`, `OpcaoTecnicaFormFields.tsx` e `RegraCodificacaoFormFields.tsx`).
- **frontend/src/apps/materiais/mecanicaDrawer.ts** e **mecanica_drawer/:** `mecanicaDrawer.ts` é a fachada pública dos widgets dinâmicos do drawer, delegando para `mecanica_drawer/comuns.ts` (tipos, leitura/gravação de config JSON e resumo derivado), `dimensoes.ts` (bitolas comerciais, densidade por liga e cálculo de massa), `fixadores.ts` (cascata de fixadores, normas e roscas), `condutor.ts` (densidade pelo metal base e seção estimada), `codigos.ts` (sugestão automática de código interno) e `precos.ts` (formset inline de cotações).
- **frontend/src/apps/materiais/types.ts:** tipos dos materiais, fornecedores, filtros, URLs e payload.
- **frontend/vite.config.ts:** registra a entrada materiais e gera static/react/materiais.js; configuração compartilhada.

## Integrações

- Usa cadastros.Fornecedor e cadastros.UnidadeMedida para fornecedores e unidades comerciais.
- Materiais tipados são consumidos por Máquinas, Cálculos, Organizador e Orçamento. Preserve tipo, IDs, campos técnicos e serialização compatíveis com esses leitores.
- Em `Isolacao` e `Fita`, os seletores técnicos de Orçamento, Cálculos, Máquinas (Prontuário) e Cadastros (Admin e importação) filtram e validam materiais exclusivamente pelo serviço compartilhado `materiais/services/finalidades_service.py`: quando `finalidades` não está vazio, ele prevalece exclusivamente; o campo legado singular (`Isolacao.aplicacao` / `Fita.finalidade`) só é usado se `finalidades` estiver vazio e o valor for conhecido, sem nunca inferir finalidade por `categoria`, `substrato`, `nome` ou `codigo_material`. Os formulários de cadastro do próprio app Materiais e a busca genérica do Organizador permanecem sem esse filtro.

## Comprimento do rolo de termorretrátil
- `Termorretratil.comprimento_rolo_m` é um campo decimal opcional, editável no drawer de materiais e no Django Admin.
- O valor aparece no resumo técnico do catálogo e informa o comprimento comercial de cada rolo, em metros.
- Cadastros existentes continuam válidos sem comprimento informado; os cálculos que convertem metros em rolos devem sinalizar a ausência do dado.
- Assim, alterar dez arquivos do mesmo app não gera dez atualizações: gera uma revisão da documentação ao concluir o conjunto.

## Finalidades para materiais de fabricação
- `materiais/services/finalidades_service.py` centraliza compatibilidade entre tipo técnico e finalidade. Campos no prontuário, lista de materiais e editor de orçamentos devem usar essa regra, sem filtros locais divergentes.
- `protecao_forma_sem_adesivo` aceita Armalon sem adesivo; materiais marcados como adesivados são excluídos, enquanto cadastros antigos sem classificação continuam selecionáveis.
- `cadarco_fibra_vidro` aceita conjuntamente as finalidades de cadarço e acabamento; a opção antiga `fita_acabamento` serve apenas para leitura de dados existentes.
- `tinta_acabamento` usa a lista de `ResinaVerniz` de acabamento/consolidação; `lamina_solda` segue o cadastro `MaterialSolda`, sem impor uma taxonomia inexistente.
- O identificador técnico canônico da proteção de forma sem adesivo é `protecao_forma_sem_adesivo`.
- `Isolacao.Aplicacao` e a migração `0025_completar_finalidades_isolacao_fita.py` alinham `OpcaoTecnicaMaterial` às finalidades canônicas usadas pelos módulos de engenharia: `condutores` (**Isolação da Transposição (Roebel)**) e `entre_colunas` (**Isolação Entre Colunas (Roebel)**) em `finalidade_isolacao` (separando visualmente de `entre_espiras` e `panqueca` para Multiespiras), além das opções faltantes em `finalidade_fita` (`cadarco`, `sacrificio`, `prepreg`, `vpi`, `cabeceira`, `espiras`) e `finalidade_resina` (`consolidacao`, `catalise`). `listar_opcoes_tecnicas` também inclui automaticamente opções canônicas do `fallback` ainda não cadastradas no banco, respeitando opções explicitamente desativadas (`ativo=False`).
- Após concluir um conjunto de alterações deste app, atualize este documento uma vez para o conjunto, não uma vez por arquivo.

## Rendimento linear (`metros_por_kg`) em Papel / Filme Isolante
- `Isolacao.metros_por_kg` (`materiais/models/eletricos_parts/isolacoes.py`, migração `0026_isolacao_metros_por_kg.py`) é um `DecimalField` opcional (`max_digits=10, decimal_places=4`) destinado exclusivamente à categoria `papel_filme` (**Papel / Filme Isolante**), informando quantos metros lineares do material correspondem a 1 kg (`m/kg`).
- `Isolacao.clean()` e `Isolacao.save()` rejeitam valores `<= 0` quando `categoria == "papel_filme"` e limpam automaticamente `metros_por_kg = None` para qualquer outra categoria.
- O drawer (`usePainelMaterial.ts`) e a tela CRUD tradicional (`material_form.html`) exibem o campo dinamicamente apenas quando `#id_categoria == "papel_filme"`, ocultando e limpando o input ao trocar de categoria. `resumo_service.py` também exibe `m/kg` no resumo técnico e na grade de especificações somente para `papel_filme`.

## Cabeçalho e ordenação compartilhados no catálogo
- `MateriaisApp.tsx` utiliza `frontend/src/components/CabecalhoListagem.tsx` (variante `rose`, largura `larga` / `max-w-[1440px]`, link **Voltar ao Portal** via `initialData.urls.portal_home`, ação secundária **Configurações** abrindo `ConfiguracoesMateriaisModal` e ação principal **Novo Material** preservando `tipoFiltro` na URL do drawer).
- `useMateriaisCatalogo.ts` utiliza `frontend/src/utils/useOrdenacaoTabela.ts` (**ordenação inicial:** `nome`, `asc`, mantendo o retorno automático à página 1 quando a ordenação muda) e `TabelaMateriais.tsx` utiliza `frontend/src/components/ColunaOrdenavel.tsx` (modo compacto `px-2.5 py-3`, mantendo o checkbox de seleção em lote e a coluna fixa **Ações** estáticos).
- **Responsabilidades mantidas no app:** comparadores pt-BR (incluindo booleanos de status, numéricos de preço e nulos), contagens cruzadas por família/grupo/fornecedor, paginação de 25 itens, seleção e ações em lote.

## Edição rápida de parâmetros técnicos via API (`api_completar_parametros`)
- **Rota e view (`materiais/urls.py`, `materiais/views/parametros_tecnicos.py`, `materiais/views/__init__.py`)**: registra `/materiais/api/<int:pk>/completar-parametros/` (`name="api_completar_parametros"`, `MaterialCompletarParametrosApiView`, restrita a `GET` e `POST`; outros métodos retornam `405`). Preserva intactos o drawer HTML (`materiais/views/painel.py`) e o cabeçalho `X-Material-Salvo`.
- **Serviço e política (`materiais/services/parametros_tecnicos_service.py`)**: centraliza sem dependência de Cálculos:
  - **Controle de acesso (`usuario_pode_completar_parametros`)**: autoriza exclusivamente usuário autenticado, ativo (`is_active=True`), `is_superuser=True` e `get_username() == "marcelo.neto"`. Qualquer outro usuário autenticado (incluindo outros superusuários ou usuários com permissão de alteração de materiais) recebe HTTP `403`; sessões anônimas recebem `401` e CSRF continua obrigatório no `POST`.
  - **Escopo de tipos e campos**: `Condutor` conforme `forma` (`retangular`: `largura_mm`, `altura_mm`, `largura_isolacao_mm`, `altura_isolacao_mm`; `quadrado`: `lado_mm`, `lado_isolacao_mm`; `redondo`: `diametro_mm`, `diametro_isolacao_mm`; `densidade_kg_m3` fora do atalho), `Isolacao` (`espessura_mm`, `largura_mm`, `comprimento_rolo_m`), `Fita` (`espessura_mm`, `largura_mm`, `comprimento_rolo_m`) e `Termorretratil` (`comprimento_rolo_m`). Elegível apenas quando o valor atual é nulo, vazio ou `<= 0` (materiais inativos já vinculados podem ser completados mantendo `ativo=False`).
  - **Contrato e persistência parcial**: `GET ?campos=...` devolve `material` e `campos` com `rotulo`, `unidade`, `valor` (string decimal canônica ou `null`) e `casas_decimais`, ou `409` com `valores_atuais` se algum campo já estiver preenchido. `POST` recebe `{"valores": {...}, "valores_esperados": {...}}`, valida com `Decimal` e `Field.clean` (aceitando `,` ou `.`, sem separador de milhar e sem arredondamento silencioso), executa em `transaction.atomic()` com `select_for_update()` no registro base e concreto (compatível com PostgreSQL), retorna `409` sem gravar nada se houver divergência ou valor já positivo, e persiste via `models.Model.save(instancia, update_fields=...)` preservando os demais campos, finalidades, status `ativo` e cotações. Coberto por `CompletarParametrosMaterialApiTests` em `materiais/tests.py`.

## Seleção unificada por categoria, busca e medidas (`api_selecao`) e `FamiliaMaterial`
- **Serviço compartilhado (`materiais/services/selecao_service.py`) e API (`materiais/views/selecao.py`, rota `GET /materiais/api/selecao/`, `name="api_selecao"`)**:
  - Centraliza a elegibilidade de materiais por **tipo concreto** (`CONTEXTOS_SELECAO` e `CONTEXTO_POR_CAMPO_TECNICO`), removendo a **finalidade cadastrada** como bloqueio de seleção/validação nos fluxos de engenharia (`maquinas`, `calculos`, `orcamento` e `cadastros`). `finalidades` e `finalidades_service.py` permanecem preservados sem bloqueio.
  - Impõe estritamente o isolamento de tipo concreto (ex.: campos de `Fita` nunca aceitam `ResinaVerniz`/verniz), o status ativo para novas escolhas (preservando o mesmo registro inativo já vinculado com `selecao_atual_inativa=True` — **Inativo — seleção atual**) e requisitos técnicos explícitos (`protecao_forma_sem_adesivo` mantém `adesivado=False`).
  - Oferece busca normalizada por termos parciais em qualquer ordem (ignorando maiúsculas/acentos, tratando `,`/`.` entre dígitos como decimal e `x`/`×` entre dimensões como equivalentes, preservando distinção entre códigos como `1230G` e `1230M`), filtro por **categoria física** como primeiro filtro, comparação exata/mínima/máxima de medidas em `Decimal` (`igual` padrão, `min`, `max`), separação entre `sugestoes` e `outras_opcoes` (carregadas sob demanda com `incluir_outras=1` e `divergencias`) e paginação (`page_size` padrão 25, teto 50).
- **Agrupamento opcional por modelo (`materiais/models/familias.py`, `Material.familia`, migração aditiva `0027_familiamaterial_material_familia.py`)**:
  - `FamiliaMaterial` (`nome`, `identificador` único, `fabricante`, `descricao`, `ativo`) permite agrupar variantes de medidas sob um mesmo modelo sem alterar FKs nem executar preenchimento em massa. `Material.familia` é opcional (`null=True, blank=True, on_delete=PROTECT`), editável em todos os formulários via `CAMPOS_IDENTIFICACAO` (`materiais/forms.py`) e registrado em `materiais/admin_modules/configuracoes.py`.
  - `catalogo_service.py` serializa `familia_id`, `familia_nome` e `familia_identificador`; o catálogo React (`FiltrosCatalogo.tsx`, `AgrupamentoModeloCatalogo.tsx`, `useMateriaisCatalogo.ts`) oferece a visualização opcional **Agrupar por modelo** com seção **Sem modelo agrupado**.
- **Componentes React compartilhados (`frontend/src/components/selecionarMaterial/`)**: `SeletorMaterial.tsx`, `SelecionarMaterialModal.tsx`, `useSelecaoMaterial.ts`, `buscaMaterial.ts` e `types.ts` fornecem busca direta no campo e modal **Selecionar material** (com filtro de categoria física em primeiro lugar, filtros de medida, atalho **Usar medida do projeto**, navegação opcional por modelo e botão explícito **Ver outras opções**), reutilizados em Máquinas, Cálculos e Orçamento.
- **Componentes de mistura (`materiais/forms.py`, `materiais/static/materiais/js/seletor_material_select.js`, `usePainelMaterial.ts`)**: `ComponenteMisturaForm` restringe novas escolhas a `ResinaVerniz` ativas preservando componente inativo já vinculado e recebe busca progressiva no drawer e no formulário tradicional. Coberto por `SelecaoMaterialServiceApiTests` em `materiais/tests.py`.

## Classificação técnica de fitas isolantes (`tipo_fita_isolante`) e carga controlada
- **Modelo e taxonomia compartilhada (`materiais/models/eletricos_parts/isolacoes.py`, migração aditiva `0028_fita_tipo_fita_isolante_isolacao_tipo_fita_isolante.py`)**: define `TipoFitaIsolante` (`prepreg` = **Prepreg**, `mica_seca` = **Fita de mica seca**, vazio permitido) e o campo `tipo_fita_isolante` tanto em `Isolacao` quanto em `Fita` (reexportado em `materiais/models/__init__.py`), além dos helpers `eh_fita_isolante_elegivel` e `rotulo_tipo_fita_isolante` (exibindo **Não classificada** em fitas elegíveis sem classificação).
- **Formulários, Admin e resumo (`materiais/forms.py`, `materiais/admin_modules/eletricos.py`, `materiais/services/resumo_service.py`)**: expõe o campo opcional em `IsolacaoForm`, `FitaForm`, `IsolacaoAdmin`, `FitaAdmin` e no resumo técnico / grade de especificações.
- **Seleção e API (`materiais/services/selecao_service.py`, `materiais/views/selecao.py`, `frontend/src/components/selecionarMaterial/`)**: `GET /materiais/api/selecao/` e `validar_material_para_contexto`/`validar_material_para_campo` suportam filtro opcional `tipo_fita_isolante=prepreg|mica_seca` independente de `finalidades` legadas e sem depender de `Maquina` ou `Orcamento`.
- **Comando controlado (`materiais/management/commands/classificar_fitas_isolantes.py`)**: executa por padrão em modo somente leitura (prévia) e exige `--aplicar` para gravar em `transaction.atomic()` com `select_for_update()`, conferindo modelo concreto (`Isolacao`), código exato, nome esperado e valor atual vazio para os 4 registros confirmados (`412`, `ISO-KR-004`, `2816`, `ISO-VR-003` → `prepreg`), preservando classificações manuais e mantendo `409`, `410`, `18551`, `1126` e `1231` sem preenchimento automático. Coberto por `ClassificacaoFitasIsolantesTests` em `materiais/tests.py`.

## Catálogo técnico, aptidões por contexto, misturas e revisão controlada
- **Modelo de aptidão técnica (`materiais/models/aptidoes.py`, migração aditiva `0029_aptidaotecnicamaterial.py`)**: cria `AptidaoTecnicaMaterial` vinculado à variante (`Material`) com `(material, aplicacao, processo)` único, `decisao` (`apto`, `inapto`, `pendente`), `evidencia`, `revisao_ficha`, `responsavel` e `data_decisao`. Em `impregnacao_principal`, `vpi` e `manual` exigem decisão separada (não herdam `geral`) e `resin_rich` não aceita decisão `apto`. Registrado em `materiais/admin_modules/configuracoes.py` e como inline em `IsolacaoAdmin`, `FitaAdmin` e `ResinaVernizAdmin` (`materiais/admin_modules/eletricos.py`).
- **Política contextual (`materiais/services/aptidoes_tecnicas.py`)**: centraliza o mapeamento campo técnico → aplicação (`APLICACAO_POR_CAMPO_TECNICO` / `obter_aplicacao_por_campo`), ativação progressiva controlada por `settings.MATERIAIS_FILTRO_APTIDAO_ATIVO` (desligada por padrão em modo de transição para permitir auditoria e rollback sem perda de classificações), exclusão estrutural de `PARTE_SISTEMA`, tintas e revestimentos anti-corona em `impregnacao_principal`, validação de parâmetros de consumo/conversão de revestimentos anti-corona (`verificar_parametros_consumo_revestimento`) e escopo restrito de `tipo_fita_isolante`.
- **Escopo estrito de `tipo_fita_isolante` (`materiais/models/eletricos_parts/isolacoes.py`, `resumo_service.py`, `selecao_service.py`)**: restrito exclusivamente a fitas de mica destinadas à isolação principal (`isolacao_reta` e `isolacao_cabeceiras`). Fitas condutivas, semicondutivas, de acabamento, amarração/cadarço, sacrifício, antiaderentes e autofusão exibem **Não aplicável**, rejeitam novos valores em `clean()` e têm eventuais valores legados ignorados nos seletores e cálculos.
- **Integridade de misturas químicas (`materiais/models/eletricos_parts/resinas.py`, `materiais/forms.py`)**: `ComponenteMistura.clean()`, `ComponenteMisturaForm` e `BaseComponenteMisturaFormSet` bloqueiam autorreferência (`sistema == componente`), ciclos no grafo de componentes, proporção `<= 0` e mistura de bases peso/volume no mesmo sistema.
- **Seleção contextual (`materiais/services/selecao_service.py`, `materiais/views/selecao.py`, `frontend/src/components/selecionarMaterial/`)**: `GET /materiais/api/selecao/` aceita `aplicacao` e `processo`, retorna `politica_contexto` (com motivo explícito quando não houver candidatos aprovados com filtro estrito ativo) e badges `aptidao_status`/`aptidao_motivo` nas opções.
- **Comando controlado de revisão (`materiais/services/revisao_catalogo_service.py`, `materiais/management/commands/revisar_catalogo_materiais.py`)**: lê `catalogo_materiais_revisado_atualizacao.xlsx` em modo somente leitura por padrão (0 escritas), valida cabeçalhos exatos, vincula por `(ID, modelo)`, sinaliza lacunas de taxonomia sem coerção (`Fita / Manta Condutiva`, `Placa / Folha de Mica (Micanite)`), detecta edições concorrentes, divergências banco × ficha e erros de mistura, organiza 5 lotes (`categoria_familia`, `ficha_dimensional`, `classificacao_fita`, `aptidao`, `integridade_mistura`) com suporte a `--lote`, `--aprovados-ids` e `--aplicar` transacional/idempotente, e reporta cobertura de aprovados por contexto. Coberto por `AptidaoTecnicaMaterialTests` em `materiais/tests.py`.

## Otimização de `Material.instancia_especifica`
- Em `materiais/models/base.py`, `Material.instancia_especifica` retorna `self` imediatamente quando `self._meta.concrete_model is not Material`, evitando reconsultas SQL N+1 ao descritor reverso multi-tabela em instâncias já carregadas de subclasses concretas (`Isolacao`, `Fita`, `ResinaVerniz`, `Condutor`, etc.). Para instâncias da tabela base `Material`, preserva a resolução segura da subclasse concreta via `getattr` com tratamento de `ObjectDoesNotExist`. Coberto por `InstanciaEspecificaPerformanceTests` em `materiais/tests.py`.
