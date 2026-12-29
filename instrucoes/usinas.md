# App Usinas

## Escopo

App para consultar e manter cadastros de usinas/instala��es e unidades geradoras, incluindo localiza��o, operadora, capacidade e v�nculos com m�quinas.

Os modelos persistidos n�o est�o neste app: **Usinas**, **UnidadeGeradora** e **Cliente** pertencem a **cadastros**. Usinas fornece telas, formul�rios, serializa��o e endpoints.

## Funcionalidades principais

- Lista, busca e filtra usinas por dados cadastrais.
- Exibe quantidades de unidades geradoras e m�quinas vinculadas.
- Cria, visualiza e edita usinas em interface React com painel lateral.
- Cria clientes durante o cadastro.
- Consulta unidades geradoras e m�quinas relacionadas.
- Adiciona e remove unidades geradoras.
- Mant�m rotas de painel HTML para opera��es legadas.

## Rotas

Prefixo global: /usinas/.

- Raiz: cat�logo React.
- api/nova/, api/<id>/ e api/<id>/editar/: cria��o, detalhe e edi��o de usina.
- api/clientes/novo/: cadastro de cliente no fluxo de usinas.
- api/<id>/unidades/nova/ e api/<id>/unidades/<ug_id>/remover/: gest�o de unidades geradoras.
- novo/painel/, <id>/painel/ e rotas de unidade no painel: compatibilidade com formul�rios HTML legados.

## Arquivos e responsabilidades

### Django

- **usinas/models.py**: scaffold sem modelos pr�prios; os modelos de neg�cio est�o em **cadastros.models**.
- **usinas/forms.py**: ModelForms de Usina e UnidadeGeradora; aplica classes de formul�rio e normaliza estado para mai�sculas.
- **usinas/views.py**: lista e endpoints JSON/HTML; prepara filtros, op��es, URLs e CSRF; serializa usinas, unidades e m�quinas; valida payloads e executa opera��es.
- **usinas/urls.py**: APIs JSON e rotas HTML legadas.
- **usinas/templates/usinas/lista.html**: shell React com dados iniciais e bundles est�ticos.
- **usinas/templates/usinas/partials/detalhe_usina.html**: detalhe usado pelo fluxo legado.
- **usinas/admin.py**: scaffold sem registro de modelos pr�prios.
- **usinas/apps.py**: configura��o do app.
- **usinas/migrations/**: sem migra��es pr�prias no estado atual.
- **usinas/tests.py**: scaffold sem casos espec�ficos no estado atual.

### React

- **frontend/src/entries/usinas.tsx**: l� o JSON inicial e monta UsinasApp.
- **frontend/src/apps/usinas/UsinasApp.tsx**: cat�logo, filtros, pagina��o, chamadas �s APIs, notifica��es e coordena��o do drawer.
- **frontend/src/apps/usinas/UsinaDrawer.tsx**: visualiza��o/cria��o/edi��o de usina e gest�o de unidades geradoras/clientes.
- **frontend/src/apps/usinas/types.ts**: contratos de lista, detalhe, unidades, m�quinas, op��es e erros.
- **frontend/src/components/QuickAddCadastrosModals.tsx**: modal compartilhado de cadastro r�pido de cliente.

## Integra��es e cuidados

- **Cadastros** � a fonte de verdade dos registros e relacionamentos; altera��es de campos persistentes devem ser feitas e migradas l�.
- Listagem de m�quinas e detalhes de unidades dependem das rela��es de Cadastros e da serializa��o em **usinas/views.py**.
- Ao mudar campos ou endpoints, alinhe formul�rio, view/serializador, tipos React, drawer e testes de Cadastros.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos e responsabilidades afetadas.


## Cabeçalho e ordenação compartilhados
- `UsinasApp.tsx` utiliza `frontend/src/components/CabecalhoListagem.tsx` (variante `teal`, largura `larga` / `max-w-[1440px]`, link **Voltar ao Portal** via `initialData.urls.portal_home` e ação principal **Nova Instalação** abrindo o painel lateral `UsinaDrawer`), `frontend/src/components/ColunaOrdenavel.tsx` e `frontend/src/utils/useOrdenacaoTabela.ts`.
- **Ordenação inicial:** nome crescente (`nome`, `asc`); demais colunas iniciam em `asc` ao serem selecionadas.
- **Responsabilidades mantidas na tela:** resolução da coluna `unidades` (`n_maquinas ?? total_ugs_cadastradas`), comparadores pt-BR com nulos ao final, sidebar por tipo, filtro de UF com contagens, paginação, KPIs e operações do drawer.
