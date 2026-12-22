# Candidatos a refatoração

## Escopo do levantamento

Inventário de 548 arquivos de código, templates e estilos dos 13 apps Django e dos módulos React do projeto. Inclui JavaScript e CSS mantidos no repositório. Exclui testes, migrações, dependências, artefatos de build e scripts auxiliares. Há 37 arquivos com 600 linhas ou mais e 17 com 900 linhas ou mais. As contagens são um retrato do código local. A prioridade considera as responsabilidades misturadas no arquivo, as mudanças previstas e o número de consumidores afetados. A regra permanente de organização está em [AGENTS.md](AGENTS.md).

## Prioridade 1 — Cálculos

| Arquivo | Linhas | Divisão proposta | Complexidade |
| --- | ---: | --- | --- |
| `frontend/src/apps/calculos/MaterialCalculationCards.tsx` | 1.397 | Separar a configuração e elegibilidade das aplicações, a transformação dos dados e a renderização. Extrair o detalhamento por passo de Cavalete. Manter os componentes consumidores usando a mesma interface. | Média |
| `calculos/calculos/memoria_calculo.py` | 1.397 | Extrair os helpers da transposição por lado e por lote. Organizar fitas, químicos e ferramentas em módulos próprios quando forem alterados. Manter a composição da memória no ponto de entrada atual. | Média |
| `calculos/calculos/isolacao_transposicao.py` | 743 | Separar a regra de corte, a consolidação por material e a formatação. Reutilizar a conta de tiras inteiras, excedente e metros no cálculo individual e no consolidado. | Média |
| `calculos/calculos/compilador.py` | 1.314 | Extrair a consolidação de quantidades de fundo, topo e lote. Em outra etapa, separar a preparação dos dados de máquina e orçamento e a composição de resultados por tipo de bobina. Preservar `CompiladorCalculos` e `CompiladorCalculosOrcamento`, usados por Cálculos, Máquinas e Orçamento. | Alta |
| `frontend/src/apps/calculos/ResumoConsolidadoLista.tsx` | 1.011 | Separar a montagem das linhas por aplicação da apresentação do resumo. Reaproveitar a formatação dos cards quando as unidades e a precisão coincidirem. | Média |
| `calculos/calculos/bobina_multiespira.py` e `calculos/calculos/roebel_ondulada.py` | 1.056 e 994 | Manter os motores separados. Verificar equivalência das operações de fitas antes de extrair partes comuns. Reusar os helpers que já tratam rolos, químicos e Armalon. | Alta |

Antes de extrair módulos, confirme a regra de elegibilidade da isolação da transposição no backend e nos cards. O campo `iso_condutores` atende também à isolação entre espiras. A presença de um material nesse campo não define a aplicação. A regra deve usar o tipo da bobina, com transposição disponível exclusivamente em Roebel. Compare os resultados de Roebel simples e dupla, Multiespiras e Cavalete, incluindo a memória de cálculo e o Excel. Faça a correção funcional e as extrações em etapas verificáveis.

### Sequência proposta após a Etapa 1

A Etapa 1 já tem a fórmula de fita crepe e escova rotativa em `calculos/calculos/insumos_corte_condutores.py` (243 linhas) e a apresentação em `InsumosCorteCondutores.tsx` (199 linhas). Use essa separação como referência. As etapas fornecem ordem e navegação. Os módulos de cálculo seguem as regras e os dados de cada operação.

| Ordem | Fronteira | Trabalho proposto |
| --- | --- | --- |
| 1 | Memórias de cálculo | Mantenha `anexar_memorias_calculo` e as importações existentes em `memoria_calculo.py`. Extraia a memória da Etapa 1 e o grupo de memórias de ferramentas simples para `memorias/`. Mova em um passo independente as memórias de transposição por lado e por lote. Reaproveite a formatação e a estrutura de passos, com os valores do resultado como única fonte. |
| 2 | Apresentação da fabricação | Extraia a definição ordenada das 16 etapas e a subaba de ferramentas de `FabricacaoEtapasView.tsx` (610 linhas) para `fabricacao/etapas.ts` e `fabricacao/FerramentasFabricacaoView.tsx`. Use a apresentação comum nas etapas que exibem apenas cards, referências e ferramentas. Preserve o componente próprio da Etapa 1. Em `MaterialCalculationCards.tsx`, separe montagem do modelo, renderização e detalhes de Cavalete em um segundo passo. |
| 3 | Quantitativos simples e operações especializadas | Agrupe regras de ferramentas por peça, como etiquetas e lixas, quando esse fluxo for alterado. Mantenha ajustes manuais e fixações de cura acessíveis pela função existente de `maquinas/prontuario/fabricacao.py`. A fita crepe e a escova permanecem juntas por pertencerem à Etapa 1. Preserve módulos próprios para `isolacao_transposicao.py`, `armalon.py`, `rolos_fita.py` e `quimicos.py`, usados em mais de uma aplicação. Reuse as regras compartilhadas quando houver equivalência de unidades, margem e arredondamento. |
| 4 | Compilador compartilhado | Extraia `_consolidar_fundo_topo` para um módulo de consolidação com entradas explícitas. Preserve a classe, o alias, as chaves de retorno e o método existente enquanto houver consumidores. Em outra entrega, separe a normalização do lote e os fluxos Roebel e Multiespiras. |

As fórmulas da Etapa 1 foram verificadas pelos testes de integração da API e de exportação. Há dois ajustes localizados que podem ser tratados em um commit funcional próprio. O indicador de itens calculados conta itens indisponíveis da Etapa 1. A memória da escova repete o padrão de 300 condutores em um fallback embora a capacidade já venha do módulo de cálculo.

A cada extração, compare API, memória e Excel para Roebel simples e dupla, Multiespiras convencional e Cavalete com vários passos. Inclua lote simulado, lado zerado, itens indisponíveis e retorno ao padrão. Verifique Prontuário e Orçamento ao tocar no compilador. Rode `manage.py test calculos maquinas orcamento --noinput` com SQLite temporário, `manage.py check`, typecheck e build conforme os arquivos envolvidos. Revise `instrucoes/calculos.md` uma única vez ao fechar o conjunto implementado.

## Prioridade 2 — Orçamento, Máquinas e Fotos

| App | Arquivo | Linhas | Divisão proposta |
| --- | --- | ---: | --- |
| Orçamento | `orcamento/editor_service.py` | 1.281 | Separar carregamento e serialização do editor, importação de máquina, persistência e simulação em memória. Reusar as validações e a leitura de campos que sejam iguais ao salvar e simular. |
| Orçamento | `orcamento/escopo.py` | 793 | Isolar as definições do catálogo e dos presets das funções que resolvem o escopo. Manter os identificadores e a fonte comum de dados do editor e dos cálculos. |
| Orçamento | `orcamento/custos.py` | 1.015 | Separar a composição das linhas por tipo de consumo do fechamento de custos. Preservar quantidades, unidades, cotações e escopo. |
| Orçamento | `frontend/src/apps/orcamento/OrcamentosApp.tsx` e `orcamento/templates/orcamento/partials/detalhe_orcamento.html` | 910 e 745 | Separar o painel de detalhes da listagem. Decompor o template por seções mantendo o contrato com o painel. |
| Máquinas | `maquinas/prontuario/serializacao.py` | 966 | Extrair serializadores por aba. Começar por Geométricos e Construtivos. Reutilizar a serialização de campos e preservar o formato consumido pelo React e pela edição de seções. |
| Máquinas | `frontend/src/apps/maquinas/prontuario/components/EditarSecaoModal.tsx` | 622 | Separar editores especializados do formulário comum, reaproveitando os componentes já existentes no prontuário. |
| Fotos | `frontend/src/apps/fotos/components/FotoEditorImagem.tsx` | 806 | Separar a geometria de recorte e os gestos do carregamento de prévia, da interface e do salvamento. |
| Fotos | `frontend/src/apps/fotos/components/UploadFotosModal.tsx` e `frontend/src/apps/fotos/hooks/useLightboxPaginado.ts` | 704 e 690 | Separar a fila e o envio da interface do modal. No visualizador, isolar funções de índice, cache e paginação se a próxima mudança alcançar essa lógica. |
| Fotos | `fotos/services/storage_service.py` | 683 | Separar resolução de caminhos e armazenamento, sincronização e operações de backup e restauração. Preservar a sequência de gravação, a compensação de falhas e os contratos do serviço. |

A divisão anterior de Máquinas já deixou `maquinas/views.py`, `maquinas/forms.py` e `maquinas/prontuario_service.py` com responsabilidades de fachada. Em Cálculos, a extração de seções também reduziu `CalculosApp.tsx` para 501 linhas. Os próximos trabalhos devem partir dos módulos em que a complexidade ficou concentrada.

## Prioridade 3 — PCP, Cadastros e telas extensas

| App | Arquivo | Linhas | Divisão proposta |
| --- | --- | ---: | --- |
| PCP | `pcp/services/pcp_service.py` | 1.253 | Separar programação, transições de execução, funcionários e recursos e montagem do painel. Manter as permissões e os limites das transações. Revisar `CarteiraProcessosView.tsx` quando houver alteração da carteira. |
| Cadastros | `cadastros/admin.py` | 1.049 | Agrupar registros e recursos de importação e exportação por domínio. Preservar o carregamento e o registro de cada modelo no Django Admin. |
| Cadastros | `cadastros/models.py` | 1.379 | Separar máquinas e bobinagem, usinas, OS, clientes e fornecedores e perfis. Fazer depois do Admin, preservando `cadastros.models`, os nomes do ORM e as migrações já existentes. |
| Usinas | `frontend/src/apps/usinas/UsinaDrawer.tsx` e `frontend/src/apps/usinas/UsinasApp.tsx` | 1.045 e 1.038 | No painel lateral, separar dados da usina, unidades geradoras e máquinas vinculadas. Na listagem, separar filtros, indicadores e resultados. |
| Listagem | `frontend/src/apps/listagem/ListagemApp.tsx` | 1.041 | Separar filtros e ordenação, indicadores, resultados e ações. |
| Ensaios | `frontend/src/apps/ensaios/EnsaiosApp.tsx` | 815 | Separar contagens por filtro, indicadores, tabela e diálogos. |
| Operação | `operacao/templates/operacao/partials/script_escopo_os.html` | 903 | Mover o JavaScript para módulos estáticos e manter no template os dados da página. Verificar o comportamento em Nova OS e no painel de uma OS existente. |
| Componentes compartilhados | `frontend/src/components/QuickAddCadastrosModals.tsx` | 622 | Extrair os modais de cliente e de instalação quando forem alterados. Preservar as importações usadas por Máquinas e Usinas. |

Ao trabalhar nas listagens, reutilize o `CountFilterDropdown` nos filtros em que o comportamento corresponda. Mantenha no próprio app as regras de filtragem, contagem e ações de cada página.

## Fora da fila ativa

- **Organizador e Materiais.** Mantidos fora da fila conforme a decisão anterior. Para consulta futura, os pontos identificados foram `organizador/views/estrutura.py` e `organizador/services/gerenciar_documento_service.py`, com divisão possível entre leitura e gravação da cascata e entre consolidação de materiais e montagem da tela, respectivamente. Em Materiais, `materiais/forms.py` permite organizar formulários técnicos por domínio e separar preços de fornecedores.
- **Portal e Sistema.** Prioridade baixa para refatoração motivada por tamanho.

## Execução de cada etapa

Use as regras de [AGENTS.md](AGENTS.md). Escolha um fluxo coerente, preserve o ponto de entrada e valide o comportamento antes e depois. Ao concluir o conjunto, revise uma única vez a documentação em `instrucoes/` de cada app alterado.
