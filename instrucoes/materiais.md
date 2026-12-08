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
- **eletricos.py:** Condutor, Isolacao, Fita, Termorretratil, ResinaVerniz, ComponenteMistura, MaterialSolda, CordaoPavio, Calco, Cunha, SensorTemperatura e MaterialAuxiliar.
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
- **materiais/models/eletricos.py:** modelos e campos técnicos dos materiais elétricos e consumíveis.
- **materiais/models/mecanicos.py:** modelos e campos técnicos de peças/estruturais mecânicos.
- **materiais/models/configuracoes.py:** tabelas configuráveis consumidas pelos formulários, códigos e leitores.
- **materiais/forms.py:** widget/campo de múltiplas finalidades, formulários por tipo de material, formsets de preços e componentes de mistura.
- **materiais/admin.py:** listas, filtros, formulários e inlines do Django Admin para materiais e configurações.
- **materiais/urls.py:** declara as rotas; **materiais/views/__init__.py** reexporta as views separadas por responsabilidade.
- **materiais/views/catalogo.py:** shell do catálogo, serialização JSON, ações em lote e criação rápida de liga, bitola, opção técnica e norma.
- **materiais/views/configuracoes.py:** serialização e operações de leitura/criação/edição/ativação/exclusão das configurações.
- **materiais/views/crud.py:** criação, edição e exclusão tradicionais, individuais e em lote.
- **materiais/views/painel.py:** HTML parcial do drawer; carrega/salva formulários, cotações e componentes de misturas em transação.
- **materiais/services/catalogo_service.py:** monta o catálogo serializado, executa ações em lote e recupera valores pré-preenchidos.
- **materiais/services/config_service.py:** leitura/cache de configurações técnicas (densidades, normas, bitolas, regras e opções); signals limpam o cache quando a configuração muda.
- **materiais/services/resumo_service.py:** formata o resumo técnico e os campos de especificação do drawer.
- **materiais/services/cadastro_rapido_service.py:** valida e cria material estrutural/fixador/transmissão via payload JSON.
- **materiais/migrations/:** histórico 0001–0023 do esquema; inclui criação/expansão de materiais e tabelas de configuração, dados iniciais de opções/bitolas e migração de preços para cotações por fornecedor. Não reescreva migrações aplicadas.
- **materiais/tests.py:** scaffold sem testes específicos no estado atual.

### Templates, scripts e React

- **materiais/templates/materiais/lista.html:** shell do catálogo; injeta JSON e carrega static/react/materiais.js e o widget de múltiplas finalidades.
- **materiais/templates/materiais/partials/detalhe_material.html:** conteúdo HTML do drawer.
- **materiais/templates/materiais/material_form.html** e **material_confirm_delete.html:** telas CRUD tradicionais.
- **materiais/templates/materiais/widgets/multi_finalidades.html** e **materiais/static/materiais/js/multi_finalidades.js:** marcação e comportamento do campo de múltiplas finalidades.
- **frontend/src/entries/materiais.tsx:** monta MateriaisApp com o payload inicial.
- **frontend/src/apps/materiais/MateriaisApp.tsx:** catálogo, filtros, paginação, seleção/ações em lote, drawer e modais de criação rápida.
- **frontend/src/apps/materiais/ConfiguracoesMateriaisModal.tsx:** interface para gerenciar tabelas de configuração do catálogo.
- **frontend/src/apps/materiais/mecanicaDrawer.ts:** comportamento dos campos dinâmicos do drawer mecânico, bitolas, cálculos de medidas exibidas e seletores encadeados.
- **frontend/src/apps/materiais/types.ts:** tipos dos materiais, fornecedores, filtros, URLs e payload.
- **frontend/vite.config.ts:** registra a entrada materiais e gera static/react/materiais.js; configuração compartilhada.

## Integrações

- Usa cadastros.Fornecedor e cadastros.UnidadeMedida para fornecedores e unidades comerciais.
- Materiais tipados são consumidos por Máquinas, Cálculos, Organizador e Orçamento. Preserve tipo, IDs, campos técnicos e serialização compatíveis com esses leitores.

