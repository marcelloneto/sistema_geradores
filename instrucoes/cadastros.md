# App Cadastros

## Escopo
App Django que mantém cadastros de referência e dados técnicos usados por Operação, Máquinas, Cálculos, Listagem e outros módulos. Não há interface React própria nem arquivo de rotas do app; o acesso administrativo ocorre pelo Django Admin.

## Principais entidades
- **Fornecedor e Cliente:** dados de fornecedores e clientes/operadoras.
- **Usinas e UnidadeGeradora:** cadastro de usinas e unidades geradoras.
- **Maquina e OrdemServico:** equipamento, dados elétricos/de identificação e escopo do serviço, que pode relacionar máquinas e usinas.
- **UnidadeMedida:** catálogo de unidades e fatores de conversão.
- **DadosEstator, DadosPerifericos, DadosGeometricosMaquina e DadosConstrutivosBobina:** blocos técnicos associados à máquina.
- A migração aditiva `0074_comprimento_total_roebel` acrescenta `DadosConstrutivosBobina.comprimento_total_roebel_mm`, comprimento total opcional informado no prontuário para modelagem CAD. As migrações aditivas `0075_curvas_barras_roebel`, `0076_deslocamentos_barras_roebel` e `0077_cotas_compartilhadas_roebel` mantêm em `DadosConstrutivosBobina` três raios, ângulo e deslocamento tangencial compartilhados, com deslocamento radial opcional por posição. As colunas de raios, ângulo e deslocamento tangencial por lado da versão anterior permanecem no banco e saíram do fluxo de edição.
- `DadosConstrutivosBobina.raio_cabeceira_cavalete_mm` guarda o raio opcional da cabeceira para Cavalete de tamanho único. A migração `0071_raio_cabeceira_cavalete` acrescenta o campo. Para vários tamanhos, o raio é cadastrado em cada `BobinaVariacaoEstator`.
- **CaboPeriferico:** registros múltiplos de cabos por bloco de periféricos, separados entre barra-terminal e cabo fora da carcaça.
- **MateriaisBobinagemRoebel:** materiais e parâmetros de bobinagem por posição (única, topo ou fundo).
- `MateriaisBobinagemRoebel.sobressalente_barras` registra a quantidade inteira por posição desde a migração aditiva `0073_materiaisbobinagemroebel_sobressalente_barras`. Ausência do valor usa a distribuição de `sobressalente_bobinas` em `cadastros/services/sobressalentes.py`.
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

## Atualização desta implementação
- `DadosGeometricosMaquina.tipo_canal` define canal cheio (uma perna) ou duplo (duas pernas); o padrão, inclusive para registros existentes após migração, é duplo. O campo também está no admin/import-export; os rótulos de cunha no admin acompanham o formato selecionado.
- `DadosGeometricosMaquina.tipo_calco` identifica a cunha por formato (`trapezoidal`, `hexagonal`, `retangular` ou `oblongo`). Os campos `calco_a` a `calco_c` mudam de rótulo conforme o formato; `calco_d` representa `L`, comprimento da cunha.
- `CalcoRanhura` guarda, por máquina, registros de calços de fundo, meio e topo, com espessura, quantidade empilhada e ordem dentro da posição.
- A migração `0067_dadosgeometricosmaquina_tipo_canal_and_more` converte os códigos antigos `calco1` a `calco4` para os nomes dos quatro formatos e cria os novos campos/tabela.
- Regra para futuras alterações: atualize este documento uma vez ao concluir o conjunto de mudanças deste app; alterar vários arquivos do mesmo app não exige revisões repetidas, uma por arquivo.

## Potência e números de elementos da máquina

- `Maquina.potencia_kw` guarda a potência ativa informada. `Maquina.potencia_kva` continua representando potência aparente. Para cadastro em kW, é preenchida com `kW ÷ fator de potência` quando o fator é maior que 0 e menor ou igual a 1. Sem fator válido, fica vazia.
- `DadosEstator.numero_elementos` guarda uma lista textual validada de inteiros, como `4, 5`. `cadastros/services/dados_nominais.py` valida a lista e normaliza os separadores. O Admin aceita números e listas também na importação do estator.
- A migração `0072_potencia_kw_e_lista_elementos` adiciona o campo de kW, preserva potências aparentes já cadastradas e converte o número legado de elementos em um único valor textual.

## Seleção de materiais no Admin e importação (`MateriaisBobinagemRoebel`)
- `cadastros/admin.py` removeu o bloqueio por finalidade cadastrada em `MateriaisBobinagemRoebelAdmin` e `MateriaisBobinagemRoebelResource.before_save_instance`, delegando a elegibilidade a `materiais/services/selecao_service.py` (tipo concreto, status ativo com preservação do inativo já salvo e `adesivado=False` em `protecao_forma_sem_adesivo`) e habilitando `autocomplete_fields` para os campos de material. Coberto por `FiltroFinalidadeAdminResourceTests` em `cadastros/tests.py`.

## Processo de impregnação da isolação principal
- **Serviço de política (`cadastros/services/processo_impregnacao.py`)**: centraliza `ProcessoImpregnacao` (`resin_rich` = **Resin Rich**, `vpi` = **VPI**, `manual` = **Impregnação manual**), `FATOR_COMPACTACAO_RESIN_RICH = Decimal("0.65")`, normalização exata de tensão em volts (`normalizar_tensao_volts` sem arredondamento), resolução de faixa (`resolver_politica_impregnacao`), validação (`validar_processo_para_tensao`, `validar_compatibilidade_fita_processo`) e roteiro por processo (`obter_roteiro_processo`):
  - `== 13.800 V`: **Resin Rich** obrigatório e fixo (exige `prepreg`, compactação **65%**, omite `resina_impregnacao`).
  - `== 6.600 V`: **Resin Rich**, **VPI** ou **Impregnação manual** (escolha do projetista).
  - `0 < V < 6.600 V`: **VPI** ou **Impregnação manual** (exige `mica_seca`, compactação **Não aplicável**, resina separada; Resin Rich bloqueado).
  - Tensão ausente/inválida ou fora das faixas (ex.: `6.601 V`, `13.801 V`): pendência de engenharia preservando valor salvo para consulta.
- **Persistência (`cadastros/models.py`, migração aditiva `0078_dadosestator_processo_impregnacao.py`)**: adiciona `DadosEstator.processo_impregnacao` (1 valor compartilhado por máquina, vazio permitido para legados). Coberto por `ProcessoImpregnacaoTests` em `cadastros/tests.py`.

- **Isolação das cabeceiras**. A migração aditiva `0079_isolacao_principal_cabeceira` adiciona `MateriaisBobinagemRoebel.isolacao_principal_cabeceira`, FK opcional para `Isolacao` por posição (`topo`, `fundo`, `unica`). A ausência do valor usa a fita principal da parte reta.
- `validar_compatibilidade_fita_processo` em `cadastros/services/processo_impregnacao.py` ignora eventuais valores legados de `tipo_fita_isolante` em `Isolacao`/`Fita` fora do escopo de mica para isolação principal (`eh_fita_isolante_elegivel`).
