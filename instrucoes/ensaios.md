# App Ensaios

## Navegação pela Central de Projetos

A listagem recebe a OS explícita e filtra os registros no servidor. Em Todos os projetos, a listagem continua abrangente. Detalhe, edição e exclusão validam a OS recebida. Ao criar pelo projeto, o formulário fixa a OS e apresenta somente máquinas vinculadas. `ensaios/navegacao.py` define os links e o retorno contextual.

## Escopo

App Django com listagem React para consultar, filtrar e acompanhar ensaios e testes técnicos de máquinas e geradores (Hipot, Surge Test, Bump Test, Loop Test), incluindo resultados e acesso a laudos em PDF. As telas de criação, detalhe e edição continuam servidas pelas views Django do app.

## Rotas

Prefixo global: `/ensaios/`.

- Raiz (`""`): listagem React (`EnsaioListView`, nome `ensaios:lista`).
- `novo/`: cadastro de ensaio (`EnsaioCreateView`, nome `ensaios:novo`).
- `<id>/detalhe/`, `<id>/editar/`, `<id>/excluir/`: visualização, edição e exclusão de ensaio.
- `api/carregar-dados-maquina/`: consulta auxiliar de dados da máquina para preenchimento do formulário.

## Ponto de entrada e componentes

- **frontend/src/entries/ensaios.tsx:** lê `#ensaios-initial-data` e monta `EnsaiosApp` em `#react-ensaios-root`.
- **frontend/src/apps/ensaios/EnsaiosApp.tsx:** coordena KPIs, filtros com contagens cruzadas (`CountFilterDropdown`), período por data, ordenação, tabela e confirmação de exclusão com CSRF.
- **frontend/vite.config.ts:** registra a entrada `ensaios` e gera `static/react/ensaios.js`.

## Cabeçalho e ordenação compartilhados

- `EnsaiosApp.tsx` utiliza `frontend/src/components/CabecalhoListagem.tsx` (variante `cyan`, largura `padrao` / `max-w-7xl`, link **Voltar ao Portal** via `initialData.urls.portal_home` e ação principal **Novo Ensaio** como link para `initialData.urls.novo_ensaio`).
- Utiliza `frontend/src/utils/useOrdenacaoTabela.ts` e `frontend/src/components/ColunaOrdenavel.tsx` (mantendo **Laudo** e **Ações** estáticas).
- **Ordenação inicial e política de direção:** inicia por data decrescente (`data_sort`, `desc`); ao ordenar outra coluna e retornar para `data_sort`, reinicia automaticamente em `desc` (demais colunas iniciam em `asc`).
- **Responsabilidades mantidas na tela:** comparador pt-BR, filtragem cruzada por máquina/tipo/responsável/resultado/período, KPIs de aprovação/alertas/laudos, atalho `/` e modal de exclusão.
