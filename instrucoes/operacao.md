# App Operação

## Escopo

App Django para abrir, editar e excluir Ordens de Serviço e associar a OS a clientes, usinas, máquinas, tipos de serviço e componentes. Não tem modelos próprios nem interface React: opera sobre cadastros.OrdemServico e usa templates Django com JavaScript.

## Referências visuais de ranhura

- `operacao/static/operacao/img/ranhura_1.png` e `ranhura_2.png` são os croquis com cotas usados nos dados geométricos do Prontuário. O croqui Tipo 1 identifica a largura F do encaixe.
- Os arquivos em `operacao/static/operacao/dxf/` são referências de geometria. O motor de Cálculos monta o SVG e o DXF exportável com as medidas de cada máquina.

## Funcionalidades principais

- Lista/seleção de OS e edição dos dados da OS.
- Abertura de nova OS com escopo de usina, planta fabril e máquinas.
- Seleção dinâmica de máquinas por cliente/usina e preenchimento auxiliar de localização, TAG e acionamento.
- Cadastro rápido de cliente, máquina e usina pelos formulários/modais.
- Exclusão de OS, com retorno à Listagem.
- OrdemService compartilhado com Cálculos para resolver OS por querystring e manter seleção na sessão.

OrdemServicoForm exige nome, número, cliente e ao menos um tipo de serviço; limita a uma usina vinculada, mantém a lista de máquinas, sincroniza os tipos/componentes e atualiza campos legados de resumo para compatibilidade.

## Rotas

Prefixo global: /operacao/.

- Raiz: gestão/detalhe de OS selecionada por ?os=.
- nova-os/: formulário de abertura.
- api/maquinas-cliente/: consulta JSON de máquinas por cliente/usina.
- registrar-os/, registrar-cliente/ e registrar-maquina/: ações de cadastro rápido.
- <id>/deletar/: exclusão de OS via POST.

## Arquivos e responsabilidades

- **operacao/__init__.py** e **operacao/apps.py:** pacote e configuração do app.
- **operacao/models.py** e **operacao/admin.py:** scaffolds vazios; OS, máquinas e clientes são modelados em cadastros.
- **operacao/migrations/__init__.py:** pacote de migrações; não há migrações próprias adicionais.
- **operacao/urls.py:** associa as rotas aos handlers do app.
- **operacao/views.py:** carrega lista e detalhe de OS, prepara catálogos de usinas/máquinas, abre/atualiza OS, fornece API de máquinas, cadastra clientes/máquinas rapidamente e exclui OS.
- **operacao/forms.py:** OrdemServicoForm valida o escopo e sincroniza relações M2M/campos de resumo; formulários auxiliares de registro de cliente e máquina; RegistroOSForm é alias para compatibilidade.
- **operacao/context_processors.py:** disponibiliza formulários rápidos de OS, cliente e máquina aos templates; está registrado globalmente nas configurações Django.
- **operacao/services/ordem_service.py:** lista OS e resolve a seleção pela querystring, recorrendo à sessão quando necessário; usado pelo app Cálculos.
- **operacao/services/session_service.py:** guarda/recupera o número da OS selecionada na sessão.
- **operacao/services/base_service.py:** antiga camada genérica para montar/salvar formulários por seção e criar registros técnicos; não há uso localizado nas views atuais. Verifique referências antes de reutilizar ou remover.
- **operacao/templatetags/formatadores.py:** filtro decimal_input para preparar números em campos HTML.
- **operacao/tests.py:** scaffold sem testes específicos no estado atual.
- **operacao/templates/operacao/base.html:** layout Bootstrap, cabeçalho e controles gerais de edição.
- **operacao/templates/operacao/home.html:** gestão/detalhe de OS selecionada; inclui modais de usina/máquina e script de escopo. A Visão geral de Projetos reutiliza o resumo e seus estilos de `partials/resumo_os.html`, `partials/resumo_os_assets.html` e `static/operacao/css/resumo_os.css`. O link da Visão geral usa `editar=1` para abrir o formulário existente.
- **operacao/templates/operacao/nova_os.html:** formulário dedicado para abrir uma OS; reutiliza os modais e o script de escopo.
- **operacao/templates/operacao/componentes/input_decimal.html, input_numero.html e input_texto.html:** widgets HTML reutilizáveis para campos de entrada.
- **operacao/templates/operacao/partials/modal_nova_usina.html** e **modal_nova_maquina.html:** formulários modais de cadastro rápido.
- **operacao/templates/operacao/partials/script_escopo_os.html:** interação da seleção de escopo, filtragem/população de máquinas e campos derivados.
- **operacao/static/operacao/css/style.css:** estilos do app.
- **operacao/static/operacao/img/:** croquis e referências visuais usados nos formulários técnicos legados.

## Integrações

- A fonte dos registros é cadastros. O formulário grava OS e relações no mesmo banco.
- A Listagem abre esta tela e chama a exclusão; Cálculos usa OrdemService para compartilhar a OS selecionada; Máquinas expõe dados de máquina/usina usados no escopo.
- Preserve os nomes de rota, os campos JSON do endpoint de máquinas e os nomes de campos de OrdemServicoForm para manter os fluxos conectados.

