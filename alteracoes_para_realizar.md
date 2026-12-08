# Levantamento de arquivos extensos e oportunidades de refatoração

## Escopo da análise

Foram examinados os 12 apps Django e os módulos React em frontend/src/apps. A contagem considerou arquivos de produção .py, .ts, .tsx, .js e .html; excluiu testes, migrações, arquivos estáticos, dependências e artefatos de build. Como referência, arquivos acima de 600 linhas foram marcados para revisão e arquivos acima de 900 linhas foram considerados prioridade alta. As contagens são aproximadas e representam o estado do repositório no momento da análise.

Esta é uma avaliação de manutenção. Não implica que todos os arquivos devam ser divididos: a divisão deve acompanhar responsabilidades independentes e preservar contratos existentes.

Por orientação do usuário, Organizador e Materiais foram removidos da fila ativa de refatoração. A lista atual começa por Máquinas; as análises anteriores desses apps permanecem apenas como registro histórico.

## Prioridade alta

### Máquinas

Há 5 arquivos acima de 600 linhas, 3 acima de 900.

- frontend/src/apps/maquinas/prontuario/MaquinaProntuarioApp.tsx — ~1.459: separar navegação, edição de seções, bobinagem, cálculos auxiliares e cabos periféricos.
- maquinas/prontuario_service.py — ~1.397: separar serialização/persistência, cabos periféricos e cálculos de bobinagem, preservando a fachada de importação.
- frontend/src/apps/maquinas/MaquinasApp.tsx — ~1.308: separar filtros, tabela/cards e modais.
- maquinas/views.py (~761) e maquinas/forms.py (~752) também merecem revisão por domínio.

### Cadastros

- cadastros/models.py — ~1.217: separar modelos por domínio, como clientes/fornecedores, usinas, OS, máquinas e perfis. Manter cadastros.models como fachada de importação para evitar quebrar referências.
- cadastros/admin.py — ~945: separar recursos e registros administrativos por domínio.

## Prioridade média

### PCP

- pcp/services/pcp_service.py — ~1.253: separar funcionários/recursos, programação, transições de execução e montagem de contexto.
- frontend/src/apps/pcp/components/CarteiraProcessosView.tsx — ~633 e frontend/src/apps/pcp/PcpApp.tsx — ~566: considerar separação de filtros, tabela e ações.

### Cálculos

- frontend/src/apps/calculos/CalculosApp.tsx — ~1.650: dividir em resumo, condutor/geometria, isolamento/proteção e resinas/solda.
- calculos/calculos/bobina_multiespira.py (~836), roebel_ondulada.py (~822) e compilador.py (~733): avaliar extração de helpers matemáticos realmente compartilhados. Os dois algoritmos de bobina representam domínios de cálculo próprios e devem permanecer coesos até haver uma divisão funcional clara.

### Usinas

- frontend/src/apps/usinas/UsinaDrawer.tsx — ~1.045: separar dados gerais, unidades geradoras e máquinas vinculadas.
- frontend/src/apps/usinas/UsinasApp.tsx — ~1.038: separar filtros, indicadores e tabela/cards.

### Listagem

- frontend/src/apps/listagem/ListagemApp.tsx — ~1.041: separar filtros/ordenação, indicadores, resultados em tabela/cards e diálogos/ações.

### Operação

- operacao/templates/operacao/partials/script_escopo_os.html — ~903: mover o JavaScript para arquivo estático e passar configurações do Django por JSON serializado ou atributos HTML. Manter a tela e as regras atuais.

### Orçamento

- frontend/src/apps/orcamento/OrcamentosApp.tsx — ~910: separar listagem/filtros e drawer.
- orcamento/editor_service.py — ~786: separar bootstrap/serialização, aplicação do payload e simulação.
- orcamento/templates/orcamento/partials/detalhe_orcamento.html (~745) e orcamento/custos.py (~728): avaliar divisão em includes e serviços por responsabilidade.
- O app já possui módulos para Editor e Cálculos Rápidos; preservar essa organização.

### Ensaios

- frontend/src/apps/ensaios/EnsaiosApp.tsx — ~815: separar filtros/contagens, indicadores, tabela e modal de exclusão.

## Baixa prioridade

### Portal

O maior arquivo identificado tem cerca de 456 linhas. Não há hoje um arquivo extenso que justifique uma refatoração motivada por tamanho.

## Critérios para qualquer refatoração

- Dividir por responsabilidade e fluxo de dados, não apenas por número de linhas.
- Preservar URLs, nomes públicos de funções, payloads, permissões, transações, contratos entre apps e comportamento visual.
- Ao extrair serviços ou modelos, preservar importações antigas por meio de fachadas/reexportações quando outros apps ou testes as utilizarem.
- Não misturar refatoração com alteração de regra de negócio ou migração de banco.
- Atualizar a documentação do app uma única vez ao final de cada tarefa, consolidando todas as alterações daquele app; não fazer uma atualização por arquivo.
- Registrar somente mudanças permanentes de estrutura, responsabilidades, comportamento ou contratos; preservar o documento sem reescrita quando uma alteração local não muda essas informações.
- Executar verificações Django e TypeScript/build pertinentes depois de cada conjunto de mudanças.