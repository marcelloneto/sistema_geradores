# App Cálculos

## Escopo
App Django com interface React para calcular e simular materiais e dimensões de bobinas/barras de geradores. O compilador Python também é usado por Máquinas e Orçamento; mudanças no formato do resultado podem afetar esses consumidores.

A tela apresenta quatro seções: Resumo Consolidado, Condutor & Geometria, Isolamento & Proteção e Resinas, Tintas & Solda. O usuário seleciona uma OS e pode aplicar valores temporários de materiais e parâmetros para recalcular.

## Fluxo principal
1. A view obtém a OS selecionada via OrdemService, prepara materiais/opções e executa CompiladorCalculos.
2. react_shell.html injeta initial_data como JSON; a entrada React monta CalculosApp.
3. A interface consulta api/compilar/ para trocar OS, recalcular uma simulação ou restaurar valores cadastrados.
4. A simulação é guardada na sessão Django; o fluxo da tela não grava essas substituições nos cadastros da máquina.
5. O compilador escolhe as regras de barra Roebel ou bobina multiespiras e devolve resultados, consolidação e pendências.

## Rotas
Prefixo global: /calculos/.
- Raiz: tela React, com seção inicial opcional em ?secao=.
- condutor/, isolamento/ e pintura/: abrem a tela na seção correspondente.
- api/compilar/: fornece JSON; atende seleção de OS e operações de simulação/reset por POST com CSRF.

## Arquivos e responsabilidades

### Django
- **calculos/__init__.py:** inicialização do pacote.
- **calculos/apps.py:** registra, no carregamento do app, os sinais de invalidação do cache de parâmetros.
- **calculos/urls.py:** rotas da tela e da API.
- **calculos/views.py:** serializa resultados para JSON, monta o estado inicial (incluindo `opcoes.isolacoes_principal`, `opcoes.isolacoes_secundaria`, `iso_panqueca_id` e `selecoes_legadas`), renderiza `react_shell.html` e processa a API (`api_compilar_calculos`, validando IDs recebidos via `validar_dados_simulacao` e retornando HTTP 400 com `erros_campos` quando houver seleção incompatível).
- **calculos/forms.py:** vazio no estado atual; não participa do fluxo conhecido.
- **calculos/models.py:** modelo ParametroCalculo, com chave técnica, grupo, valor, unidade, descrição e status ativo.
- **calculos/admin.py:** edição, filtro e pesquisa dos parâmetros no Django Admin.
- **calculos/services/calculos_service.py:** seleciona OS/máquina, combina dados cadastrados com overrides da sessão, filtra e valida `Isolacao` por finalidade via `materiais.services.finalidades_service` (separando `opcoes_isolacao_principal` e `opcoes_isolacao_secundaria` conforme Roebel ou Multiespiras, rejeitando seleções incompatíveis via `validar_dados_simulacao` e sinalizando valores salvos incompatíveis em `selecoes_legadas`), e invoca `CompiladorCalculos`. Não carrega lista de `Fita` não utilizada.
- **calculos/services/parametros_service.py:** consulta parâmetros ativos com cache e o invalida ao salvar/excluir ParametroCalculo.
- **calculos/services/inicializacao_service.py:** classe Iniciar, que coordena serviços de sessão, máquina e material.
- **calculos/services/session_service.py:** tratamento de estado de cálculo em sessão.
- **calculos/services/dados_maquina_service.py:** seleciona dados técnicos da máquina por seção.
- **calculos/services/dados_material_service.py:** resolve materiais para os tipos atuais e prepara dados/opções exibidos.
- Os serviços inicializacao_service, session_service, dados_maquina_service e dados_material_service formam uma cadeia auxiliar antiga: não foi encontrado uso deles na view React atual. Verifique referências antes de reutilizar ou remover.
- **calculos/calculos/compilador.py:** orquestra o cálculo a partir de Maquina ou Orcamento, aceita overrides e escopo de itens, escolhe o tipo de bobina e consolida resultados/pendências. CompiladorCalculosOrcamento é alias usado por Orçamento.
- **calculos/calculos/bobina_multiespira.py:** cálculo de bobinas multiespiras, incluindo cobre, geometria, fitas, isolamentos e consumíveis.
- **calculos/calculos/roebel_ondulada.py:** cálculo de barras Roebel, incluindo cobre, geometria, fitas, isolamentos e consumíveis.
- **calculos/calculos/bobina.py:** classe auxiliar ResultadosBobinas; não é chamada diretamente pelo compilador atual.
- **calculos/calculos/condutor.py:** áreas e resultados auxiliares de condutor; ligado ao módulo bobina.py, fora do fluxo do compilador atual.
- **calculos/calculos/eletrica.py:** helpers de densidade de corrente e campo elétrico; sem consumidor localizado no código atual.
- **calculos/calculos/estator.py:** helper de área de espira; sem consumidor localizado no código atual.
- **calculos/migrations/0001_initial.py** e **0002_popular_parametros_calculo.py:** criam o modelo e carregam parâmetros iniciais.
- **calculos/tests.py:** testes automatizados cobrindo `CalculosFinalidadeTests` (listas separadas de isolação principal e secundária para Roebel e Multiespiras, rejeição HTTP 400 na API para IDs incompatíveis sem gravar na sessão e sinalização de `selecoes_legadas`).
- **calculos/templates/calculos/react_shell.html:** template usado pelas views para montar container, JSON inicial, CSS e bundle React.
- **calculos/templates/calculos/home.html, condutor.html, isolamento.html, pintura.html, consolidado.html** e **partials/card_dimensoes_barra.html:** templates Django antigos presentes no app; não são renderizados pelas rotas atuais de views.py, que usam o shell React. Confirme referências antes de alterar/remover.

### React
- **frontend/src/entries/calculos.tsx:** lê #calculos-initial-data e monta o app em #react-calculos-root.
- **frontend/src/apps/calculos/CalculosApp.tsx:** estado, seleção de OS, simulação/reset (enviando `iso_panqueca_id` em multiespiras e `iso_condutores_id` em Roebel), exibição de alertas para `selecoes_legadas` e erros de validação HTTP 400, navegação entre seções e apresentação dos resultados.
- **frontend/src/apps/calculos/types.ts:** tipos do payload inicial (`isolacoes_principal`, `isolacoes_secundaria`, `selecoes_legadas`), simulação e dados de resultado. O resultado do compilador é parcialmente dinâmico.
- **frontend/src/apps/calculos/CardDimensoesBarra.tsx:** cartões e formatação de medidas geométricas.
- **frontend/vite.config.ts:** inclui a entrada calculos e gera static/react/calculos.js; configuração compartilhada do frontend.

## Dependências importantes
CompiladorCalculos é compartilhado por maquinas e orcamento (incluindo editor/custos). Preserve nomes e estrutura dos resultados consumidos por esses módulos. ParametroCalculo é configurável no banco; não replique valores configuráveis como constantes sem verificar o serviço de parâmetros.


