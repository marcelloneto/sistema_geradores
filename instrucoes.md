# Otimização de desempenho no carregamento do Prontuário

## 1. Objetivo e diagnóstico medido

Eliminar a lentidão de vários segundos ao abrir a página do Prontuário da máquina (tanto pelo acesso direto quanto pela Central de Projetos), removendo os gargalos N+1 no backend e a duplicação de catálogos de materiais no payload JSON enviado ao React, sem alterar regras de negócio, permissões, URLs ou o comportamento funcional existente.

### Linha de base medida no PostgreSQL (máquina `barra_roebel`, servidor aquecido)

- **Tempo total de `serializar_prontuario_completo`**: **~5.425 ms (~5,4 s)**
- **Total de queries SQL por `GET`**: **10.134 queries**
- **Tamanho do JSON inline (`initial_data`) no HTML**: **3.315 KB (~3,3 MB)**
- **Distribuição por aba**:
  - `dados_gerais`, `estator`, `perifericos`, `geometricos`, `construtivos`, `ensaios` somadas: **~23 ms | 12 queries | ~97 KB**.
  - `fabricacao`: **4.252 ms | 7.804 queries | 2.530 KB**.
  - `bobinagem`: **1.190 ms | 2.261 queries | 636 KB**.

### Causas raiz confirmadas no código

1. **N+1 em `Material.instancia_especifica` (~7.800+ queries)** — Em `materiais/models/base.py`, a property `instancia_especifica` consulta o descritor reverso multi-tabela (`hasattr(self, relacao)` / `getattr(self, relacao)`) mesmo quando `self` já é uma instância da subclasse concreta (`Isolacao`, `ResinaVerniz`, `Fita`, `Condutor`, `MaterialAuxiliar`, etc.). Como o queryset partiu direto da subclasse, o descritor reverso não está em `_state.fields_cache` e dispara uma nova query `SELECT ... INNER JOIN materiais_material WHERE material_ptr_id = ?` para cada opção em `serializar_opcao_selecao` e novamente em `avaliar_aptidao_material`.
2. **N+1 de `AptidaoTecnicaMaterial` em `_serializar_campo` (~2.032 queries)** — Em `maquinas/prontuario/serializacao.py`, `_serializar_campo` itera `field.queryset` e chama `serializar_opcao_selecao(obj, aplicacao=..., processo=...)` sem informar `registros_aptidao`, fazendo `avaliar_aptidao_material` executar 1 `SELECT` em `materiais_aptidaotecnicamaterial` por opção de cada campo com aplicação.
3. **Consultas e serializações repetidas de catálogos + 3,3 MB de JSON duplicado** — `serializar_prontuario_completo` monta todas as 8 abas de uma vez, instanciando `MateriaisBobinagemRoebelForm` 4 vezes em Roebel (Fabricação Topo/Fundo + Bobinagem Topo/Fundo) e serializando a lista completa de opções de material em cada campo repetidamente (~40+ cópias dos mesmos catálogos no HTML).

### Meta após a otimização

- Reduzir de **~10.090–10.134 queries / ~5,4 s** para **< 50 queries / < 300 ms** na serialização completa do prontuário de máquina `barra_roebel` (medido na mesma máquina e com o mesmo método da linha de base).
- Reduzir o payload JSON enviado nas respostas HTTP do prontuário em **~60–65%** (de **~3,3–3,55 MB** para a faixa de **~1,2–1,4 MB** via deduplicação do catálogo compartilhado por contexto/aplicação/processo). *(Nota: reduzir abaixo de 400 KB exigiria carregamento sob demanda das opções ao abrir o seletor via `api_selecao`, o que fica fora do escopo desta entrega para manter intacta a busca instantânea local do `SeletorMaterial`.)*
- **Zero alterações de modelos ou migrações Django.**

---

## 2. Organização e manutenção

### Arquivos alterados e responsabilidades

| App | Arquivo | Responsabilidade na entrega |
| --- | --- | --- |
| `materiais` | `materiais/models/base.py` | Corrigir `Material.instancia_especifica` para retornar `self` imediatamente quando a instância já pertencer a uma subclasse concreta (`self._meta.concrete_model is not Material`). Regra dona do domínio `materiais`. |
| `materiais` | `materiais/tests.py` | Adicionar testes unitários garantindo 0 queries extras ao acessar `instancia_especifica` em subclasses concretas (`Isolacao`, `ResinaVerniz`, `Fita`, `Condutor`) e preservação da resolução a partir de `Material.objects`. |
| `maquinas` | `maquinas/prontuario/serializacao.py` | Introduzir cache por requisição (`_ContextoSerializacaoMateriais`) com pré-carregamento em lote de `AptidaoTecnicaMaterial`, reaproveitamento de querysets elegíveis (`incluir_atual_id=None`) e opções serializadas base por `(contexto, aplicacao, processo)`, tratamento isolado de exceções por campo (`incluir_atual_id`, incluindo material ativo incompatível como Armalon adesivado em `protecao_forma_sem_adesivo` ou inativo), reaproveitamento de `DadosEstator`/`MateriaisBobinagemRoebel` já carregados, e criar o helper puro `compactar_opcoes_payload_prontuario(payload, catalogo_base=...)` para deduplicar apenas as opções elegíveis na fronteira HTTP. |
| `maquinas` | `maquinas/views_modules/prontuario.py` | Aplicar `compactar_opcoes_payload_prontuario` somente na fronteira HTTP (`_render_prontuario_react` e `ProntuarioSalvarApiView`), mantendo intactos os contratos Python de `serializar_prontuario_completo` e `salvar_secao_prontuario`. |
| `maquinas` | `maquinas/tests.py` | Adicionar testes de contagem máxima de queries para `serializar_prontuario_completo` em máquina Roebel (Topo + Fundo) com `AptidaoTecnicaMaterial` populada, testes da compactação/deduplicação HTTP (`catalogo_materiais` + `options_ref` + isolamento em `options_extra` tanto de material inativo quanto de material ativo com seleção legada incompatível, ex.: Armalon adesivado em `protecao_forma_sem_adesivo` no Topo sem vazar para o Fundo) e regressão do contrato de `campo["options"]` em Python. |
| `frontend` (`maquinas`) | `frontend/src/apps/maquinas/prontuario/types.ts` | Estender `ProntuarioField` com `options_ref?: string | null` e `options_extra?: FieldOption[] | null`, e `ProntuarioInitialData` com `catalogo_materiais?: Record<string, FieldOption[]>`. |
| `frontend` (`maquinas`) | `frontend/src/apps/maquinas/prontuario/helpers.ts` | Adicionar função pura `resolverOpcoesCampo(field, catalogoMateriais)` combinando `field.options`, `catalogoMateriais[field.options_ref]` e `field.options_extra` (sem duplicar IDs). |
| `frontend` (`maquinas`) | `frontend/src/apps/maquinas/prontuario/MaquinaProntuarioApp.tsx` | Manter `catalogoMateriais` no estado a partir de `initialData.catalogo_materiais`, realizar merge quando `ProntuarioSalvarApiView` retornar `catalogo_materiais` e repassar `catalogoMateriais` para `BobinagemView` e `EditarSecaoModal`. |
| `frontend` (`maquinas`) | `frontend/src/apps/maquinas/prontuario/components/BobinagemView.tsx` | Usar `resolverOpcoesCampo(field, catalogoMateriais)` no lugar de ler `field.options` diretamente. |
| `frontend` (`maquinas`) | `frontend/src/apps/maquinas/prontuario/components/EditarSecaoModal.tsx` | Usar `resolverOpcoesCampo(field, catalogoMateriais)` nos campos de material e no repasse de `opcoesIsoPrincipal` para `ProcessoImpregnacaoSecao`. |

### Pontos de entrada e reaproveitamento

- **Pontos de entrada**:
  - `maquinas/views_modules/prontuario.py`: `_render_prontuario_react` (GET de todas as abas do prontuário) e `ProntuarioSalvarApiView.post` (POST de salvamento de seção).
  - `maquinas/prontuario/serializacao.py`: `serializar_prontuario_completo` e `_serializar_aba`.
  - `materiais/models/base.py`: `Material.instancia_especifica`.
- **Funções existentes reaproveitadas (sem duplicar regras)**:
  - `materiais.services.selecao_service`: `obter_contexto_por_campo`, `obter_spec_contexto`, `queryset_elegivel_contexto`, `serializar_opcao_selecao(..., registros_aptidao=...)`.
  - `materiais.services.aptidoes_tecnicas`: `obter_aplicacao_por_campo`, `avaliar_aptidao_material`.
  - `maquinas.prontuario.comuns`: `_get_contexto_bobina`, `_obter_ou_criar_bobinagem`.
- **Fronteira entre apps e consumidores afetados**:
  - `materiais` continua dono exclusivo de `Material.instancia_especifica`, da elegibilidade por contexto (`selecao_service.py`) e da avaliação de aptidão (`aptidoes_tecnicas.py`).
  - `Material.instancia_especifica` é consumido por `materiais`, `maquinas`, `calculos`, `orcamento` e `organizador`. A correção preserva exatamente o retorno (instância da subclasse concreta correspondente) e apenas evita o re-fetch SQL redundante quando o objeto já é a subclasse.
  - O contrato Python de `serializar_prontuario_completo(maquina, active_tab)` e `salvar_secao_prontuario(...)` permanece **inalterado** (`campo["options"]` continua preenchido em Python), preservando todos os testes e eventuais consumidores internos. A compactação via `catalogo_materiais` + `options_ref` ocorre exclusivamente na camada de resposta HTTP das views de `maquinas` e é consumida pelo React do prontuário com fallback automático para `field.options`.

---

## 3. Etapas de implementação

### Etapa 1 — Corrigir N+1 em `Material.instancia_especifica` (`materiais`)

1. Em `materiais/models/base.py`, na property `Material.instancia_especifica`:
   - Adicionar logo no início:
     ```python
     if self._meta.concrete_model is not Material:
         return self
     ```
   - Para instâncias da tabela base `Material` (`self._meta.concrete_model is Material`), manter o comportamento existente de resolver a subclasse pelo `mapa_relacoes`, evitando inclusive chamar `hasattr` + `getattr` duas vezes (usar `try: return getattr(self, relacao) except ObjectDoesNotExist: return self` ou equivalente seguro quando a relação não existir).
2. Confirmar que:
   - Uma instância vinda de `Isolacao.objects.first()` (ou `Fita`, `ResinaVerniz`, `Condutor`, etc.) retorna `self` com **0 queries SQL**.
   - Uma instância vinda de `Material.objects.select_related(*RELACOES_SELECT_RELATED).first()` continua retornando a subclasse concreta com **0 queries extras**.
   - Uma instância vinda de `Material.objects.first()` sem `select_related` continua resolvendo a subclasse concreta normalmente.

### Etapa 2 — Cache por requisição e pré-carregamento em lote no Prontuário (`maquinas`)

1. Em `maquinas/prontuario/serializacao.py`, criar a estrutura leve `_ContextoSerializacaoMateriais`:
   - Armazena por execução/requisição:
     - `_aptidoes_por_chave: dict[tuple[int, str], list[AptidaoTecnicaMaterial]] | None` — carregado sob demanda na primeira necessidade com **1 única query** (`AptidaoTecnicaMaterial.objects.all()`, indexando por `(reg.material_id, reg.aplicacao)`), garantindo 0 queries N+1 em `avaliar_aptidao_material`.
     - `_ativos_por_contexto: dict[str, list[Material]]` — cacheia a lista materializada estritamente elegível de `queryset_elegivel_contexto(contexto, incluir_atual_id=None, aplicacao=aplicacao_mat or None, processo=processo_impregnacao)` (ou por `(contexto, aplicacao_mat, processo_impregnacao)` quando houver filtro de aptidão/categoria química dependente da aplicação, ex.: `impregnacao_principal`), evitando repetir a mesma query SQL para cada campo/posição e garantindo que a base contenha **somente materiais elegíveis** (sem nenhuma exceção de `incluir_atual_id`).
     - `_opcoes_base_por_chave: dict[tuple[str, str, str], list[dict[str, Any]]]` — cacheia a lista de opções serializadas base (estritamente elegíveis, obtidas com `incluir_atual_id=None`) para a chave `(contexto, aplicacao_mat, processo_impregnacao)`. Cada opção é construída uma única vez usando `serializar_opcao_selecao(obj, aplicacao=aplicacao_mat or None, processo=processo_impregnacao or "", registros_aptidao=...)`.
     - **Isolamento estrito de exceções de campo (`incluir_atual_id`)**: quando o campo possui um valor salvo `atual_id` cujo ID **não** está presente na lista base elegível — seja por estar inativo (`ativo=False`), seja por ser um material **ativo** porém incompatível com a restrição do contexto (ex.: `Isolacao(adesivado=True)` salvo em `protecao_forma_sem_adesivo`, `PARTE_SISTEMA`/revestimento anti-corona salvo em `resina_impregnacao`, ou item pendente/inapto quando filtro estrito estiver ativo) — buscar apenas esse registro pontual pelo `pk=atual_id` no modelo do campo, serializá-lo com `serializar_opcao_selecao` + `registros_aptidao`, e compor uma **nova lista específica daquele campo** (preservando a ordenação `(codigo_material, nome, id)` e o sufixo `"(Inativo — seleção atual)"` no `display` quando `ativo=False`), **nunca inserindo essa exceção na lista base compartilhada**.
     - Expor no contexto um método `obter_catalogo_base_por_chave() -> dict[str, list[dict[str, Any]]]` (chave `"contexto|aplicacao|processo"`) contendo exclusivamente as listas base elegíveis (`incluir_atual_id=None`), reutilizado na Etapa 3 para compactação HTTP sem vazamento de exceções.
     - Cache opcional de instâncias da máquina na mesma execução (`estator`, `bobinagens_por_posicao`) para evitar `DadosEstator.objects.get_or_create` e `_obter_ou_criar_bobinagem` duplicados entre as abas `estator`, `geometricos`, `construtivos`, `fabricacao` e `bobinagem`.
2. Atualizar as assinaturas internas com parâmetro opcional `cache_ctx: _ContextoSerializacaoMateriais | None = None`:
   - `_serializar_campo(bound_field, *, familia_construtiva="", processo_impregnacao="", cache_ctx=None)`
   - `_serializar_grupo(bound_fields, excluir=None, *, familia_construtiva="", processo_impregnacao="", cache_ctx=None)`
   - `_serializar_secoes_fabricacao(..., cache_ctx=None)`
   - `_serializar_secoes_bobinagem(..., cache_ctx=None)`
   - `_serializar_aba(maquina, tab_id, *, cache_ctx=None)`
   - `serializar_prontuario_completo(maquina, active_tab)`: instancia um único `_ContextoSerializacaoMateriais()` e o compartilha em todas as 8 chamadas de `_serializar_aba`.
   - Em `_serializar_aba` (quando chamado isoladamente, ex. em `salvar_secao_prontuario` / `salvar_secao_fabricacao`), se `cache_ctx is None` e `tab_id in {"fabricacao", "bobinagem"}`, criar um `_ContextoSerializacaoMateriais()` local para que o salvamento de seção também elimine o N+1!
3. **Cuidados de integridade no cache**:
   - **Nunca mutar** os dicionários cacheados em `_opcoes_base_por_chave` (tratar cada dict de opção como somente leitura; se algum código posterior precisar alterar `options` de um campo específico — ex. `tipo_bobinado` na aba `estator` —, criar nova lista sem alterar o cache).
   - Para campos `ModelChoiceField` de subclasse de `Material` que **não** tenham `contexto` mapeado (fallback genérico), manter o loop atual sobre `field.queryset`, ainda assim passando `registros_aptidao` pré-carregados quando `aplicacao_mat` existir.
   - Em `MateriaisBobinagemRoebelForm.__init__` (`maquinas/forms_modules/bobinagem.py`), manter a atribuição de `field.queryset` (lazy QuerySet não executa SQL até ser iterado!) e verificar que nenhum `field.queryset` de material é iterado desnecessariamente quando o `cache_ctx` já atende o contexto.
   - Manter inalterada a verificação de `protecao_forma_sem_adesivo` legado (`selecoes_legadas_incompativeis`) e de compatibilidade de `isolacao_principal` com o processo de impregnação.
   - Verificar se `_serializar_secoes_bobinagem` também repassa `familia_construtiva` e `processo_impregnacao` corretamente (ou mantém o comportamento atual sem alterar aptidões/rótulos esperados pelos testes).

### Etapa 3 — Deduplicação do catálogo no payload HTTP do Prontuário (`maquinas` + React)

1. Em `maquinas/prontuario/serializacao.py`, criar a função pura `compactar_opcoes_payload_prontuario(payload: dict[str, Any], *, catalogo_base: dict[str, list[dict[str, Any]]] | None = None) -> dict[str, Any]`:
   - Percorre as estruturas de abas presentes em `payload` (`payload["tabs"]`, `payload["tabs_atualizadas"]` e/ou `payload["tab"]`), alcançando `sections`, `fabricacao_positions[].sections`, `bobinagem_positions[].sections` e `ferramentas_sections`.
   - Para cada campo com `field.get("material_selecao")` não nulo e `isinstance(field.get("options"), list)`:
     - Calcula a chave determinística de catálogo:
       `chave = f"{ctx}|{app}|{proc}"` (a partir de `material_selecao["contexto"]`, `material_selecao.get("aplicacao", "")`, `material_selecao.get("processo", "")`).
     - **Regra anti-vazamento de exceções**: a lista compartilhada `catalogo_materiais[chave]` **deve conter exclusivamente os materiais elegíveis da base (`incluir_atual_id=None`)**, nunca copiando cegamente a primeira lista `field["options"]` encontrada!
       - Preferencialmente, recebe `catalogo_base` direto do `_ContextoSerializacaoMateriais` usado na serialização da requisição (zero queries adicionais).
       - Caso `compactar_opcoes_payload_prontuario` seja chamada sem `catalogo_base`, calcula a lista elegível base para `chave` via `queryset_elegivel_contexto(ctx, incluir_atual_id=None, aplicacao=app or None, processo=proc)` (com cache local por `chave`), garantindo o mesmo invariante.
     - Compara os IDs de `field["options"]` com o conjunto de IDs de `catalogo_materiais[chave]`:
       - Qualquer opção presente em `field["options"]` cujo `value`/`id` **não** pertença à base elegível (seja material inativo `ativo=False`, seja material **ativo** incluído excepcionalmente por `incluir_atual_id` — ex.: Armalon adesivado já salvo em `protecao_forma_sem_adesivo`, ou componente/revestimento legado) é colocada exclusivamente em `field["options_extra"]`.
       - Substitui `field["options"] = None` e define `field["options_ref"] = chave`.
       - Se algum campo possuir `options` que seja um subconjunto estrito da base elegível (ou seja, algum item da base elegível foi explicitamente removido daquele campo específico), preserva `field["options"]` inline naquele campo em vez de apontar para `options_ref`, garantindo preservação exata da lista de cada campo.
   - Anexa `payload["catalogo_materiais"] = catalogo_materiais` (sem alterar o restante do contrato).
   - **Importante**: não mutar listas/dicts compartilhados de forma destrutiva que afete outros campos da mesma aba; gerar novos dicts de campo ao trocar `options` por `options_ref`.
2. Em `maquinas/views_modules/prontuario.py`:
   - Em `_render_prontuario_react` e em `ProntuarioSalvarApiView.post` (quando `ok=True`), passar o `catalogo_base` produzido pelo mesmo `_ContextoSerializacaoMateriais` da requisição (ou usar um helper dedicado `serializar_prontuario_completo_http(...)` / parâmetro opcional `compactar_opcoes: bool = False`) para aplicar `compactar_opcoes_payload_prontuario` sem nenhuma query extra.
   - Deixar `serializar_prontuario_completo` e `salvar_secao_prontuario` retornando `campo["options"]` preenchido por padrão para manter 100% de compatibilidade com chamadores Python e testes existentes.
3. No frontend (`frontend/src/apps/maquinas/prontuario/`):
   - **`types.ts`**:
     - Adicionar em `ProntuarioField`:
       - `options_ref?: string | null`
       - `options_extra?: FieldOption[] | null`
     - Adicionar em `ProntuarioInitialData`:
       - `catalogo_materiais?: Record<string, FieldOption[]>`
   - **`helpers.ts`**:
     - Criar `resolverOpcoesCampo(field: Pick<ProntuarioField, 'options' | 'options_ref' | 'options_extra'> | null | undefined, catalogoMateriais?: Record<string, FieldOption[]>): FieldOption[]`:
       - Se `field.options` vier preenchido (array não nulo), retorna `field.options`.
       - Caso contrário, busca `base = (field.options_ref && catalogoMateriais?.[field.options_ref]) || []` e mescla `field.options_extra || []` sem duplicar `value`.
   - **`MaquinaProntuarioApp.tsx`**:
     - Criar estado `catalogoMateriais` inicializado com `initialData.catalogo_materiais || {}`.
     - Em `atualizarTabsNoEstado` (e nas chamadas onde `data` volta de `api_salvar_secao`), fazer merge de `data.catalogo_materiais` em `catalogoMateriais` (`setCatalogoMateriais((prev) => ({ ...prev, ...novosCatalogos }))`).
     - Passar `catalogoMateriais` como prop para `BobinagemView` e `EditarSecaoModal`.
   - **`BobinagemView.tsx` e `EditarSecaoModal.tsx`**:
     - Substituir o uso direto de `field.options` em campos de material por `resolverOpcoesCampo(field, catalogoMateriais)` (inclusive ao montar `opcoesIsoPrincipal` passado para `ProcessoImpregnacaoSecao`).
     - Conferir se há qualquer outro componente do prontuário (`FabricacaoView.tsx`, `SecoesProntuarioView.tsx`, `helpers.ts`) lendo `field.options` diretamente em campos de material; se houver, atualizar para usar `resolverOpcoesCampo`.

### Etapa 4 — Testes automatizados, medição e documentação

1. **Testes focados em `materiais` (`materiais/tests.py`)**:
   - Criar teste garantindo que acessar `obj.instancia_especifica` em instâncias obtidas diretamente de `Isolacao.objects`, `Fita.objects`, `ResinaVerniz.objects` e `Condutor.objects` executa **0 queries SQL** (`with self.assertNumQueries(0):`) e retorna o próprio objeto (`is obj`).
   - Garantir que `Material.objects.get(pk=...)` (sem `select_related`) continua resolvendo a subclasse concreta corretamente, e que `Material.objects.select_related(*RELACOES_SELECT_RELATED).get(pk=...)` resolve com **0 queries extras**.
2. **Testes focados em `maquinas` (`maquinas/tests.py`)**:
   - Criar teste `ProntuarioPerformanceSerializacaoTests`:
     - Cria máquina `barra_roebel` com vários materiais (`Condutor`, `Isolacao`, `Fita`, `ResinaVerniz`, `MaterialAuxiliar`, etc., incluindo 1 material inativo já selecionado) e registros de `AptidaoTecnicaMaterial`.
     - Mede a contagem de queries de `serializar_prontuario_completo(maq, "dados_gerais")` usando `CaptureQueriesContext(connection)` e comprova:
       - Ausência de explosão N+1 (contagem total reduzida e independente da quantidade de materiais cadastrados — ex.: adicionar mais 20 `Isolacao` + 20 `AptidaoTecnicaMaterial` **não** aumenta o número de queries!).
       - Preservação de material inativo selecionado (`display` com `"(Inativo — seleção atual)"` e presente em `options`).
       - Preservação do status de aptidão (`aptidao_status`, `aptidao_motivo`) idêntico antes/depois do pré-carregamento.
     - Testa `compactar_opcoes_payload_prontuario` e o GET real na view `maquinas:home` + POST na `maquinas:api_prontuario_salvar`, comprovando:
       - `catalogo_materiais` presente e deduplicado no payload HTTP, contendo exclusivamente materiais elegíveis da base (`incluir_atual_id=None`).
       - Campos de material recebem `options_ref` e `options: null`, preservando em `options_extra` tanto eventual material inativo atual quanto eventual material **ativo** incompatível com a restrição do contexto (ex.: `Isolacao(ativo=True, adesivado=True)` salvo em `protecao_forma_sem_adesivo` no Topo aparece em `options_extra` do Topo, **não** entra em `catalogo_materiais` e **não** aparece nas opções resolvidas do Fundo).
       - Campos de seleção simples (ex.: `protecao_condutiva_tipo`, `processo_impregnacao`, `tipo_bobina`) mantêm `options` inline inalterado.
3. **Execução de validação (política de `AGENTS.md`)**:
   - Rodar testes focados em SQLite (`USE_POSTGRES='0'`):
     - Novos testes de `materiais/tests.py` + `SelecaoMaterialServiceApiTests` + `AptidaoTecnicaMaterialTests`.
     - Novos testes de `maquinas/tests.py` + `FiltroFinalidadeMaquinasTests` + `ProcessoImpregnacaoProntuarioTests`.
   - Frontend: executar `npx tsc --noEmit` e **um único** build oficial do Vite (`npm run build`).
   - **Medição comparativa no PostgreSQL (antes × depois)**:
     - Reexecutar a medição usando **a mesma máquina `barra_roebel` já inicializada** e **o mesmo método de medição** em transação somente leitura (`SET TRANSACTION READ ONLY` com rollback ao final), conferindo as metas de **< 50 queries**, **< 300 ms** na serialização e **redução de ~60–65% no JSON HTTP (~1,2–1,4 MB)**.
     - **Atenção sobre gravações implícitas no GET**: `maquinas/prontuario/comuns.py` (`_obter_ou_criar_bobinagem`) e `_serializar_aba` usam `get_or_create` e podem gravar `n_transposicao` quando ausente. Portanto, a medição em transação somente leitura no PostgreSQL só se aplica a máquinas já inicializadas; caso seja necessário medir máquinas com registros ausentes, usar uma cópia da base ou o banco de testes (nunca gravar na base real durante profiling).
   - Como `Material.instancia_especifica` é um método compartilhado usado por mais de 1 app (`materiais`, `maquinas`, `calculos`, `orcamento`), **perguntar explicitamente ao usuário**, após os testes focados passarem, se deseja rodar a suíte completa de regressão dos apps afetados.
4. **Documentação permanente (revisão única ao concluir)**:
   - Atualizar uma única vez `sistema_geradores/instrucoes/materiais.md` (registrando o short-circuit de `Material.instancia_especifica` sem query extra em subclasses concretas) e `sistema_geradores/instrucoes/maquinas.md` (registrando o cache por requisição, o pré-carregamento em lote de `AptidaoTecnicaMaterial` e a compactação HTTP via `catalogo_materiais`/`options_ref` + `resolverOpcoesCampo`).
