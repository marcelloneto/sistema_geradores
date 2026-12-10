# App Cadastros

## Escopo
App Django que mantém cadastros de referência e dados técnicos usados por Operação, Máquinas, Cálculos, Listagem e outros módulos. Não há interface React própria nem arquivo de rotas do app; o acesso administrativo ocorre pelo Django Admin.

## Principais entidades
- **Fornecedor e Cliente:** dados de fornecedores e clientes/operadoras.
- **Usinas e UnidadeGeradora:** cadastro de usinas e unidades geradoras.
- **Maquina e OrdemServico:** equipamento, dados elétricos/de identificação e escopo do serviço, que pode relacionar máquinas e usinas.
- **UnidadeMedida:** catálogo de unidades e fatores de conversão.
- **DadosEstator, DadosPerifericos, DadosGeometricosMaquina e DadosConstrutivosBobina:** blocos técnicos associados à máquina.
- **CaboPeriferico:** registros múltiplos de cabos por bloco de periféricos, separados entre barra-terminal e cabo fora da carcaça.
- **MateriaisBobinagemRoebel:** materiais e parâmetros de bobinagem por posição (única, topo ou fundo).
- **ResIsolamento:** dados de ensaio de resistência de isolamento.
- **PerfilUsuario:** função, nível de acesso e integração do perfil com grupos/permissões do Django. APPS_SISTEMA_PERMISSOES inclui fotos; configurar_grupos_permissao() aplica as permissões do app aos grupos gerenciados.

Ao salvar DadosEstator, a troca entre bobina Roebel e multiespiras pode sincronizar materiais e parâmetros entre posições. PerfilUsuario.save() também sincroniza grupo e flags de acesso do usuário; essas gravações têm efeitos além do próprio registro.

## Arquivos e responsabilidades
- **cadastros/__init__.py:** inicialização do pacote.
- **cadastros/apps.py:** configuração e nome do app Django.
- **cadastros/models.py:** modelos, relações, opções e comportamentos dos cadastros acima.
- **cadastros/admin.py:** registro e configuração do Django Admin; inclui recursos de importação/exportação para fornecedores e dados técnicos, além da administração de usuários e perfis. Em `MateriaisBobinagemRoebelAdmin`, filtra os 9 campos técnicos de `Isolacao` e `Fita` por finalidade via `materiais.services.finalidades_service` (preservando valor salvo inativo compatível na edição e adicionando aviso em `help_text` para seleção salva incompatível); em `MateriaisBobinagemRoebelResource`, valida compatibilidade de finalidade na importação (`before_save_instance`) rejeitando FKs incompatíveis.
- **cadastros/views.py:** sem fluxo próprio de tela/API no estado atual; contém apenas o scaffold de uma view.
- **cadastros/services/__init__.py:** inicialização do pacote de serviços.
- **cadastros/services/bobinagem_sync.py:** sincroniza dados de materiais e parâmetros entre única e topo/fundo, preservando valores personalizados e registrando conflitos. É chamado quando muda o tipo de bobina em DadosEstator.
- **cadastros/management/commands/exportar_usinas_json.py:** exporta clientes e usinas para JSON; pode destacar usinas sem potência.
- **cadastros/management/commands/importar_usinas_json.py:** importa clientes e usinas de JSON em transação; identifica usinas por CEG ou nome e só sobrescreve dados existentes com --sobrescrever.
- **cadastros/management/commands/importar_siga_aneel.py:** importa empreendimentos e operadoras a partir do CSV oficial SIGA/ANEEL, com filtros por tipo e situação.
- **cadastros/tests.py:** cobre sincronização de materiais/parâmetros, cenários da migração de recuperação e filtragem/validação por finalidade em `MateriaisBobinagemRoebelAdmin` e `MateriaisBobinagemRoebelResource` (`FiltroFinalidadeAdminResourceTests`).
- **cadastros/migrations/:** histórico imutável do esquema e dados. As migrações 0059 e 0061–0064 tratam de migração/recuperação de dados de bobinagem; 0065 cria registros múltiplos de cabos periféricos; 0066 adiciona parâmetros e isolante entre colunas para Roebel. A migração fotos.0001 depende da 0066.

## Integrações e limites
- OrdemServico é lida pela Listagem e por serviços que selecionam uma OS; dados técnicos de Maquina alimentam cálculos e prontuários.
- O app não expõe URLs próprias: sistema/urls.py não inclui cadastros.urls, e esse arquivo não existe atualmente.
- Não há entrada cadastros em frontend/src/entries/ nem app correspondente em frontend/src/apps/; a interface administrativa é o Django Admin.
- Antes de alterar um modelo, confira consumidores e migrações dependentes nos outros apps.

