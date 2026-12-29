# App Listagem

## Escopo
Tela React para consultar e navegar pelas Ordens de Serviço cadastradas em cadastros.OrdemServico. A view prepara os dados no servidor; busca, filtros, ordenação, KPIs e alternância de visualização são processados no navegador.

O app não é dono do cadastro nem da exclusão da OS: a exclusão é enviada ao endpoint do app operacao.

## Fluxo principal
1. listagem.views.home consulta as OS com relações de cliente, máquinas e usinas carregadas e monta o payload inicial.
2. O template coloca esse payload em listagem-initial-data e carrega static/react/listagem.js.
3. ListagemApp filtra e ordena a lista recebida, exibe tabela ou cartões e encaminha o usuário à tela de Operação ou ao prontuário da máquina.
4. Para excluir, a interface pede confirmação e envia POST com CSRF para delete_url (operacao:deletar_os); depois remove o item da lista local.

## Funcionalidades visíveis
- Busca por número/nome da OS, cliente, série de máquina, serviço, componentes, usina e localização.
- Filtros por cliente e tipo de serviço; ordenação de colunas.
- Visualização em tabela ou cartões, indicadores calculados sobre o resultado filtrado e lista expansível dos serviços.
- Atalhos de teclado: / foca a busca e Esc fecha dropdown/modal.
- Acesso à OS em Operação e ao prontuário da máquina; exclusão com confirmação e aviso de resultado.

## Arquivos e responsabilidades

### Django
- **listagem/__init__.py:** inicialização do pacote.
- **listagem/apps.py:** configuração do app Django.
- **listagem/admin.py:** scaffold administrativo; não há modelos próprios registrados.
- **listagem/models.py:** sem modelos próprios; a lista usa cadastros.OrdemServico.
- **listagem/tests.py:** scaffold sem testes específicos no estado atual.
- **listagem/urls.py:** registra a rota raiz do app.
- **listagem/views.py:** consulta OS, calcula/serializa campos para a interface, gera URLs de Operação/Máquinas, adiciona CSRF e renderiza o template.
- **listagem/templates/listagem/home.html:** shell HTML; define o root React, injeta JSON e carrega CSS e listagem.js.
- **listagem/migrations/__init__.py:** pacote de migrações; não há migrações próprias adicionais.

### React
- **frontend/src/entries/listagem.tsx:** lê o JSON inicial e monta o React em #react-listagem-root.
- **frontend/src/apps/listagem/ListagemApp.tsx:** estado e interface da listagem, busca, filtros, ordenação, KPIs, visualizações e exclusão.
- **frontend/src/apps/listagem/types.ts:** contratos dos itens de OS, payload inicial e URLs recebidas do Django.
- **frontend/vite.config.ts:** inclui a entrada listagem e gera static/react/listagem.js; configuração compartilhada.

## Integrações
- Consulta e campos de OS vêm de cadastros; abrir uma OS usa operacao:home, criar OS encaminha a Operação e prontuário usa maquinas:home.
- O endpoint de exclusão é operacao:deletar_os; alterações no formato delete_url ou no método/CSRF devem acompanhar essa integração.
- A tela recebe todos os itens no payload inicial e mantém filtros no cliente; não há API própria de busca/paginação neste app.

## Cabeçalho e ordenação compartilhados
- `ListagemApp.tsx` utiliza os componentes compartilhados `frontend/src/components/CabecalhoListagem.tsx` (variante `blue`, largura `padrao`, link **Voltar ao Portal** a partir de `initialData.urls.portal_home` e ação principal **Nova OS** como link), `frontend/src/components/ColunaOrdenavel.tsx` (com `aria-sort` apenas na coluna ativa) e `frontend/src/utils/useOrdenacaoTabela.ts`.
- **Ordenação inicial:** número da OS crescente (`numero`, `asc`); demais colunas também iniciam em `asc` ao serem selecionadas.
- **Responsabilidades mantidas na tela:** comparadores locais em pt-BR (com tratamento de nulos e ordenação numérica natural), busca, filtros por cliente/tipo, KPIs dinâmicos, alternância tabela/cards, dropdown de serviços e confirmação de exclusão.

