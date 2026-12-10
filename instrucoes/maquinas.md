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
- **maquinas/forms.py** e **maquinas/forms_modules/:** `forms.py` atua como fachada reexportando os ModelForms separados por domínio em `forms_modules/` (`maquina.py`: `DadosMaquinaForm` e `NovaMaquinaForm`; `estator.py`: `DadosEstatorForm`; `geometricos.py`: `DadosGeometricosForm`; `perifericos.py`: `DadosPerifericosForm`; `construtivos.py`: `DadosBobinaForm`; `ensaios.py`: `DadosEnsaiosForm`; `bobinagem.py`: `MateriaisBobinagemRoebelForm`, que filtra os 9 campos técnicos de `Isolacao` e `Fita` por finalidade via `materiais.services.finalidades_service`, preserva valor salvo inativo compatível na edição e registra valores salvos incompatíveis em `selecoes_legadas_incompativeis`, rejeitando-os no POST).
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
- Em Multiespiras, `isolacao_panqueca` é a aplicação preliminar (uma camada, sobreposição inicial de 50%, sem representação no desenho), `isolacao_condutores` é a fita nas interfaces entre espiras e `isolacao_principal` é o envelope externo. Armalon/antiaderente permanece independente. Em Roebel, `isolacao_condutores` é a fita da transposição; `isolacao_entre_colunas` separa colunas quando selecionada e suportada, sem consumo ou custo automático inventado.
- Roebel simples conserva a geometria anterior. Roebel dupla move um par do corpo central para as extremidades, mantém o total de condutores e acrescenta à altura reta uma altura isolada de condutor mais duas espessuras da fita de transposição. Topo e fundo conservam configurações próprias quando não estão sincronizados.
- `calculos/calculos/visualizacao_bobinagem.py` cria o DTO a partir dos resultados calculados; `frontend/src/components/BobinagemSecaoSvg.tsx` desenha a seção compartilhada com cantos de raio físico 0,25 mm e modal ampliado. `frontend/src/components/bobinagemDxf.ts` exporta cada seção como DXF R12 sem texto ou cotas, com contornos coloridos na camada 0. `BobinagemView.tsx` mostra a prévia e sua validade; o React não recalcula dimensões físicas.
- `maquinas/tests.py` cobre persistência/reabertura, sincronização, rejeição de Cavalete e campos por família; `calculos/tests.py` cobre regras de cálculo e distribuição SVG.

## Atualização destas instruções

Quando uma alteração envolver vários arquivos deste app, atualize esta documentação uma única vez ao concluir o conjunto, reunindo as responsabilidades alteradas. Não gere uma atualização documental para cada arquivo.
