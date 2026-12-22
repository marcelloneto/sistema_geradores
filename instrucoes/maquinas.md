# App Máquinas

## Escopo

App Django para listar máquinas, criar registros e editar o prontuário técnico. Os dados persistentes pertencem aos modelos de cadastros (Maquina, DadosEstator, DadosPerifericos, DadosGeometricosMaquina, DadosConstrutivosBobina, ResIsolamento e MateriaisBobinagemRoebel); este app fornece telas, formulários, APIs e serialização.

Há duas interfaces React: catálogo de máquinas e prontuário. A lista de OS vinculadas a uma máquina continua em template Django.

## Funcionalidades principais

- Busca, filtros, ordenação, tabela/cartões e cadastro/exclusão de máquinas.
- Criação rápida de cliente e usina no fluxo de cadastro da máquina.
- Prontuário com abas de dados gerais, estator, periféricos, geometria, construtivos, ensaios e bobinagem.
- Edição por seção; cabos periféricos dinâmicos para barra-terminal e cabo fora da carcaça.
- Cálculo de bobinagem em memória, com prévia de materiais/quantidades e atualização por posição.
- Acesso às OS da máquina e redirecionamento ao app Cálculos.

## Rotas

Prefixo global: /maquinas/.

- Raiz: lista React; nova/ e api/nova/ criam máquinas (a API é usada pelo catálogo).
- api/clientes/novo/ e api/usinas/nova/: cadastros rápidos.
- <id>/: prontuário; <id>/os/: OS vinculadas.
- <id>/estator/, geometricos/, perifericos/, construtivos/, ensaios/ e bobinagem-roebel/: carregam o prontuário com a aba correspondente ativa.
- <id>/api/prontuario/salvar/ e <id>/api/bobinagem/calcular/: gravação por seção e prévia de bobinagem.
- <id>/api/listagem-materiais/: retorna materiais selecionados com quantidades calculadas positivas.
- <id>/ir-calculos/, <id>/deletar/ e usinas/<id>/unidades/: navegação, exclusão e consulta de unidades geradoras.

## Arquivos e responsabilidades

### Django

- **maquinas/__init__.py** e **maquinas/apps.py:** pacote e configuração do app.
- **maquinas/models.py** e **maquinas/admin.py:** scaffolds vazios; os modelos principais e sua administração estão em cadastros.
- **maquinas/migrations/__init__.py:** pacote de migrações; não há migrações próprias adicionais.
- **maquinas/urls.py:** registra as páginas e APIs descritas acima.
- **maquinas/forms.py** e **maquinas/forms_modules/:** `forms.py` atua como fachada reexportando os ModelForms separados por domínio em `forms_modules/` (`maquina.py`: `DadosMaquinaForm` e `NovaMaquinaForm`; `estator.py`: `DadosEstatorForm`; `geometricos.py`: `DadosGeometricosForm`; `perifericos.py`: `DadosPerifericosForm`; `construtivos.py`: `DadosBobinaForm`; `ensaios.py`: `DadosEnsaiosForm`; `bobinagem.py`: `MateriaisBobinagemRoebelForm`, que filtra os campos técnicos de `Isolacao` e `Fita` por finalidade via `materiais.services.finalidades_service` considerando a posição/família — em `isolacao_condutores`, Roebel (`topo`/`fundo`) aceita somente `condutores` e Multiespiras (`unica`) aceita somente `entre_espiras` —, preserva valor salvo inativo compatível na edição e registra valores salvos incompatíveis em `selecoes_legadas_incompativeis`, rejeitando-os no POST).
- **maquinas/views.py** e **maquinas/views_modules/:** `views.py` atua como fachada reexportando as views e APIs consumidas por `urls.py`, divididas em `views_modules/` (`catalogo.py`: serialização do catálogo, `MaquinaListView` e `ListaOSView`; `cadastro.py`: criação/exclusão de máquina, inicialização de blocos técnicos, APIs de cliente/usina/unidades e navegação para Cálculos; `prontuario.py`: renderização das abas React do prontuário e APIs `ProntuarioSalvarApiView`/`BobinagemCalcularApiView`; `materiais.py`: `ListagemMateriaisMaquinaApiView`).
- **maquinas/prontuario_service.py** e **maquinas/prontuario/:** `prontuario_service.py` atua como fachada reexportando `serializar_prontuario_completo`, `salvar_secao_prontuario`, `calcular_bobinagem_dinamico`, `_fmt_num` e helpers internos, divididos em `prontuario/` (`comuns.py`: formatação numérica, contexto de bobina e helpers de acesso/cópia; `cabos_perifericos.py`: serialização, validação e persistência de cabos; `bobinagem.py`: overrides em memória, chamada a `CompiladorCalculos` e métricas por lado/posição; `serializacao.py`: campos — incluindo `selecao_legada` —, grupos, abas e payload completo; `persistencia.py`: gravação transacional por seção, validações e sincronizações).
- **maquinas/tests.py:** cobre a renderização das páginas, campos por tipo de bobina, escolha de proteção, modo compartilhado de topo/fundo, cálculo de bobinagem e filtragem/validação por finalidade no formulário e no prontuário (`FiltroFinalidadeMaquinasTests`).

### Templates e React

- **maquinas/templates/maquinas/lista.html:** shell ativo do catálogo React.
- **maquinas/templates/maquinas/prontuario_react.html:** shell ativo do prontuário React.
- **maquinas/templates/maquinas/lista_os.html:** página Django das OS vinculadas à máquina.
- **maquinas/templates/maquinas/base.html, home.html, estator.html, geometricos.html, perifericos.html, construtivos.html, ensaios.html e bobinagem_roebel.html:** templates anteriores presentes; as views atuais renderizam o shell React para o prontuário. Confirme referências antes de alterar/remover.
- **frontend/src/entries/maquinas.tsx:** lê JSON inicial e monta MaquinasApp.
- **frontend/src/apps/maquinas/MaquinasApp.tsx** e **catalogo/:** `MaquinasApp.tsx` coordena a página do catálogo (cabeçalho, KPIs, atalhos, APIs de criação/exclusão, integração com `QuickAddCadastrosModals` e toast), apoiado por `catalogo/useMaquinasCatalogo.ts` (filtros, contagens cruzadas de clientes, ordenação e KPIs), `catalogo/FiltrosMaquinas.tsx`, `catalogo/ResultadosMaquinas.tsx` (tabela e cartões), `catalogo/NovaMaquinaModal.tsx` e `catalogo/ExcluirMaquinaModal.tsx`.
- **frontend/src/apps/maquinas/types.ts:** opções, item de máquina e contrato de dados inicial do catálogo.
- **frontend/src/entries/maquina_prontuario.tsx:** monta o app de prontuário.
- **frontend/src/apps/maquinas/prontuario/MaquinaProntuarioApp.tsx**, **helpers.ts** e **components/:** `MaquinaProntuarioApp.tsx` coordena o estado das abas, bobinagem por posição, modal de edição, chamadas de API e prévia em tempo real; `helpers.ts` concentra regras puras de divisão de barras topo/fundo, proteção condutiva/semicondutiva, formatação decimal e extração de mapa de bobinagem; `components/` separa `ProntuarioHeader.tsx` (cabeçalho e navegação de abas), `BobinagemView.tsx` (sub-abas por posição, cópia do topo, sinalização de `[Seleção legada incompatível]` + alerta e badges de cálculo), `SecoesProntuarioView.tsx` (visualização por seção, toggle de barras e cabos periféricos) e `EditarSecaoModal.tsx` (edição por seção e cabos dinâmicos).
- **frontend/src/apps/maquinas/prontuario/types.ts:** contratos de campo (incluindo `selecao_legada`), seção, abas, cabos, posições e resultados de bobinagem.
- **frontend/vite.config.ts:** registra as entradas maquinas e maquina_prontuario e gera seus bundles em static/react/.

## Integrações

- Cadastros é a fonte dos registros e relações; Materiais fornece materiais tipados.
- CompiladorCalculos é compartilhado com Cálculos e Orçamento. Preserve a estrutura que o serviço de prontuário espera ao extrair métricas.
- Ao criar máquina, a view inicializa os blocos técnicos vazios para que o prontuário possa ser aberto imediatamente.


## Bobinagem de Multiespiras e Barras Roebel

- `cadastros/models.py` persiste a variante Roebel (`simples`/`dupla`) em `DadosEstator` e, em `MateriaisBobinagemRoebel`, o material opcional entre colunas e os parâmetros de transposição. A migração `cadastros/migrations/0066_dadosestator_tipo_construcao_roebel_and_more.py` é aditiva. Os padrões são 40 mm e `n_transposicao = 2 × número de condutores`; são inicializados quando ausentes e não sobrescrevem edições manuais.
- `maquinas/prontuario/serializacao.py` expõe rótulos e campos conforme a família, mapeando isolação entre espiras para Multiespiras e isolação da transposição para Roebel; os rótulos principal e entre colunas também são explícitos. `bobinagem.py` gera a prévia em memória; `persistencia.py` salva e reabre as seleções; `cadastros/services/bobinagem_sync.py` sincroniza os dados topo/fundo quando o projeto os define como iguais. Cavalete pertence apenas a Multiespiras.
- Em Multiespiras, `isolacao_panqueca` é a aplicação preliminar (uma camada, sobreposição inicial de 50%, sem representação no desenho), `isolacao_condutores` é a fita nas interfaces entre espiras e `isolacao_principal` é o envelope externo. Armalon/antiaderente permanece independente. Em Roebel, `isolacao_condutores` é a fita da transposição e `isolacao_entre_colunas` separa as colunas com quantitativo técnico automático em metros lineares calculado por `calculos/calculos/isolacao_entre_colunas.py`.
- Roebel simples conserva a geometria anterior. Roebel dupla move um par do corpo central para as extremidades, mantém o total de condutores e acrescenta à altura reta uma altura isolada de condutor mais duas espessuras da fita de transposição. Topo e fundo conservam configurações próprias quando não estão sincronizados.
- `calculos/calculos/visualizacao_bobinagem.py` cria o DTO a partir dos resultados calculados; `frontend/src/components/BobinagemSecaoSvg.tsx` desenha a seção compartilhada com cantos de raio físico 0,25 mm e modal ampliado. `frontend/src/components/bobinagemDxf.ts` exporta cada seção como DXF R12 sem texto ou cotas, com contornos coloridos na camada 0. `BobinagemView.tsx` mostra a prévia e sua validade; o React não recalcula dimensões físicas.
- `maquinas/tests.py` cobre persistência/reabertura, sincronização, rejeição de Cavalete e campos por família; `calculos/tests.py` cobre regras de cálculo e distribuição SVG.

## Atualização destas instruções

Quando uma alteração envolver vários arquivos deste app, atualize esta documentação uma única vez ao concluir o conjunto, reunindo as responsabilidades alteradas. Não gere uma atualização documental para cada arquivo.

## Enchimento da ranhura
- `maquinas/prontuario/calcos_ranhura.py` serializa, valida e persiste os registros de calços por máquina. `persistencia.py` trata a relação reversa `calcos_ranhura` fora do mapeamento genérico de campos escalares e salva a lista na mesma transação do prontuário.
- A seção **Calços da Ranhura** do prontuário permite criar/remover registros, escolher fundo/meio/topo e ordenar registros entre calços da mesma posição.
- Em **Geométricos**, `tipo_canal` define uma ou duas pernas. `tipo_calco` define o formato da cunha; os campos genéricos A/B/C recebem rótulos e visibilidade específicos. `calco_d` é o comprimento L.
- `maquinas/prontuario/bobinagem.py` acrescenta ao resultado de cálculo a prévia da ranhura, usando medidas da máquina, a cunha e os calços cadastrados. Na ranhura tipo 1, A é a altura total, B a largura do corpo, C a altura útil, D a altura do ressalto e E a largura da boca; se E estiver vazia/zero, a boca assume B. O canal é desenhado separado da cunha. Bobinas/barras ficam centralizadas na largura e o empilhamento vertical parte do fundo. SVG e DXF usam o mesmo contorno.
- O componente comum `frontend/src/components/EnchimentoRanhuraSvg.tsx` exibe o desenho abaixo da bobina, permite ampliar e baixar DXF sem cotas/textos. O raio de 0,25 mm dos cantos dos condutores vem da geometria de bobinagem existente.
- Regra para futuras alterações: atualize este documento uma vez ao concluir o conjunto de mudanças deste app; alterar vários arquivos do mesmo app não exige revisões repetidas, uma por arquivo.

## Quantitativo de manta antiaderente / Armalon
- `maquinas/prontuario/bobinagem.py` exibe o quantitativo consolidado de rolos calculado pelo compilador; quando o detalhe por lado está ativo, usa o resultado daquele lado. Se houver rendimento, o card mostra bobinas/rolo para Multiespiras ou barras/rolo para Roebel.
- `maquinas/views_modules/materiais.py` usa `consolidado.armalon_rolos_margem` na lista de materiais e pode exibir o rendimento. O cálculo físico permanece em `calculos/calculos/armalon.py`; o prontuário não duplica as fórmulas.
- O cadastro de rolo sem comprimento continua válido: metros são apresentados, contagem de rolos fica zerada e o compilador registra aviso. Não há alteração de modelo ou migração.
- Assim, alterar dez arquivos do mesmo app não gera dez atualizações: gera uma revisão da documentação ao concluir o conjunto.

## Fabricação e ferramentas do prontuário
- A rota /maquinas/<id>/fabricacao/ abre a aba dedicada Fabricação, com sub-abas de materiais e ferramentas. /maquinas/<id>/bobinagem/ funciona como alias compatível e /maquinas/<id>/bobinagem-roebel/ continua ativa; ambas levam à aba Bobinagem, com os materiais remanescentes.
- `maquinas/prontuario/fabricacao.py` define as 16 etapas, campos de cada etapa, validação das fixações e os helpers `calcular_fixacoes_cura_condutores_roebel` e `calcular_ferramentas_automaticas`. Na Etapa 4 (**Cura dos condutores**) de barras Roebel, calcula automaticamente **Barra roscada 1"** (`6` peças por lote) e **Porca 1"** (`96` peças por lote) em lotes inteiros de 50 barras (`teto(total de barras ÷ 50)`), sem margem de segurança e com ajuste manual opcional pelos campos `cura_cond_barra_roscada_qtd` e `cura_cond_porca_qtd`. Use `protecao_forma_sem_adesivo` para o Armalon sem adesivo; esse é o nome técnico canônico.
- `FerramentasFabricacao` armazena quantidades e ajustes; `FixacaoCuraIsolacao` guarda tamanhos individuais de barras roscadas e porcas. A Etapa 2 apresenta isolamento entre espiras em Multiespiras e transposição/entre colunas em Roebel, incluindo os parâmetros de transposição.
- `FabricacaoView.tsx` apresenta as etapas e posições topo/fundo; `FixacaoCuraEditor.tsx` edita a lista de fixações. A prévia segue sendo calculada pelo compilador, sem duplicar fórmulas no React.
- Migrações aditivas: `cadastros` 0068 e 0069. Gere/valide migrações, mas não aplique no banco de desenvolvimento sem solicitação explícita.
- `EditarSecaoModal.tsx` exibe explicitamente a opção `— Nenhum (não preencher) —` para seletores opcionais e inclui a opção `[Seleção legada incompatível]` (com alerta explicativo) quando o valor salvo não pertence às opções válidas, permitindo limpar o campo para vazio sem ficar preso ao ID legado.
- Após concluir um conjunto de alterações deste app, atualize este documento uma vez para o conjunto, não uma vez por arquivo.


## Escolha dinâmica de verniz ou fita para supressão de corona
- No modal `frontend/src/apps/maquinas/prontuario/components/EditarSecaoModal.tsx`, na etapa `supressao_corona`, o seletor `protecao_condutiva_tipo` ou `protecao_semicondutiva_tipo` controla o campo exibido: `verniz` mostra somente `verniz_condutivo`/`verniz_semicondutivo`; `fita` mostra somente `fita_condutiva`/`fita_semicondutiva`. Ao trocar ou limpar o seletor, a alternativa oculta é zerada no estado do formulário e não é reenviada como seleção ativa.


## Variacoes de bobina por passo no prontuario
- `DadosEstator.possui_varios_tamanhos_bobina` ativa a lista `BobinaVariacaoEstator` (passo, quantidade e medidas). A migracao aditiva e `cadastros/migrations/0070_dadosestator_possui_varios_tamanhos_bobina_and_more.py`.
- `maquinas/prontuario/variacoes_bobina.py` serializa, valida a soma contra `numero_bobinas` e salva por upsert preservando IDs e medidas. Reordenar ou remover uma variacao nao deve apagar as demais. A primeira sincroniza os campos `croqui_*` legados; passo textual nao e copiado para campo legado numerico.
- Em **Estator > Bobinado**, o Prontuário valida e salva passo e quantidade por tamanho, incluindo a soma de bobinas. Preserva as cotas existentes e aproveita as medidas válidas do croqui legado na primeira variação. Em **Construtivos > Croqui**, valida as cotas conforme o tipo de bobinado. `VariacoesBobinaEditor.tsx` mostra cada erro na variação correspondente.
- O toggle atende Multiespiras, inclusive Cavalete; Roebel nao usa variacoes. Desativar o toggle mantem os registros, mas usa o calculo legado de tamanho unico.
- `tipo_canal` pertence a geometria da maquina: `cheia` = uma perna; `duplo` = duas, padrao tambem em Cavalete e sem alteracao automatica do tipo de bobinado.
- Armalon por tira: Cavalete = parte reta + 250 mm; Roebel = parte reta + cabeceira A + cabeceira B; Multiespira convencional = parte reta + metade de cada cabeceira. Essa regra e independente do comprimento de cobre.
- `maquinas/tests.py` cobre a validacao da soma e a reordenacao/persistencia de duas variacoes Cavalete, preservando IDs e medidas.
- O Estator da Cavalete tem a seção **Passos da Bobina Cavalete**, que concentra o total de bobinas, a escolha de tamanho único ou múltiplos tamanhos e os respectivos passos. Em **Construtivos**, **Medidas da Bobina Cavalete** exibe a parte reta A, o comprimento da cabeceira, o raio e o comprimento da ponta. Para tamanho único, a cabeceira mostra a soma das cotas legadas J e L. O raio é informativo.
- Ao concluir mudancas em multiplos arquivos deste app, revise este documento uma vez para o conjunto.

## Potência nominal, elementos do estator e fechamento de modais

- **Nova Máquina** e **Dados Gerais > Características Nominais** aceitam potência em kVA ou kW. A unidade informada aparece no prontuário e no catálogo. Com kW, o fator de potência válido permite calcular o equivalente em kVA para as somas e a ordenação. Sem fator, a potência continua visível em kW.
- `maquinas/forms_modules/maquina.py` concentra o tratamento da potência usada no cadastro e nas edições parciais do prontuário. `maquinas/prontuario/serializacao.py` monta os campos e a unidade para o React.
- **Estator > Dados do Bobinado > Nº de elementos** aceita um número ou uma lista de inteiros separados por vírgula, como `4, 5`. O backend normaliza a apresentação e aceita campo vazio.
- O cadastro e o modal de edição das seções do prontuário permanecem abertos ao clicar fora. Quando há dados alterados, fechar pelo X, por Cancelar ou por Esc pede confirmação antes de descartar.

## Isolação da transposição e entre colunas no prontuário e listagem de materiais
- `maquinas/prontuario/bobinagem.py` exibe a isolação da transposição somente em barras Roebel (simples e duplas), apresentando **Metros necessários** (até 3 casas decimais) e **Rolos equivalentes** fracionários (até 1 casa decimal, `ROUND_HALF_UP`, sem truncamento para `int`), com aviso de cadastro quando falta `comprimento_rolo_m`. No mesmo ramo Roebel, exibe **Isolação entre colunas** (`campos["isolacao_entre_colunas"]`) sempre em metros lineares (`m`, com e sem margem, além dos comprimentos de corte) a partir de `resultado_iso_entre_colunas` (por lado) ou `consolidado.iso_entre_colunas` (consolidado), sem converter para `kg` nem arredondar rolos.
- `maquinas/views_modules/materiais.py` inclui tanto a isolação da transposição (`consolidado.iso_transposicao`) quanto a isolação entre colunas (`consolidado.iso_entre_colunas`, sempre em `m`, até 3 casas decimais) exclusivamente para Roebel.
- Em Multiespiras convencional e Cavalete, `isolacao_condutores` permanece mapeado exclusivamente para **Isolação entre espiras**, omitindo campos e resultados de transposição e entre colunas. Coberto por `IsolacaoEntreColunasProntuarioTests` em `maquinas/tests.py`.

## Resina de consolidação

O prontuário e a lista de materiais usam `resultado_resina_consolidacao` e os totais `resina_consolidacao_*` do compilador. A seleção do material usa o campo `consolidacao_condutores`.

## Perfis de ranhura no Prontuário
- `maquinas/forms_modules/geometricos.py` define `ROTULOS_RANHURA_POR_TIPO` e `CAMPOS_OCULTOS_RANHURA_POR_TIPO` (fonte de rótulos A–F para o Tipo 1, A–E para o Tipo 2 e ocultação de `ranhura_f` no Tipo 2), reaproveitada em `maquinas/prontuario/serializacao.py` (`field_labels_by_selector`, `hidden_fields_by_selector` e `image_map` apontando os Tipos 1 e 2 para os croquis `operacao/img/ranhura_1.png` e `operacao/img/ranhura_2.png`) e no modal React (`EditarSecaoModal.tsx`, `SecoesProntuarioView.tsx`, `MaquinaProntuarioApp.tsx`, `types.ts`), sem duplicar rótulos em TypeScript e preservando `ranhura_f` no banco ao alternar tipos.
- `maquinas/prontuario/persistencia.py` aplica validação cruzada compartilhada (`validar_salvamento_cotas_ranhura()` para Tipo 1 com F informado e Tipo 2) exclusivamente ao salvar o grupo de ranhura da aba `geometricos`, permitindo cadastro parcial e rejeitando conflitos por campo sem sobrescrever medidas válidas ou bloquear outros grupos.
- A prévia e o download DXF consomem `contorno_ranhura` via `maquinas/prontuario/bobinagem.py`, `EnchimentoRanhuraSvg.tsx` e `bobinagemDxf.ts`. Coberto por `RanhuraTipo1ProntuarioTests` e `RanhuraTipo2ProntuarioTests` em `maquinas/tests.py`.
