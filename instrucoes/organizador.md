# App Organizador

## Escopo

App de gestão de Ordens de Serviço e documentação técnica. Mantém a hierarquia OS → Conjunto (ou Componente) → Subconjunto → Item → Documento, acompanha revisões e arquivos e associa processos/rotas de fabricação à estrutura do projeto.

Integra arquivos do sistema de arquivos, CAD, PDFs e planilhas. Ao alterar operações de arquivos físicos, preserve os fluxos de backup e sincronização em `sync_fs.py`.

Pela Central de Projetos, Documentos abre a árvore do acervo vinculado. `os_detalhe.py`, `documentos.py` e `os_persistencia.py` validam a OS explícita quando recebida e aplicam o menu nos detalhes e na edição contextualizada. A serialização contextual preserva os links para o gerenciamento. O detalhe direto do Organizador continua disponível.

## Funcionalidades principais

- Cadastro, consulta, edição, exclusão e exportação de Ordens de Serviço (Modelos 1 e 2).
- Criação e edição em cascata de conjuntos/componentes, subconjuntos, itens e documentos.
- Controle de código, revisão (`R00`–`R09`), disciplina, responsáveis, status, histórico e arquivos adicionais (adendos).
- Upload em lote, atualização em lote, importação/exportação Excel, exportação PDF e download ZIP.
- Gerenciamento de documentos: abrir/selecionar CAD (SolidWorks 3D/2D), explorar pasta, baixar/desanexar arquivos e visualizar PDF.
- Extração e edição de Lista de Materiais (LM) a partir de PDF com IA, busca genérica no catálogo e cadastro rápido de materiais.
- Catálogo de processos, modelos de rota reutilizáveis e etapas vinculadas a conjunto, subconjunto ou item.

## Rotas

Prefixo global: `/organizador/`.

- Raiz e `os/<id>/`: lista e detalhe da OS; `os/nova/`, `editar/` e `excluir/` fazem CRUD.
- Rotas de conjunto, subconjunto, item e documento: cadastro, edição e exclusão.
- Rotas de documentos: gerenciamento, visualização/download, CAD, arquivos adicionais e desanexação.
- Rotas em lote: upload, atualização, ZIP, planilha modelo/importação e exportação Excel/PDF.
- Rotas de lista de materiais: extrair/salvar LM do PDF, buscar material e criar material rápido.
- Rotas de processos: consultar/alterar rotas e etapas, aplicar modelos e criar modelos/processos (com rotas diretas para item por compatibilidade).

Consulte **organizador/urls.py** antes de alterar rotas; o frontend usa URLs fornecidas pelo Django e várias operações JSON.

## Arquivos e responsabilidades

### Django: domínio

- **organizador/models/**: pacote modular. `estrutura.py` define `OrdemServico`, `Conjunto`, `Subconjunto` e `Item`; `documentos.py` define `DocumentoItem`, `ArquivoAdicionalDocumento` e `HistoricoDocumento`; `lista_materiais.py` define itens da LM; `processos.py` define catálogo, modelos, rotas e etapas; `configuracoes.py` define configurações de finalidade/extensão; `base.py` concentra escolhas e utilitários.
- **organizador/models/__init__.py**: reexporta modelos e constantes públicos.
- **organizador/forms.py**: formulários da OS, hierarquia e documentos.
- **organizador/admin.py**: configuração do Django Admin.
- **organizador/apps.py** e **organizador/signals.py**: registro de sinais para sincronização e invalidação de cache.

### Django: views

- **organizador/views/__init__.py**: fachada que reexporta views por domínio para as URLs.
- **organizador/views/os.py**: fachada de compatibilidade que reexporta as views de OS e helpers compartilhados a partir dos módulos abaixo:
  - **views/os_lista.py**: `lista_os_view` e montagem do payload da listagem.
  - **views/os_detalhe.py**: `detalhe_os_view`, montagem do contexto inicial da tela de detalhe e leitura da preferência de visualização por cookie do usuário (`organizador_vis_u<id>`, padrão `hierarquia`).
  - A view de detalhe também expõe fotos_url e total_fotos para o vínculo com cadastros.OrdemServico; o botão de fotos só aparece para OS oficial vinculada.
  - **views/os_serializacao.py**: serialização da hierarquia (`_serializar_conjuntos_os`), montagem do catálogo de OS oficiais (`_montar_catalogo_os_cadastros`) e helpers comuns de requisição/formulário.
  - **views/os_payload.py**: leitura, normalização e validação dos payloads JSON da hierarquia, responsáveis e disciplinas.
  - **views/os_persistencia.py**: salvamento de OS com hierarquia (`_salvar_os_com_hierarquia`), `cadastrar_os`, `editar_os`, `excluir_os` e formatação de `ValidationError`.
- **views/estrutura.py**: CRUD de conjuntos, subconjuntos e itens.
- **views/documentos.py**: CRUD/gerenciamento de documentos e extração de LM.
- **views/arquivos.py**: operações CAD/PDF, downloads, exploração e arquivos adicionais.
- **views/bom.py**: salvamento da LM, busca de materiais e cadastro rápido.
- **views/lotes.py**: upload em lote, atualização em lote, planilha modelo/importação e ZIP.
- **views/relatorios.py**: exportações PDF e Excel.
- **views/processos.py**: endpoints JSON de rotas, etapas, catálogo e modelos.

### Django: serviços e utilitários

- **organizador/services/processos_service.py**: fachada de compatibilidade (consumida por `views/processos.py`, `views/os_serializacao.py` e pelo app `pcp`) que reexporta o pacote **organizador/services/processos/**:
  - `comum.py`: parsing/validações simples, permissões do catálogo, resolução de entidade alvo e obtenção/criação de rota.
  - `regras.py`: cálculos e formatação de tempo, transições permitidas de status e `calcular_resumo_rota`.
  - `serializacao.py`: serializadores de processo, etapa, modelo, rota, resumo de árvore e contexto completo.
  - `rotas.py`: consolidação de conflitos, configuração da rota e operações transacionais de adicionar, atualizar (com sincronização PCP), remover e reordenar etapas.
  - `modelos.py`: criação/aplicação de modelos de rota e criação de processos no catálogo.
- **organizador/services/gerenciar_documento_service.py**: dados da tela de gerenciamento e interpretação/vínculo dos itens da LM.
- **organizador/services/config_service.py**: leitura/cache de finalidades e extensões; registro de invalidação.
- **organizador/identificador_mecanico.py**: fachada de compatibilidade (consumida por `materiais/services/cadastro_rapido_service.py`, `extrator_lm.py`, `views/bom.py` e serviços/testes) que reexporta o pacote **organizador/identificacao/**:
  - `normalizacao.py`: normalização de texto/código, mapeamento catálogo ↔ categoria LM, dimensões, roscas e especificações.
  - `catalogo.py`: busca de materiais mecânicos, geração/unicidade de código interno e sugestões de cadastro.
  - `documentos.py`: busca de documento por número de peça e mapa de documentos da OS.
  - `classificacao.py`: classificação do tipo de item, métricas dimensionais, resumo e `identificar_item_mecanico`.
- **organizador/excel_import.py**: fachada de compatibilidade (consumida por `views/lotes.py`) que reexporta o pacote **organizador/excel/**:
  - `normalizacao.py`: cabeçalhos, aliases, status, datas, revisão, disciplina, segmentos de código e responsáveis.
  - `analise.py`: detecção de aba/cabeçalho, `LinhaExcelPreview`, `ResultadoAnaliseExcel` e `analisar_planilha_excel`.
  - `importacao.py`: execução transacional (`executar_importacao_excel`).
  - `modelo.py`: geração da planilha-modelo (`gerar_modelo_planilha_excel`).
- **organizador/extrator_lm.py**: extração de itens da lista de materiais em PDF via IA.
- **organizador/sync_fs.py**: sincronização, backup e limpeza de arquivos/pastas físicos.
- **organizador/urls.py**: catálogo das rotas; **migrations/**: histórico do esquema/configurações; **tests.py** e **tests_processos.py**: testes automatizados do app e das regras de processos.

### Templates e estáticos Django

- **templates/organizador/lista_os.html**, **detalhe_os.html**, **os_form.html** e **form_gerenciar_arquivos.html**: shells React versionados via `{{ react_build_version }}`.
- **templates/organizador/upload_lote.html**: composição principal do upload em lote usando includes em **templates/organizador/partials/** (`upload_lote_barra_acoes.html` e `upload_lote_modal_finalidade.html`) e estáticos em **static/organizador/css/upload_lote.css** e **static/organizador/js/upload_lote.js**.
- Demais templates Django de apoio: `conjunto_form.html`, `subconjunto_form.html`, `item_form.html`, `documento_form.html`, `confirmar_exclusao.html`, `importar_excel.html` e `relatorio_pdf.html`.

### React (`frontend/src/apps/organizador/`)

- Entradas em **frontend/src/entries/**: `organizador_lista.tsx`, `organizador_detalhe.tsx`, `organizador_form_os.tsx` e `organizador_gerenciar.tsx`.
- **OrganizadorListaApp.tsx** e **OrganizadorDetalheApp.tsx**: listagem de OS e tela principal de detalhe (árvore, filtros, seleção e ações em lote).
- **components/detalhe/** e **hooks/**: barra de ações unificada (`BarraAcoesEstrutura.tsx`), árvore documental (`ArvoreDocumental.tsx`), visão em lista ordenável (`ListaDocumental.tsx`), menu `+ Novo` (`MenuNovoRegistro.tsx`), cards, linhas de documento, filtros, indicadores, menus de arquivos, modais de lote/ZIP e hooks de expansão, filtros, seleção, lista ordenada (`useListaDocumentos.ts`) e preferências por cookie (`usePreferenciasVisualizacao.ts`).
- **form_os/**: formulário multi-etapas de criação de OS:
  - `OrganizadorFormOsApp.tsx` (coordenador), `useFormOs.ts` (estado/payloads), `hierarquiaUtils.ts` (utilitários puros), `types.ts`, e componentes de etapa `EtapaDadosOs.tsx`, `EtapaHierarquiaDocs.tsx`, `EtapaResponsaveisDocs.tsx` e `EtapaRevisaoOs.tsx`.
- **modals/**:
  - `StatusArquivosModal.tsx` (coordenador) + **modals/status_arquivos/**: `useStatusArquivos.ts`, `types.ts`, `AbaAcoes.tsx`, `AbaHistorico.tsx`, `AbaArquivosCadastrados.tsx`, `AbaListaMateriais.tsx`, `LmVisaoConsolidada.tsx`, `LmVisaoDireta.tsx` e `LmVisaoSubmontagens.tsx` (mantendo abas montadas via `hidden` para preservar estado não salvo).
  - `ArvoreEntityModal.tsx` (coordenador) + **modals/arvore/**: `types.ts`, `FormConjunto.tsx`, `FormSubconjunto.tsx`, `FormItem.tsx` e `FormDocumento.tsx`.
- **gerenciar/**:
  - `GerenciarDocumentoApp.tsx` (coordenador) + **gerenciar/documento/**: `useGerenciarDocumento.ts`, `ArquivosPrincipaisCard.tsx`, `AdendosSalvosCard.tsx`, `FormularioEnvioDocumento.tsx` (preservando POST multipart nativo) e `HistoricoLateral.tsx`.
  - `ListaMaterialModal.tsx` (coordenador) + **gerenciar/lista_material/**: `lmUtils.ts`, `useListaMaterialModal.ts`, `LmExtracaoMetaBar.tsx`, `LmTabelaCategoria.tsx` e `LmAutocompletePopover.tsx` (reutilizando `CadastroRapidoMaterialModal.tsx`).
  - `CadastroRapidoMaterialModal.tsx`, `ExplorerCadModal.tsx`, `ListaMaterialSidebar.tsx` e `types.ts`.
- **processos/**:
  - `AbaProcessosItem.tsx` (coordenador), `ConfiguracaoRotaCard.tsx`, `ResumoTemposRota.tsx`, `ListaEtapasRota.tsx`, `EtapaRotaFormModal.tsx`, `ModelosRotaDrawer.tsx`, `NovoProcessoCatalogoModal.tsx`, `ProcessosItemModal.tsx`, `api.ts` e `types.ts`.
- **types.ts** e **utils/documentos.ts**: contratos compartilhados e utilitários.

## Integrações e cuidados

- **PCP** consome `organizador.services.processos_service` e etapas de rota do Organizador para alocação e apontamento.
- **Materiais** consome `organizador.identificador_mecanico` (`categoria_lm_para_tipo_catalogo`) e fornece o catálogo para os itens da LM (busca genérica preservada sem filtro de finalidade).
- **Cadastros** fornece relações de OS/máquina/usina.
- **Fotos** usa o mesmo cadastro oficial de OS; o cabeçalho do detalhe oferece atalho para a galeria de fotos e vídeos e exibe a quantidade total de mídias.
- Mantenha as fachadas `views/os.py`, `services/processos_service.py`, `identificador_mecanico.py` e `excel_import.py` preservando todos os símbolos públicos utilizados pelos consumidores.

## Criação e edição na árvore documental

- O menu **+ Novo**, em `components/detalhe/MenuNovoRegistro.tsx`, cria entidades a partir da OS. As opções são habilitadas conforme os pais existentes na árvore completa. Os botões nos cards abrem o mesmo fluxo já no ramo do card.
- `organizador/urls.py` registra `os/<os_id>/subconjunto/novo/`, `os/<os_id>/item/novo/` e `os/<os_id>/documento/novo/`. As rotas abertas pelos cards continuam disponíveis. O Modelo 2 expõe componentes e itens com o subconjunto interno `000`.
- `views/hierarquia.py` monta as opções estruturadas e os códigos sugeridos por pai. As views de `estrutura.py` e `documentos.py` ancoram o formulário na OS da rota ou do registro. Os querysets de `forms.py` validam os vínculos nessa OS também no POST.
- `modals/ArvoreEntityModal.tsx` mantém a seleção e o estado de edição manual do código. `modals/arvore/SeletoresHierarquia.tsx` filtra as opções a cada nível. Ao mudar o pai, seleciona o primeiro filho disponível e informa quando o ramo está vazio. Após salvar, o modal abre os nós do ramo de destino.
- Nos modais do Modelo 1, **Novo Conjunto** permite montar Subconjunto → Item → Documento. **Novo Subconjunto** reaproveita `modals/arvore/ItensIniciais.tsx` para cadastrar vários itens com seus próprios documentos. O Modelo 2 usa o mesmo editor de itens dentro de **Novo Componente**. `views/estrutura.py` valida os códigos por pai e grava a cascata em uma transação.
- Ao mover documentos ou seus pais, o salvamento passa pelos modelos e mantém a realocação de arquivos de `sync_fs.py`.
- `organizador/models/estrutura.py` expõe `OrdemServico.titulo_documentos`: quando o campo `descricao` (*Título nos Documentos / Complemento*) está preenchido, ele substitui `nome_os` na formatação do título dos documentos (`DocumentoItem.nome_completo_formatado`, relatórios Excel e pré-visualizações) sem alterar o nome da pasta física da OS (`nome_pasta_os`). Quando vazio, volta automaticamente ao nome da OS oficial.
- `test_hierarquia.py` cobre criação, edição, próximos códigos, rejeição de vínculos entre OS, realocação do PDF, isolamento do cookie de visualização por usuário e substituição do título dos documentos via campo `descricao`.

## Visualização Hierarquia vs. Lista

- `BarraAcoesEstrutura.tsx` oferece alternância entre **Hierarquia** (padrão) e **Lista** sem alterar os filtros de `FiltrosArvore.tsx` / `useFiltrosArvore.ts`, preservando `MenuNovoRegistro`, "Meus Itens", seleção em lote e modais de arquivos/status/processos nos dois modos.
- No modo **Lista**, `useListaDocumentos.ts` projeta `arvoreFiltrada` em linhas ordenáveis por **Código**, **Título**, **Responsável** ou **Data** (crescente/decrescente, mantendo registros sem responsável ou sem data ao final) e `ListaDocumental.tsx` exibe o caminho hierárquico (Modelos 1 e 2) em tabela com rolagem horizontal (`min-w-[1040px]` em container `overflow-x-auto` com `min-w-0` na coluna da grade), paginação de 25 documentos por página e aviso caso existam estruturas sem documentos cadastrados.
- `usePreferenciasVisualizacao.ts` e `views/os_detalhe.py` persistem `{ modo, ordenar_por, direcao }` em cookie individual por usuário autenticado (`organizador_vis_u<user_id>`, fallback `organizador_vis_anon`, `path=/`, `SameSite=Lax`), garantindo que usuários diferentes no mesmo navegador mantenham preferências independentes com padrão em `hierarquia`.

## Documentos de todos os projetos

- `organizador/services/consulta_documental.py` fornece a consulta global para o Portal. Usa os códigos e títulos dos modelos de domínio, aplica filtros no banco e carrega em lote os códigos de conjunto, subconjunto, item e documento. A consulta da árvore é somente leitura, inclusive para componentes legados sem subconjunto técnico.
- A árvore global acrescenta o nível OS/Projeto acima dos níveis existentes. No Modelo 2, os itens aparecem diretamente no componente, assim como no detalhe da OS.
- O gerenciamento mantém o vínculo da OS e aceita retorno apenas ao caminho local da consulta de Documentos. O menu do projeto e os links de edição continuam usando as permissões das rotas do Organizador.

## Manutenção da documentação

Atualize este arquivo uma vez ao concluir o conjunto de alterações do app. Registre as rotas, contratos e responsabilidades que mudaram no conjunto.

## Cabeçalho e ordenação compartilhados na listagem
- `OrganizadorListaApp.tsx` utiliza `frontend/src/components/CabecalhoListagem.tsx` (variante `slate`, largura `padrao` / `max-w-7xl`, link **Voltar ao Portal** via `initialData.urls.portal_home` e ação principal **Criar Nova OS** como link), `frontend/src/components/ColunaOrdenavel.tsx` (mantendo **Ações** estática) e `frontend/src/utils/useOrdenacaoTabela.ts`.
- **Ordenação inicial e política de direção:** inicia por data de criação decrescente (`criado_em_iso`, `desc`); ao voltar para `criado_em_iso`, reinicia em `desc` (demais colunas iniciam em `asc`).
- **Responsabilidades mantidas na tela:** pesquisa por palavras-chave/frase exata (`correspondeBusca`), comparador local pt-BR/numérico, KPIs e navegação para o detalhe de cada OS. A tela de detalhe (`ListaDocumental.tsx`) permanece independente.

## Busca aprimorada do catálogo na Lista de Materiais (LM)
- `organizador/views/bom.py` (`buscar_materiais_catalogo_view`) reutiliza a tokenização e normalização de `materiais/services/selecao_service.py`, aceitando termos parciais e múltiplos termos em qualquer ordem (mantendo o limite mínimo de 3 caracteres, a priorização por categoria da LM e o contrato `items`), acrescentando `categoria_label` e `resumo_curto` exibidos em `LmAutocompletePopover.tsx`. Coberto em `ListaMaterialMateriasPrimasTests` (`organizador/tests.py`).
