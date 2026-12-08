# App PCP

## Escopo

App de Planejamento e Controle da Produ��o. Organiza a fila de processos de fabrica��o, aloca etapas a setores e recursos, registra execu��o no ch�o de f�brica e mant�m cadastros operacionais de recursos e funcion�rios.

O PCP complementa as rotas de fabrica��o do Organizador. A programa��o aponta para uma etapa existente em Organizador; n�o substitui o cat�logo de processos nem a estrutura da OS.

## Funcionalidades principais

- Painel com carteira de etapas, ocupa��o de recursos e filas por recurso.
- Programa��o por setor, recurso, prioridade, datas, quantidade e respons�vel.
- In�cio, pausa, conclus�o e reabertura de execu��o.
- Registro de operador, funcion�rio, quantidade produzida, refugo, dura��o e observa��es.
- Cadastro r�pido de recursos e funcion�rios e altera��o do status de recursos.
- Controle de permiss�es para planejamento, apontamentos e gest�o de recursos.

## Rotas

Prefixo global: /pcp/.

- Raiz: painel React; api/painel/ atualiza os dados.
- api/etapas/<id>/programar/: cria ou atualiza a aloca��o.
- api/etapas/<id>/iniciar/, pausar/, concluir/ e reabrir/: transi��es de execu��o.
- api/recursos/criar/ e api/recursos/<id>/status/: recurso e status operacional.
- api/funcionarios/criar/ e api/funcionarios/<id>/atualizar/: funcion�rios.

## Arquivos e responsabilidades

### Django

- **pcp/models/**: modelos separados por dom�nio. setores.py define SetorProdutivo; recursos.py, RecursoProdutivo e tipos/status; funcionarios.py, Funcionario; programacao.py, ProgramacaoEtapaPCP e prioridades/situa��es; apontamentos.py, ApontamentoExecucao e tipos de evento.
- **pcp/models/__init__.py**: reexporta modelos p�blicos.
- **pcp/services/pcp_service.py**: permiss�es, valida��es, aloca��o, prazos, transi��es de execu��o, apontamentos, gest�o de recursos/funcion�rios e contexto do painel.
- **pcp/services/__init__.py**: reexporta os servi�os usados pelas views.
- **pcp/views.py**: renderiza o painel, interpreta JSON, verifica acesso e encaminha opera��es ao servi�o.
- **pcp/urls.py**: rotas do painel e das APIs.
- **pcp/templates/pcp/painel.html**: shell React, dados iniciais e bundle PCP.
- **pcp/admin.py**: administra��o dos setores, recursos, funcion�rios, programa��es e apontamentos.
- **pcp/migrations/**: hist�rico do esquema e dados iniciais de setores/recursos.
- **pcp/tests.py**: testes de regras, execu��o, permiss�es, servi�os e endpoints.

### React

- **frontend/src/entries/pcp.tsx**: l� o JSON inicial e monta PcpApp.
- **frontend/src/apps/pcp/PcpApp.tsx**: coordena dados, painel, carteira, funcion�rios e modais.
- **frontend/src/apps/pcp/api.ts**: chamadas HTTP e token CSRF.
- **frontend/src/apps/pcp/types.ts**: contratos de etapas, recursos, filas, funcion�rios e apontamentos.
- **frontend/src/apps/pcp/utils.ts**: formata��o de tempos/datas e estilos de situa��o, prioridade, recurso e setor.
- **components/PainelOcupacaoView.tsx** e **MapaOcupacaoVisual.tsx**: ocupa��o e mapa visual dos recursos.
- **components/CarteiraProcessosView.tsx**: carteira e filtros de etapas.
- **components/FilaRecursoDrawer.tsx**: fila e detalhes de recurso.
- **components/AlocarEtapaModal.tsx**: programa��o/aloca��o.
- **components/ApontamentoAcaoModal.tsx**: in�cio, pausa e conclus�o.
- **components/FuncionariosView.tsx** e **NovoRecursoModal.tsx**: funcion�rios e cria��o de recurso.

## Integra��es e cuidados

- **organizador.models.EtapaRotaItem** � a origem da etapa programada; preserve a rela��o ao alterar modelos ou payloads.
- Mantenha regras de neg�cio em **pcp/services/pcp_service.py**; views cuidam do HTTP e das respostas.
- Mudan�as de modelo exigem avaliar migra��o, admin, serializa��o, tipos React e testes.

## Manuten��o da documenta��o

Ao alterar este app, atualize este arquivo para refletir arquivos novos/removidos, rotas, contratos e responsabilidades afetadas.
