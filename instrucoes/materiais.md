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

