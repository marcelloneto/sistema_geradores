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
- **maquinas/forms.py:** ModelForms para máquina, estator, geometria, periféricos, construtivos, ensaios e materiais de bobinagem; organiza os campos técnicos por grupos e valida entradas.
- **maquinas/views.py:** lista/serializa máquinas, cria cliente/usina/máquina, renderiza prontuário e OS, recebe gravações JSON, calcula/serializa materiais e trata navegação/exclusão.
- **maquinas/prontuario_service.py:** constrói o payload de abas e campos do prontuário a partir dos formulários; valida/grava as seções e cabos; aplica overrides em memória, chama CompiladorCalculos e extrai métricas por campo/posição.
- **maquinas/tests.py:** cobre a renderização das páginas, campos por tipo de bobina, escolha de proteção, modo compartilhado de topo/fundo e cálculo de bobinagem.

### Templates e React

- **maquinas/templates/maquinas/lista.html:** shell ativo do catálogo React.
- **maquinas/templates/maquinas/prontuario_react.html:** shell ativo do prontuário React.
- **maquinas/templates/maquinas/lista_os.html:** página Django das OS vinculadas à máquina.
- **maquinas/templates/maquinas/base.html, home.html, estator.html, geometricos.html, perifericos.html, construtivos.html, ensaios.html e bobinagem_roebel.html:** templates anteriores presentes; as views atuais renderizam o shell React para o prontuário. Confirme referências antes de alterar/remover.
- **frontend/src/entries/maquinas.tsx:** lê JSON inicial e monta MaquinasApp.
- **frontend/src/apps/maquinas/MaquinasApp.tsx:** catálogo, filtros, cadastro, chamadas de API e exclusão.
- **frontend/src/apps/maquinas/types.ts:** opções, item de máquina e contrato de dados inicial do catálogo.
- **frontend/src/entries/maquina_prontuario.tsx:** monta o app de prontuário.
- **frontend/src/apps/maquinas/prontuario/MaquinaProntuarioApp.tsx:** renderiza abas/seções, edita campos e cabos, salva alterações e solicita/recalcula a prévia de bobinagem.
- **frontend/src/apps/maquinas/prontuario/types.ts:** contratos de campo, seção, abas, cabos, posições e resultados de bobinagem.
- **frontend/vite.config.ts:** registra as entradas maquinas e maquina_prontuario e gera seus bundles em static/react/.

## Integrações

- Cadastros é a fonte dos registros e relações; Materiais fornece materiais tipados.
- CompiladorCalculos é compartilhado com Cálculos e Orçamento. Preserve a estrutura que o serviço de prontuário espera ao extrair métricas.
- Ao criar máquina, a view inicializa os blocos técnicos vazios para que o prontuário possa ser aberto imediatamente.

