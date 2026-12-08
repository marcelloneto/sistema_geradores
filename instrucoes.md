# Prompt de execução — refatorar o app Máquinas

Refatore o app Máquinas para separar arquivos extensos por responsabilidade sem mudar seu comportamento. Faça as alterações no código e atualize instrucoes/maquinas.md uma única vez, ao concluir todo o conjunto.

## 1. Preparação e limites

Antes de editar:

1. Leia instrucoes/maquinas.md e confira o estado real dos arquivos e da árvore do app.
2. Pesquise todos os imports, exports, rotas, testes, templates, consumidores de APIs e referências aos símbolos que serão movidos.
3. Recalcule o tamanho dos arquivos: os números da análise são aproximados e podem estar desatualizados.
4. Preserve alterações do usuário já existentes e ajuste a proposta à estrutura encontrada.
5. Divida apenas quando houver responsabilidades coesas; não crie módulos minúsculos que só reexportem ou repassem props sem benefício.

Escopo permitido:

- Código do app maquinas.
- Testes diretamente relacionados a Máquinas; acrescente testes somente para proteger comportamento afetado pela refatoração.
- Arquivos gerados pelo build, apenas quando forem saídas esperadas.
- Uma atualização final de instrucoes/maquinas.md.
- Outro arquivo fora do app somente se uma busca provar que a compatibilidade depende dele; limite a mudança ao necessário e explique-a.

Não faça:

- Alterações em regras de negócio, cálculos, campos, modelos, banco de dados, migrações, URLs ou formatos de payload.
- Refatorações nos apps Cadastros, Materiais, Cálculos, Orçamento ou em outros consumidores.
- Migração de templates antigos, mudanças de interface ou atualização de estilo que não sejam indispensáveis para a separação.
- Alteração de instrucoes.md, alteracoes_para_realizar.md ou documentação de outros apps.
- Execução de migrate, scripts de carga, limpeza ou atualização em massa do banco de desenvolvimento.

## 2. Arquitetura e contratos a preservar

O app usa modelos de Cadastros; maquinas/models.py e maquinas/admin.py são scaffolds vazios. Não mova nem recrie esses modelos.

As responsabilidades atuais principais são:

- maquinas/views.py: catálogo, criação/exclusão, páginas do prontuário, APIs de cadastro rápido, listagem de materiais, gravação e cálculo de bobinagem.
- maquinas/forms.py: formulários de dados gerais, estator, geometria, periféricos, construtivos, ensaios e materiais de bobinagem.
- maquinas/prontuario_service.py: montagem/serialização do prontuário, validação e gravação de seções/cabos, cálculo e serialização de métricas de bobinagem.
- frontend/src/apps/maquinas/MaquinasApp.tsx: catálogo React, filtros, ordenação, indicadores, cadastro, exclusão e chamadas das APIs.
- frontend/src/apps/maquinas/prontuario/MaquinaProntuarioApp.tsx: abas e edição do prontuário, cabos periféricos, bobinagem, prévia de cálculo e modal de edição.
- frontend/src/apps/maquinas/types.ts e frontend/src/apps/maquinas/prontuario/types.ts: contratos dos payloads React/Django.
- frontend/src/entries/maquinas.tsx e frontend/src/entries/maquina_prontuario.tsx: pontos de montagem React.

Preserve os caminhos públicos e os contratos existentes:

- maquinas/urls.py e todos os nomes de rota, métodos HTTP, permissões, respostas, status e redirecionamentos.
- Classes e nomes importados por maquinas/urls.py através de maquinas.views.
- Imports atuais de maquinas.forms e maquinas.prontuario_service. Os testes importam inclusive _fmt_num; mantenha também esse nome acessível.
- Export MaquinasApp, MaquinaProntuarioApp e todos os tipos usados pelas entradas.
- IDs dos elementos raiz e dos blocos JSON dos templates lista.html e prontuario_react.html.
- Nomes dos bundles maquinas.js e maquina_prontuario.js e uso de react_build_version nos templates.

Não altere os modelos em cadastros, o serviço materiais.services.finalidades_service nem calculos.calculos.compilador.CompiladorCalculos. Eles são dependências de Máquinas.

## 3. Separação do backend

### 3.1. Formulários

Se a separação continuar apropriada após a inspeção, crie maquinas/forms_modules/ com módulos por domínio, por exemplo:

- maquina.py: DadosMaquinaForm e NovaMaquinaForm;
- estator.py: DadosEstatorForm;
- geometricos.py: DadosGeometricosForm;
- perifericos.py: DadosPerifericosForm;
- construtivos.py: DadosBobinaForm;
- ensaios.py: DadosEnsaiosForm;
- bobinagem.py: MateriaisBobinagemRoebelForm.

Mantenha maquinas/forms.py como fachada que reexporta as mesmas classes e símbolos públicos. Não duplique classes. Preserve campos, nomes, widgets, grupos, querysets, validações, mensagens e comportamento de salvamento.

No formulário MateriaisBobinagemRoebelForm, mantenha a filtragem por finalidade, a preservação do material inativo já salvo quando compatível, a marcação de seleção legada incompatível e sua rejeição no POST. Não amplie nem altere as regras de finalidade.

### 3.2. Serviço do prontuário

Se a análise de dependências permitir, crie módulos coesos em maquinas/prontuario/:

- cabos_perifericos.py: serialização, validação e persistência dos registros de cabos;
- serializacao.py: campos, grupos, abas e payload completo do prontuário;
- bobinagem.py: contexto e seções de bobinagem, overrides, chamada ao compilador e métricas por lado/posição;
- persistencia.py: gravação de seção, transação, validação e regras especiais de sincronização.

Mantenha maquinas/prontuario_service.py como fachada/coordenador, reexportando todos os símbolos usados hoje por views, testes ou outros módulos, incluindo serializar_prontuario_completo, salvar_secao_prontuario, calcular_bobinagem_dinamico e _fmt_num. Confirme os consumidores por busca global antes de mover qualquer função.

Organize as dependências em uma direção clara. Evite importações circulares; se duas partes realmente compartilharem helpers, coloque somente esses helpers em um módulo comum pequeno. Preserve atomicidade e ordem dos efeitos de gravação.

Em particular, preserve:

- registro numérico incremental de cabos em barra_terminal e fora_carcaca, inclusive descrição, comprimento e quantidade;
- modo de bobinagem única, compartilhada ou separada entre topo e fundo;
- cópia de campos do topo para o fundo e tratamento de divergências;
- validação de quantidade total de barras par/ímpar e comportamento de condutores;
- resultados de cálculo por topo, fundo ou consolidados;
- regras específicas para multiespiras e barras Roebel;
- quantidades e métricas entregues pelo CompiladorCalculos.

### 3.3. Views e APIs

Se a divisão trouxer separação real, crie maquinas/views_modules/ e agrupe, por exemplo:

- catalogo.py: serialização do catálogo, lista de máquinas e listagem de OS;
- cadastro.py: criação de máquina e APIs de cadastro rápido de cliente/usina, unidades, exclusão e navegação para Cálculos;
- prontuario.py: renderização das páginas/abas do prontuário e APIs de salvar seção/calcular bobinagem;
- materiais.py: ListagemMateriaisMaquinaApiView e a lógica de montagem de seu payload.

Mantenha maquinas/views.py como fachada com as classes e funções que maquinas/urls.py e consumidores atuais importam. Deixe maquinas/urls.py sem mudança se a compatibilidade da fachada for mantida. Não altere a composição do payload de materiais nem a integração com CompiladorCalculos.

Não extraia lógica para um serviço genérico só para reduzir o tamanho do arquivo. A separação deve seguir a responsabilidade técnica e manter permissões, transações e tratamento de erro no mesmo fluxo.

## 4. Separação do frontend React

### 4.1. Catálogo

Mantenha MaquinasApp.tsx como coordenador. Avalie extrair:

- hooks para filtros, contagens, ordenação e KPIs derivados;
- hook ou módulo de ações para criação e exclusão, se a lógica de estado e API ficar mais clara separada;
- componentes do catálogo para filtros, resultados em tabela/cartões, modal de máquina, confirmação de exclusão e toast.

Preserve busca, contagens cruzadas de clientes, filtros, ordenação, modo tabela/cartões, KPIs, atalhos, mensagens e fluxos de API. Mantenha a integração existente de criação rápida de cliente/usina com QuickAddCadastrosModals e o componente compartilhado CountFilterDropdown; não copie esses componentes para dentro do app Máquinas.

### 4.2. Prontuário

Mantenha MaquinaProntuarioApp.tsx como coordenador da tela e extraia blocos que tenham responsabilidade visual ou de estado independente, por exemplo:

- cabeçalho e navegação de abas;
- renderização de campos/seções;
- visualização de bobinagem e seus resultados;
- modal de edição por seção;
- hooks para carregar/editar/salvar dados e para calcular a prévia, se isso reduzir acoplamento sem duplicar estado.

Separe helpers puros de transformação de campos/barras somente se tiverem consumidores ou responsabilidades claras. Evite passar um grande conjunto de props entre componentes artificiais; mantenha juntos estados e efeitos que precisam evoluir sincronizados.

Preserve integralmente o layout e as regras atuais, incluindo:

- abas e subabas por posição;
- campos específicos por tipo de bobina;
- alternância e cópia entre topo/fundo;
- campo virtual de total de barras e sua validação;
- seleção explícita do tipo de proteção;
- apresentação de alertas e cálculos ao lado dos campos dependentes;
- sinalização de valor legado incompatível com [Seleção legada incompatível] e alerta;
- salvamento por seção e atualização da prévia.

Mantenha os tipos de frontend compatíveis com os JSONs atuais. Não renomeie campos do payload como selecao_legada, cable_groups, barras_toggle, bobinagem_positions ou campos de cálculo sem ajustar e provar compatibilidade em todo o fluxo; nesta refatoração, prefira não alterá-los.

## 5. Ordem de execução

1. Faça a busca de consumidores e registre os contratos antes da primeira movimentação.
2. Separe formulários, mantendo maquinas/forms.py como fachada; valide imports e testes relevantes.
3. Separe o serviço do prontuário por dependência/coerência, mantendo maquinas/prontuario_service.py como fachada; valide cada grupo.
4. Extraia views apenas depois de confirmar os imports usados por urls.py; mantenha maquinas/views.py como fachada.
5. Extraia o catálogo React em mudanças incrementais e rode typecheck.
6. Extraia o prontuário React em mudanças incrementais e rode typecheck.
7. Rode a bateria final de verificações e inspecione as saídas de build.
8. Atualize instrucoes/maquinas.md uma única vez no final, consolidando a estrutura definitiva.

Faça as etapas sequencialmente. Não deixe responsabilidades previstas concentradas nos arquivos originais apenas para afirmar que a refatoração foi feita. Não continue para a fase seguinte se uma quebra da fase atual não tiver sido corrigida.

## 6. Verificações

Execute a partir da pasta do projeto que contém manage.py:

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test maquinas calculos orcamento --verbosity=2
    npm --prefix frontend run typecheck
    npm --prefix frontend run build

O teste Django usa banco de teste temporário. Não use --keepdb, não execute migrate e não rode scripts de carga/limpeza/correção no banco de desenvolvimento. A checagem de migrações deve confirmar que nenhuma mudança de esquema foi introduzida.

O build do Vite grava em static/react/ e usa emptyOutDir. Antes do build, confira o estado/diff desses artefatos; depois, mantenha somente os artefatos que o build realmente deve gerar e não apague bundles de outros apps manualmente. Preserve a resolução atual de react_build_version; não troque as versões dos templates por números fixos.

Se algum comando falhar por configuração ou ambiente, investigue o motivo, corrija apenas se estiver dentro do escopo autorizado e informe o resultado real. Não declare verificações bem-sucedidas sem executá-las.

## 7. Documentação e entrega

Ao concluir todo o conjunto, faça uma única atualização de instrucoes/maquinas.md, reunindo nela os módulos novos, responsabilidades, fachadas e contratos que realmente mudaram. Não atualize a documentação a cada arquivo. Registre apenas informação durável de estrutura, responsabilidade, comportamento ou contrato; se a refatoração não alterar esses pontos, preserve o documento.

Não altere instrucoes.md, alteracoes_para_realizar.md nem a documentação de outros apps durante a execução deste prompt.

Na resposta final, informe de forma objetiva:

- arquivos/módulos criados e a responsabilidade de cada grupo;
- fachadas e contratos preservados;
- verificações executadas e seus resultados;
- qualquer parte não concluída e o motivo.

Não misture melhorias funcionais com a refatoração. Se a inspeção revelar uma correção de comportamento necessária, documente como pendência separada em vez de incluí-la.