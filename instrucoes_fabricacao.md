# Plano Detalhado de Implementação — Reestruturação de Fabricação, Ferramentas e Bobinagem (Prontuário, Cálculos e Orçamento)

## 1. Objetivo e Visão Integrada

Reformular de forma coordenada os três aplicativos diretamente ligados à especificação, cálculo e orçamentação de bobinas/barras estatóricas:

1. **Prontuário de Máquinas (`maquinas` + `cadastros` + `materiais`)**:
   - Separar a atual aba única `Bobinagem` em **duas abas**:
     - **`Fabricação`**: dividida em duas sub-abas selecionáveis (**`Fabricação`** | **`Ferramentas`**) e estruturada nas **16 etapas produtivas reais da oficina**.
     - **`Bobinagem`**: concentra todos os **campos restantes** de `MateriaisBobinagemRoebel` (que serão refinados em etapa futura), mantendo 100% de edição, cálculo e salvamento.
   - Registrar ferramentas de processo (`FerramentasFabricacao`) com cálculo automático de **Etiquetas** (Etapa 3) e **Lixas** (Etapa 5), além de lista dinâmica multi-tamanho para **Barra roscada** e **Porca** na Etapa 10 (mesmo padrão de `CalcoRanhura`).
2. **App `calculos` (Motor de Cálculo + Exportação Excel + Página React)**:
   - Adicionar cálculo separado de **Armalon sem adesivo** (Etapa 4, usando dimensões da barra/bobina **sem isolação principal**) mantendo **Armalon adesivado** (Etapa 10, usando dimensões **com isolação**).
   - Separar completamente as variáveis e os cálculos de **Resina para consolidação** (Etapa 4, sem nome comercial `"Iso 3004 A/B"`) e **Tinta** (Etapa 14, exibida apenas como `"Tinta"`), mantendo dois cálculos independentes mesmo que compartilhem inicialmente a mesma estrutura de fórmula.
   - Unificar **Cadarço de fibra de vidro / Fita de acabamento** sem perder dados legados.
   - **Corrigir a contabilização e exibição de sistemas químicos bicomponentes (2+ componentes)** em **todas** as aplicações de resinas, vernizes, tintas e massas (não apenas em `Massa condutiva`).
   - **Corrigir todos os caracteres UTF-8 corrompidos (`?`)** nos arquivos Python e React do app `calculos`.
   - Atualizar os cards e a organização visual da página de Cálculos + exportação Excel.
3. **App `orcamento` (Modelos, Catálogo/Escopo, Custos, Serviço do Editor e Página React)**:
   - Alinhar o catálogo de setores/itens, entrada de dados, simulação, custos e resultados à nova separação **`Fabricação` (Fabricação / Ferramentas) × `Bobinagem`** e às novas variáveis (`Armalon sem adesivo`, `Tinta`, `Lâmina Silfoscoper`, unificação `Cadarço / Fita de acabamento`, rótulos sem `"Iso 3004"`, e ferramentas das etapas).
   - Garantir **retrocompatibilidade total** com orçamentos já salvos no banco (`escopo_setores`, `escopo_itens`, `fita_acabamento`, `consolidacao_condutores`).

---

## 2. Regras de Arquitetura, Segurança e Compatibilidade

Antes de alterar qualquer arquivo:

1. Leia a documentação de referência atual em `instrucoes/maquinas.md`, `instrucoes/calculos.md`, `instrucoes/orcamento.md` e `instrucoes/materiais.md`.
2. Inspecione `maquinas/prontuario/calcos_ranhura.py` e o editor de calços no frontend do Prontuário para replicar exatamente o mesmo padrão modular na Etapa 10 (múltiplos tamanhos de Barra roscada e Porca).
3. Rode `git status --short` dentro de `sistema_geradores/` e **preserve** todas as alterações pré-existentes na árvore de trabalho.
4. **Arquitetura modular obrigatória**:
   - Views finas; lógica de negócio em serviços dedicados (`maquinas/prontuario/fabricacao.py`, `calculos/calculos/quimicos.py`, etc.).
   - Componentes React pequenos e coesos; sem duplicar estado derivado nem transformar componentes existentes em monolitos.
5. **Migrações estritamente aditivas**:
   - Nunca remover ou renomear destrutivamente colunas já existentes (`fita_acabamento`, `consolidacao_condutores`, `isolacao_antiaderente`, etc.).
   - Todos os novos campos em `cadastros` e `orcamento` devem aceitar `null=True, blank=True` ou ter `default` seguro.
   - **Não** rodar `migrate` diretamente no banco de desenvolvimento; validar migrações e testes usando banco temporário (`$env:USE_POSTGRES='false'`).
6. **Preservação de rotas existentes**:
   - Manter `/maquinas/<id>/bobinagem/` funcionando e adicionar `/maquinas/<id>/fabricacao/`.
   - Manter todas as chaves de API/payload antigas que possam ser lidas por registros salvos ou testes existentes.

---

## 3. Mapa Definitivo das Abas e das 16 Etapas Produtivas

### 3.1 Aba `Fabricação` — Sub-abas `Fabricação` | `Ferramentas`

Regra geral: quando o item não for explicitamente marcado como `Ferramentas`, pertence à sub-aba **Fabricação**.

| # | Etapa | Sub-aba **Fabricação** (materiais / insumos) | Sub-aba **Ferramentas** (apoio / controle) |
| :-: | --- | --- | --- |
| 1 | **Corte de condutores + Limpeza de pontas** | • **Condutor / Cobre** (`condutor`, cálculo atual)<br>• **Fita crepe** *(placeholder — adicionar depois)*<br>• **Escova rotativa** *(placeholder — adicionar depois)*<br>• **Fita poliéster** *(placeholder — adicionar depois)* | *(somente fabricação)* |
| 2 | **Montagem de barras** | • **Isolação da panqueca** (`isolacao_panqueca` + `sobreposicao_iso_panqueca` — Multiespiras)<br>• **Isolação entre espiras / Transposição** (`isolacao_condutores` + `comprimento_transposicao_mm` e `n_transposicao` em Roebel)<br>• **Isolação entre colunas** (`isolacao_entre_colunas` — Roebel) | — |
| 3 | **Identificação** | — | • **Etiquetas** *(cálculo automático: **`1` por barra** em Roebel ou **`1` por bobina** em Multiespiras; override manual opcional)* |
| 4 | **Cura dos condutores** | • **Resina para consolidação** (`consolidacao_condutores`; rótulo limpo sem `"Iso 3004 A/B"`; cálculo independente com explosão bicomponente)<br>• **Armalon sem adesivo** (novo FK `protecao_forma_sem_adesivo`; cálculo de manta antiaderente usando dimensões **sem isolação principal**: `largura_feixe_mm × altura_feixe_reta_mm`) | • **Pote plástico** *(campo numérico de qtd)*<br>• **Barra roscada** *(campo numérico de qtd)*<br>• **Porca** *(campo numérico de qtd)*<br>• **Formas** *(campo numérico de qtd)*<br>*(apenas campos criados para registro por enquanto)* |
| 5 | **Acabamento dos condutores pós-cura** | — | • **Gabarito** *(usuário escolhe quantidade; sem seleção de material por enquanto)*<br>• **Lixas** *(cálculo automático: **`1` por barra** em Roebel ou **`2` por bobina** em Multiespiras; override manual opcional; sem seleção de material por enquanto)* |
| 6 | **Conferência dos dimensionais após a cura** | — | • **Gabarito** *(campo numérico de qtd)* |
| 7 | **Isolação das barras** | • **Fita prepreg / Isolação principal** (`isolacao_principal` + `sobreposicao_iso_principal`, cálculo atual) | — |
| 8 | **Conferência dos dimensionais antes da cura** | *(em branco por enquanto — manter card/etapa visível indicando etapa sem materiais definidos)* | — |
| 9 | **Preparação para cura** | *(em branco por enquanto)* | — |
| 10 | **Cura da isolação** | • **Armalon adesivado** (`isolacao_antiaderente`; cálculo de manta antiaderente usando dimensões **da bobina isolada**: `largura_barra_isolada_mm × altura_barra_isolada_reta_mm`)<br>• **Desmoldante** *(placeholder — em branco por enquanto)* | • **Barra roscada** *(lista dinâmica multi-tamanho no padrão `CalcoRanhura`: bitola/tamanho, comprimento opcional e quantidade)*<br>• **Porca** *(lista dinâmica multi-tamanho no padrão `CalcoRanhura`: bitola/tamanho e quantidade)* |
| 11 | **Conferência de dimensionais após a cura** | — | • **Gabarito** *(campo numérico de qtd)* |
| 12 | **Acabamento pós-cura** | — | • **Lixa** *(campo numérico de qtd)* |
| 13 | **Conferência dos dimensionais** | *(em branco por enquanto)* | — |
| 14 | **Supressão de corona — Condutiva e Semicondutiva** | • **Verniz / Fita condutiva** (`protecao_condutiva_tipo`, `verniz_condutivo`, `fita_condutiva`, cálculo atual + explosão bicomponente no verniz)<br>• **Verniz / Fita semicondutiva** (`protecao_semicondutiva_tipo`, `verniz_semicondutivo`, `fita_semicondutiva` + parâmetros, cálculo atual)<br>• **Cadarço de fibra de vidro / Fita de acabamento** *(campo unificado em `cadarco_fibra_vidro` com fallback de leitura para `fita_acabamento`)*<br>• **Resina de acabamento** (`resina_acabamento`, cálculo atual + explosão bicomponente)<br>• **Tinta** *(novo FK independente `tinta_acabamento`; rótulo estritamente **`"Tinta"`** sem nome comercial; cálculo próprio independente `resultado_tinta` com explosão bicomponente)* | — |
| 15 | **Ensaios** | *(em branco por enquanto)* | — |
| 16 | **Acabamento** | • **Vareta Silfoscoper** (`material_solda`, cálculo atual)<br>• **Lâmina Silfoscoper** *(novo FK `lamina_solda`, sem cálculo automático ainda)* | — |

### 3.2 Aba `Bobinagem` (campos restantes)

Todos os campos restantes de `MateriaisBobinagemRoebel` permanecem organizados na aba `Bobinagem` (com edição, salvamento e cálculo preservados até definição futura):

- **Resinas e massas:** `resina_impregnacao`, `massa_enchimento`, `massa_condutiva`.
- **Fitas, proteções e amarração:** `fita_sacrificio`, `termorretratil`, `pavio_central` (Roebel), `aros_amarracao`.
- **Componentes de montagem no estator:** `calcos_radiais`, `calcos_tangenciais`, `conexoes`, `barramentos_ligacao`, `cunhagem`, `sensor`.
- **Parâmetros globais de cálculo:** `sobressalente_bobinas`, `coeficiente_seguranca_bobinas` (mantidos em fonte única de verdade e sincronizados entre as abas `Fabricação` e `Bobinagem`).

---

## 4. Plano de Execução por Fases

---

### FASE 1 — Modelagem, Migrações, Sincronização e Finalidades (`cadastros`, `orcamento`, `materiais`)

#### Tarefa 1.1 — Evolução de modelos em `cadastros/models.py`
1. Em **`MateriaisBobinagemRoebel`**, adicionar os 3 campos FKs aditivos:
   - `protecao_forma_sem_adesivo = models.ForeignKey("materiais.Isolacao", on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="Armalon sem adesivo")`
   - `tinta_acabamento = models.ForeignKey("materiais.ResinaVerniz", on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="Tinta")`
   - `lamina_solda = models.ForeignKey("materiais.MaterialSolda", on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="Lâmina Silfoscoper")`
   - Atualizar `verbose_name` de:
     - `consolidacao_condutores` → `"Resina para consolidação"` (remover menção fixa a `"Iso 3004 A/B"`).
     - `isolacao_antiaderente` → `"Armalon adesivado"`.
     - `cadarco_fibra_vidro` → `"Cadarço de fibra de vidro / Fita de acabamento"`.
2. Criar o modelo **`FerramentasFabricacao`** (`OneToOneField(Maquina, on_delete=models.CASCADE, related_name="ferramentas_fabricacao")`):
   - Etapa 3 (Identificação): `etiquetas_qtd_manual = models.PositiveIntegerField("Etiquetas (ajuste manual)", null=True, blank=True)`
   - Etapa 4 (Cura dos condutores):
     - `cura_cond_pote_plastico_qtd = models.PositiveIntegerField("Pote plástico (qtd.)", null=True, blank=True)`
     - `cura_cond_barra_roscada_qtd = models.PositiveIntegerField("Barra roscada (qtd.)", null=True, blank=True)`
     - `cura_cond_porca_qtd = models.PositiveIntegerField("Porca (qtd.)", null=True, blank=True)`
     - `cura_cond_formas_qtd = models.PositiveIntegerField("Formas (qtd.)", null=True, blank=True)`
     - `cura_cond_observacoes = models.CharField("Observações cura condutores", max_length=250, blank=True, default="")`
   - Etapa 5 (Acabamento pós-cura condutores):
     - `acab_cond_gabarito_qtd = models.PositiveIntegerField("Gabarito (qtd.)", null=True, blank=True)`
     - `acab_cond_lixas_qtd_manual = models.PositiveIntegerField("Lixas (ajuste manual)", null=True, blank=True)`
   - Etapa 6 (Conferência após cura condutores):
     - `conf_cura_cond_gabarito_qtd = models.PositiveIntegerField("Gabarito (qtd.)", null=True, blank=True)`
   - Etapa 11 (Conferência após cura isolação):
     - `conf_cura_iso_gabarito_qtd = models.PositiveIntegerField("Gabarito (qtd.)", null=True, blank=True)`
   - Etapa 12 (Acabamento pós-cura isolação):
     - `acab_iso_lixa_qtd = models.PositiveIntegerField("Lixa (qtd.)", null=True, blank=True)`
   - Timestamps: `atualizado_em = models.DateTimeField(auto_now=True)`.
3. Criar o modelo **`FixacaoCuraIsolacao`** (`ForeignKey(FerramentasFabricacao, on_delete=models.CASCADE, related_name="fixacoes_cura_isolacao")`) para a **Etapa 10**, seguindo o padrão de `CalcoRanhura`:
   - `TIPO_CHOICES = [("barra_roscada", "Barra roscada"), ("porca", "Porca")]`
   - `tipo = models.CharField("Tipo", max_length=20, choices=TIPO_CHOICES)`
   - `tamanho = models.CharField("Tamanho / Bitola", max_length=60)` (ex.: `M10`, `M12`, `3/8"`, `1/2"`)
   - `comprimento_mm = models.DecimalField("Comprimento (mm)", max_digits=8, decimal_places=2, null=True, blank=True)`
   - `quantidade = models.PositiveIntegerField("Quantidade")`
   - `ordem = models.PositiveSmallIntegerField("Ordem", default=0)`
   - `Meta.ordering = ["tipo", "ordem", "id"]`
4. Gerar migração aditiva de `cadastros` (`python manage.py makemigrations cadastros`).

#### Tarefa 1.2 — Evolução de modelos em `orcamento/models.py`
1. Em **`MateriaisOrcamentoRoebel`**, adicionar os mesmos 3 FKs aditivos:
   - `protecao_forma_sem_adesivo` (`ForeignKey("materiais.Isolacao", null=True, blank=True, on_delete=models.PROTECT, related_name="+")`)
   - `tinta_acabamento` (`ForeignKey("materiais.ResinaVerniz", null=True, blank=True, on_delete=models.PROTECT, related_name="+")`)
   - `lamina_solda` (`ForeignKey("materiais.MaterialSolda", null=True, blank=True, on_delete=models.PROTECT, related_name="+")`)
2. Em **`Orcamento`** (ou em modelo filho `FerramentasOrcamento` + `FixacaoCuraOrcamento` espelhando `FerramentasFabricacao` / `FixacaoCuraIsolacao`):
   - Adicionar suporte persistente para as ferramentas de fabricação e para a lista multi-tamanho de Barra roscada e Porca da Etapa 10 no orçamento (ex.: `ferramentas_fabricacao = models.JSONField(default=dict, blank=True)` em `Orcamento` **ou** modelos relacionais `FerramentasOrcamento` e `FixacaoCuraOrcamento` — preferir modelos relacionais se o padrão do app já for normalizado, ou `JSONField` estruturado com validação em `editor_service.py` alinhado ao padrão já adotado por `itens_manuais` em `Orcamento`).
   - Documentar claramente o schema escolhido em `orcamento/models.py` e no serviço do editor.
3. Gerar migração aditiva de `orcamento` (`python manage.py makemigrations orcamento`).

#### Tarefa 1.3 — Sincronização de materiais (`cadastros/services/bobinagem_sync.py`)
1. Adicionar `"protecao_forma_sem_adesivo"`, `"tinta_acabamento"` e `"lamina_solda"` a `CAMPOS_MATERIAIS_DIRETOS` para sincronização consistente entre `unica` ↔ `topo` / `fundo`.
2. Garantir que a cópia/sincronização preserve `fita_acabamento` legado sem sobrescrever com `None` caso `cadarco_fibra_vidro` ainda não tenha sido salvo.

#### Tarefa 1.4 — Finalidades de materiais (`materiais/services/finalidades_service.py`)
1. Atualizar `MAPA_FINALIDADES_CAMPO_TECNICO`, `FINALIDADES_POR_LISTA_ISOLACAO` e `FINALIDADES_POR_LISTA_FITA`:
   - **`protecao_forma_sem_adesivo`** (lista `mat_protecao_forma_sem_adesivo`): aceitar finalidade `desmolde` (e, quando o modelo `Isolacao` possuir atributo de adesivo/flag ou especificação compatível, priorizar/filtrar materiais sem adesivo sem bloquear cadastros que ainda não tenham essa diferenciação preenchida).
   - **`isolacao_antiaderente`** (lista `mat_iso_antiaderente`): manter finalidade `desmolde` (rótulo `"Armalon adesivado"`).
   - **`cadarco_fibra_vidro`** (listas `mat_cadarco` / `mat_fita_acabamento`): **unificar** as finalidades aceitas para `frozenset({"cadarco", "acabamento"})`, permitindo selecionar tanto cadarço de fibra de vidro quanto fita de acabamento no campo unificado.
   - **`tinta_acabamento`** (lista `mat_tinta` / `mat_tinta_acabamento`): manter compatível com `ResinaVerniz` de pintura/acabamento/consolidação (`resina_verniz`, `tinta`, `acabamento`, `consolidacao` conforme choices de `ResinaVerniz.tipo` / `finalidades`).
   - **`lamina_solda`** (lista `mat_lamina_solda`): listar `MaterialSolda` compatível com lâmina/silfoscoper (sem bloquear cadastros existentes enquanto a taxonomia de soldas for refinada).

---

### FASE 2 — Motor de Cálculo, Explosão Bicomponente e Correção de Encoding (`calculos/`)

#### Tarefa 2.1 — Novo módulo compartilhado `calculos/calculos/quimicos.py`
Criar um serviço único e testável para eliminar a divergência entre `Massa condutiva` e as demais resinas/vernizes/tintas:

1. Implementar **`parsear_proporcao_mistura(proporcao: str) -> list[Decimal]`**:
   - Aceitar formatos como `"100:40"`, `"100:35:10"`, `"2 : 1"`, `"100/40"`, ignorando espaços e vírgula decimal (`"100,0:40,0"`).
   - Retornar lista vazia se inválido ou com menos de 2 partes positivas.
2. Implementar **`explodir_componentes_quimico(material, kg_total: Decimal, kg_total_margem: Decimal, embalagem_padrao_kg: Decimal | None = None) -> list[dict]`**:
   - **Caso 1 — Material possui `componentes_mistura` cadastrados** (relação `ResinaVerniz.componentes_mistura` com `ComponenteMistura`):
     - Calcular soma das partes (`soma_partes`).
     - Para cada componente `c`:
       - `fracao = c.partes_peso / soma_partes`
       - `kg_comp = kg_total * fracao`
       - `kg_comp_margem = kg_total_margem * fracao`
       - `emb_kg = c.componente.quantidade_embalagem` (se `> 0`) senão `None`
       - `embalagens_total = ceil(kg_comp / emb_kg)` (se `emb_kg` existir)
       - `embalagens_total_margem = ceil(kg_comp_margem / emb_kg)` (se `emb_kg` existir)
       - Retornar dict com `material_id`, `codigo_material`, `nome`, `papel`, `partes_peso`, `percentual`, `kg_total`, `kg_total_margem`, `embalagem_kg`, `embalagens_total`, `embalagens_total_margem`, `origem="componentes_mistura"`.
   - **Caso 2 — Fallback quando `componentes_mistura` está vazio, mas `material.proporcao_mistura` está preenchida** (ex.: `"100:40"`):
     - Gerar componentes sintéticos (`Componente A`, `Componente B`, `Componente C`...) a partir de `parsear_proporcao_mistura(material.proporcao_mistura)`, com `partes_peso`, `percentual`, `kg_total`, `kg_total_margem`, `papel="resina"` (1º) / `"endurecedor"` (2º) / `"aditivo"` (demais) e `origem="proporcao_mistura"`.
     - Se houver 2 partes e o `material.nome` contiver `" + "` (ex.: `"Araldite CY5538 + Aradur HY2123"`), usar os nomes divididos como sugestão de rótulo dos componentes (`Araldite CY5538`, `Aradur HY2123`), mantendo `material_id=None` para não quebrar precificação por ID inexistente.
   - **Caso 3 — Monocomponente**: retornar `[]`.
3. Atualizar **`_explodir_sistema_componentes`** em `calculos/calculos/roebel_ondulada.py` e `calculos/calculos/bobina_multiespira.py` para delegar diretamente a `explodir_componentes_quimico(...)`.
4. Corrigir **`massa_condutiva`** em `roebel_ondulada.py` e `bobina_multiespira.py`:
   - Substituir o hardcode `100:40` (`Decimal("1.0")` / `Decimal("0.4")`) quando o material de `massa_condutiva` possuir `componentes_mistura` ou `proporcao_mistura` definidos: calcular `total_kg` e derivar `componentes = explodir_componentes_quimico(...)`, preenchendo `comp_a_kg_total`, `comp_b_kg_total`, `comp_a_kg_margem`, `comp_b_kg_margem` a partir dos dois primeiros componentes (mantendo `100:40` apenas como fallback default quando nenhum material/proporção estiver cadastrado).
5. Garantir que **todos** os resultados químicos retornem `componentes` e `proporcao_mistura`:
   - `resultado_resina_consolidacao` (Resina para consolidação — Etapa 4)
   - `resultado_tinta` (Tinta — Etapa 14)
   - `resultado_verniz_condutivo` (Etapa 14)
   - `resultado_resina_f` (Resina de acabamento — Etapa 14)
   - `resultado_resina_cy` (Resina de impregnação — Bobinagem)
   - `resultado_massa_condutiva` (Massa condutiva — Bobinagem)

#### Tarefa 2.2 — Separação de variáveis e cálculos independentes (`consolidacao_condutores` vs. `tinta_acabamento`)
1. Em **`calculos/calculos/roebel_ondulada.py`** (`BarraRoebelOndulada`):
   - **Resina para consolidação (`consolidacao_condutores`)**:
     - Usar `resultado_resina_consolidacao` e incluir `rotulo: "Resina para consolidação"`.
     - Parâmetros próprios: `resina_consolidacao_gramas_barra` (default `Decimal("40")`), `emb_resina_consolidacao_kg` (de `consolidacao_condutores.quantidade_embalagem` ou default `Decimal("5")`).
     - Incluir `componentes` via `explodir_componentes_quimico`.
   - **Tinta (`tinta_acabamento`) — variável e método totalmente independentes**:
     - Receber `tinta_acabamento=None` e `tinta_gramas_barra=None` no `__init__`.
     - Implementar `calcular_tinta()` retornando `resultado_tinta` com campos:
       - `gramas_barra` (default `Decimal("30")`), `kg_total`, `kg_total_margem`, `embalagem_kg` (de `tinta_acabamento.quantidade_embalagem` ou default `Decimal("5")`), `embalagens_total`, `embalagens_total_margem`, `proporcao_mistura`, `componentes`, `material`, `rotulo: "Tinta"`.
     - Garantir que alterar `tinta_gramas_barra` ou `tinta_acabamento` **não** altere `resultado_resina_consolidacao` e vice-versa.
2. Em **`calculos/calculos/bobina_multiespira.py`** (`BobinaMultiespira`):
   - Mesma separação completa:
     - `consolidacao_condutores` → `resultado_resina_consolidacao` (`gramas_bobina` default `Decimal("60")`, rótulo `"Resina para consolidação"`).
     - `tinta_acabamento` → `resultado_tinta` (`tinta_gramas_bobina` default `Decimal("60")`, rótulo `"Tinta"`, embalagem e `componentes`).

#### Tarefa 2.3 — Armalon sem adesivo (Etapa 4) vs. Armalon adesivado (Etapa 10)
1. Em **`BarraRoebelOndulada`** (`calculos/calculos/roebel_ondulada.py`):
   - Receber `protecao_forma_sem_adesivo=None` no `__init__`.
   - Implementar `calcular_protecao_forma_sem_adesivo()` reutilizando **`calcular_manta_antiaderente(...)`** de `calculos/calculos/armalon.py`, passando:
     - `largura_mm = largura_feixe_mm` (largura **sem** isolação principal)
     - `altura_mm = altura_feixe_reta_mm` (altura **sem** isolação principal)
     - mesmo comprimento de tira da barra (`comprimento_barra_sem_pontas_mm`), `n_pecas`, `coef_seguranca` e dimensões do rolo do material `protecao_forma_sem_adesivo`.
   - Manter `calcular_armalon()` (Armalon adesivado — Etapa 10) usando `largura_barra_isolada_mm × altura_barra_isolada_reta_mm`.
   - Expor `resultado_protecao_forma_sem_adesivo` e `protecao_forma_sem_adesivo` no retorno de `calcular_tudo()`.
2. Em **`BobinaMultiespira`** (`calculos/calculos/bobina_multiespira.py`):
   - Receber `protecao_forma_sem_adesivo=None` no `__init__`.
   - Implementar `calcular_protecao_forma_sem_adesivo()` reutilizando `calcular_manta_antiaderente(...)` com `largura_feixe_mm × altura_feixe_reta_mm` (sem isolação principal), mesmo comprimento por perna e `pernas_por_peca = 2`.
   - Manter `calcular_armalon()` (Armalon adesivado) usando `largura_barra_isolada_mm × altura_barra_isolada_reta_mm`.
   - Expor `resultado_protecao_forma_sem_adesivo` e `protecao_forma_sem_adesivo` no retorno de `calcular_tudo()`.

#### Tarefa 2.4 — Consolidação no `calculos/calculos/compilador.py`
1. Em **`CompiladorCalculos`** e **`CompiladorCalculosOrcamento`**:
   - Passar `protecao_forma_sem_adesivo = mat.protecao_forma_sem_adesivo` e `tinta_acabamento = mat.tinta_acabamento` para `BarraRoebelOndulada` e `BobinaMultiespira`.
   - Para `fita_fibra_vidro` (unificação `cadarco_fibra_vidro` / `fita_acabamento`): usar `mat.cadarco_fibra_vidro or mat.fita_acabamento` (garantindo que registros legados com apenas `fita_acabamento` continuem calculando normalmente).
   - Adicionar ao dicionário `consolidado`:
     - `protecao_forma_sem_adesivo_metros_total`, `protecao_forma_sem_adesivo_metros_margem`, `protecao_forma_sem_adesivo_rolos_total`, `protecao_forma_sem_adesivo_rolos_margem`
     - `tinta_kg_total`, `tinta_kg_margem`, `tinta_embalagens_total`, `tinta_embalagens_margem`, `tinta_componentes`
     - `verniz_condutivo_componentes` (corrigindo a ausência atual no consolidado!)
     - Garantir soma correta de `embalagens_total` / `embalagens_total_margem` dentro de `_somar_componentes_lista(...)`.

#### Tarefa 2.5 — Atualização da Exportação Excel (`calculos/services/lista_materiais_excel.py`)
1. Atualizar `ESPECIFICACOES`:
   - Incluir `{"designacao": "Armalon sem adesivo", "familia": "isolacao", "material": "protecao_forma_sem_adesivo", "resultado": "resultado_protecao_forma_sem_adesivo", "calculado": "metros_total", "margem": "metros_total_margem", "unidade": "m"}`.
   - Renomear `"Manta antiaderente (Armalon)"` → `"Armalon adesivado"`.
   - Renomear `"Consolidação de condutores (Iso 3004)"` → `"Resina para consolidação"`.
   - Renomear `"Resina / tinta de acabamento (F)"` → `"Resina de acabamento"`.
   - Incluir `{"designacao": "Tinta", "familia": "quimico", "material": "tinta_acabamento", "resultado": "resultado_tinta", "calculado": "kg_total", "margem": "kg_total_margem", "unidade": "kg"}`.
   - Renomear `"Fibra de vidro / acabamento"` → `"Cadarço de fibra de vidro / Fita de acabamento"`.
2. Verificar que a explosão de `componentes` (linhas 78–95 de `lista_materiais_excel.py`) gera automaticamente uma linha por componente (ex.: Componente A e Componente B) para todas as resinas/tintas bicomponentes.

#### Tarefa 2.6 — Correção de caracteres `?` (UTF-8 corrompido) no backend de `calculos`
Inspecionar e corrigir **todas** as ocorrências de `?` por perda de acentuação em `calculos/`:
- `calculos/calculos/bobina_multiespira.py`: linha 573 (`sobreposi??o da isola??o` → `sobreposição da isolação`).
- `calculos/calculos/roebel_ondulada.py`: linhas 94, 95, 355, 559, 561, 563 (`Isola??o`, `transposi??o`, `transposi??es`, `n?o` → versões acentuadas em UTF-8).
- `calculos/calculos/visualizacao_bobinagem.py`: linha 539 (`n?o h? folga lateral vis?vel` → `não há folga lateral visível`).
- `calculos/tests.py`: linhas 76 e 217 (`transposi??o`, `Isola??o`).
- Executar busca global por `\?\?|[a-zA-Z]\?[a-zA-Z]` em `calculos/` e `frontend/src/apps/calculos/` para garantir **zero** caracteres corrompidos remanescentes.

---

### FASE 3 — Reformulação da Página do App `calculos` (Backend + React)

#### Tarefa 3.1 — Backend de `calculos/services/calculos_service.py` e `calculos/views.py`
1. Em `CalculosMaquinaService`:
   - Carregar os novos materiais do prontuário (`protecao_forma_sem_adesivo`, `tinta_acabamento`, `lamina_solda`) e aplicar fallback `cadarco_fibra_vidro or fita_acabamento`.
   - Expor resumo de **Ferramentas de fabricação calculadas** da máquina selecionada (reutilizando o helper de `maquinas/prontuario/fabricacao.py` para Etiquetas e Lixas + lista de fixações da Etapa 10 quando preenchidas) no payload JSON de `_montar_payload_calculos`.
   - Atualizar opções de simulação caso a barra de simulação exponha os novos materiais.

#### Tarefa 3.2 — Reformulação de `frontend/src/apps/calculos/MaterialCalculationCards.tsx`
1. **Corrigir todos os caracteres `?` corrompidos**:
   - Linha 417: `aplica??es` → `aplicações`
   - Linha 427: `{uso.designacao} ? {uso.lado}` → `{uso.designacao} — {uso.lado}`
   - Linha 439: `n?o est? dispon?vel... c?lculo` → `não está disponível... cálculo`
   - Linha 444: `m?tricas` / `C?lculo indispon?vel` → `métricas` / `Cálculo indisponível`
2. **Unificar exibição de sistemas bicomponentes (2+ componentes) para TODOS os químicos**:
   - Criar helper reutilizável `renderizarComponentesQuimico(resultado)` usado por:
     - `resina_consolidacao` (Resina para consolidação)
     - `tinta` (Tinta)
     - `verniz_condutivo` (Verniz condutivo)
     - `resina_f` (Resina de acabamento)
     - `resina_cy` (Resina de impregnação)
     - `massa_condutiva` (Massa condutiva)
   - Quando `Array.isArray(resultado.componentes) && resultado.componentes.length > 0`:
     - Em **BASES UTILIZADAS**: exibir `Proporção da mistura` (ex.: `100:40`) e a participação de cada componente (`nome` + partes/%).
     - Em **RESULTADO**: exibir por componente:
       - `{comp.nome} — calculado` (`kg_total` kg)
       - `{comp.nome} — recomendado` (`kg_total_margem` kg)
       - Se `comp.embalagem_kg`: `{comp.nome} — embalagens` (`embalagens_total` / `embalagens_total_margem` un. de `{embalagem_kg}` kg)
     - Manter também o **Peso total calculado** e **Peso total recomendado** do sistema.
3. **Atualizar catálogo de cards e rótulos**:
   - Adicionar card **`Armalon sem adesivo`** (`resultado_protecao_forma_sem_adesivo`, Etapa 4 — exibindo dimensões base `largura_feixe_mm × altura_feixe_reta_mm` sem isolação).
   - Atualizar rótulo de `resultado_armalon` para **`Armalon adesivado`** (Etapa 10 — exibindo dimensões isoladas `largura_barra_isolada_mm × altura_barra_isolada_reta_mm`).
   - Atualizar rótulo de `resultado_resina_consolidacao` para **`Resina para consolidação`** (sem `"Iso 3004"`).
   - Adicionar card **`Tinta`** (`resultado_tinta`, Etapa 14 — rótulo estritamente `"Tinta"`, sem nome comercial).
   - Atualizar rótulo de `resultado_resina_f` para **`Resina de acabamento`**.
   - Atualizar rótulo de `resultado_fita_fibra_vidro` para **`Cadarço de fibra de vidro / Fita de acabamento`**.
4. **Agrupamento por processo na visualização de Materiais (`CalculosApp.tsx`)**:
   - Organizar os cards de materiais em seções visuais claras: **`Fabricação`** (ordenado pelas etapas produtivas) e **`Bobinagem`** (materiais restantes), além de um card compacto opcional para **Ferramentas calculadas** (Etiquetas e Lixas), mantendo o filtro de busca/visualização simples e ágil.

---

### FASE 4 — Reformulação da Página de Prontuário de Máquinas (`maquinas/` + React)

#### Tarefa 4.1 — Novo módulo `maquinas/prontuario/fabricacao.py`
Criar serviço dedicado com responsabilidades bem isoladas:

1. **Catálogo declarativo `ETAPAS_FABRICACAO`** (lista ordenada de 1 a 16) especificando para cada etapa:
   - `numero` (1..16), `slug`, `titulo`
   - `itens_fabricacao`: lista de campos reais (`campo`, `rotulo`, `tipo`, `so_roebel`, `so_multiespiras`, `parametros_associados`, `chave_resultado`) e placeholders (`placeholder: True`, `rotulo`, `observacao: "A definir / adicionar posteriormente"`)
   - `itens_ferramentas`: lista de ferramentas da etapa (`campo`, `rotulo`, `modo: "automatico" | "manual" | "lista_fixacoes"`, `formula_descricao`)
   - `somente_fabricacao` / `em_branco` (flags claras para renderização na UI).
2. **Cálculo automático de ferramentas (`calcular_ferramentas_automaticas(maquina, ferramentas)`)**:
   - Obter `n_pecas` (nº total de barras em Roebel ou nº de bobinas em Multiespiras, considerando `sobressalente_bobinas` conforme regra do motor de cálculo — exibir claramente a base usada).
   - **Etapa 3 — Etiquetas**: `calculado = 1 * n_pecas`; `efetivo = ferramentas.etiquetas_qtd_manual if ferramentas.etiquetas_qtd_manual is not None else calculado`.
   - **Etapa 5 — Lixas (acabamento pós-cura condutores)**: `calculado = (1 * n_pecas)` em Roebel ou `(2 * n_pecas)` em Multiespiras; `efetivo = ferramentas.acab_cond_lixas_qtd_manual if ferramentas.acab_cond_lixas_qtd_manual is not None else calculado`.
3. **Serialização, validação e persistência (`serializar_ferramentas_fabricacao`, `salvar_ferramentas_fabricacao`)**:
   - Replicar o padrão de `maquinas/prontuario/calcos_ranhura.py` para `FixacaoCuraIsolacao` (Etapa 10):
     - Validar lista de itens de `barra_roscada` e `porca` (`tamanho` obrigatório quando item existe, `quantidade > 0`, `comprimento_mm > 0` quando informado).
     - Persistir atomicamente dentro de `transaction.atomic()` (substituindo/atualizando registros ordenados).
4. **Helper de listas de campos**:
   - Exportar `CAMPOS_FABRICACAO_MATERIAIS` e `CAMPOS_BOBINAGEM_RESTANTES` para garantir que a aba `Fabricação` salve apenas seus campos e a aba `Bobinagem` salve apenas os seus (sem sobrescrever/limpar os campos da outra aba ao salvar!).

#### Tarefa 4.2 — Formulários em `maquinas/forms_modules/bobinagem.py`
1. Incluir `protecao_forma_sem_adesivo`, `tinta_acabamento` e `lamina_solda` no formulário de materiais.
2. Atualizar rótulos (`Resina para consolidação`, `Tinta`, `Armalon sem adesivo`, `Armalon adesivado`, `Cadarço de fibra de vidro / Fita de acabamento`, `Vareta Silfoscoper`, `Lâmina Silfoscoper`).
3. Aplicar os filtros de finalidade de `materiais/services/finalidades_service.py` nos novos campos e no campo unificado `cadarco_fibra_vidro` (aceitando `cadarco` + `acabamento`).
4. Implementar fallback de leitura: ao inicializar o form, se `cadarco_fibra_vidro` estiver `None` e `fita_acabamento` estiver preenchido, pré-selecionar o ID de `fita_acabamento` em `cadarco_fibra_vidro`.
5. Criar formulários/subsets parciais (ou método de salvamento por escopo de aba) garantindo que salvar `Fabricação` **nunca** apague campos de `Bobinagem` e vice-versa.

#### Tarefa 4.3 — Serialização, persistência, rotas e views do Prontuário (`maquinas/`)
1. **`maquinas/urls.py`**:
   - Adicionar rota `path("<int:maquina_id>/fabricacao/", views.maquina_prontuario_fabricacao, name="fabricacao")` mantendo `path("<int:maquina_id>/bobinagem/", ..., name="bobinagem")`.
2. **`maquinas/views_modules/prontuario.py`**:
   - Adicionar view `maquina_prontuario_fabricacao` que renderiza o mesmo shell React do prontuário com `secao_inicial="fabricacao"` (e aceita POST/API de salvamento de Fabricação + Ferramentas + Fixações).
3. **`maquinas/prontuario/serializacao.py`**:
   - Incluir bloco `fabricacao` em `serializar_prontuario_completo(...)` contendo:
     - `etapas`: estrutura serializada das 16 etapas com materiais atuais, opções filtradas por finalidade, seleções legadas, placeholders e resultados dinâmicos
     - `ferramentas`: valores manuais, valores automáticos calculados (Etiquetas, Lixas) e lista `fixacoes_cura_isolacao` (separada ou tipada entre `barra_roscada` e `porca`).
   - Refinar bloco `bobinagem` para listar os campos restantes (Seção 3.2), preservando todas as opções e resultados dinâmicos.
4. **`maquinas/prontuario/bobinagem.py`**:
   - Garantir que `calcular_bobinagem_dinamico(...)` aceite e calcule em tempo real `protecao_forma_sem_adesivo` (`resultado_protecao_forma_sem_adesivo`) e `tinta_acabamento` (`resultado_tinta`), além da explosão bicomponente em todas as resinas/tintas/vernizes.
5. **`maquinas/prontuario/persistencia.py`**:
   - Implementar salvamento transacional para a aba `fabricacao` (materiais das 16 etapas + `FerramentasFabricacao` + `FixacaoCuraIsolacao`, sincronizando `unica` ↔ `topo`/`fundo` via `bobinagem_sync.py`) sem sobrescrever os campos da aba `bobinagem`.
   - Garantir que o salvamento da aba `bobinagem` atualize apenas `CAMPOS_BOBINAGEM_RESTANTES` + parâmetros globais sem sobrescrever campos da aba `fabricacao`.

#### Tarefa 4.4 — Frontend React do Prontuário (`frontend/src/apps/maquinas/prontuario/`)
1. **`types.ts`**:
   - Adicionar `"fabricacao"` ao tipo `SecaoProntuario`.
   - Definir interfaces: `SubAbaFabricacao = "fabricacao" | "ferramentas"`, `FabricacaoEtapa`, `FabricacaoItemCampo`, `FerramentasFabricacaoData`, `FixacaoCuraItem`, `ResultadoCalculoDinamico` (incluindo `resultado_protecao_forma_sem_adesivo`, `resultado_tinta` e `componentes[]`).
2. **Novo `components/FixacaoCuraEditor.tsx`** (espelhando o editor de `CalcoRanhura`):
   - Gerenciar duas listas dinâmicas na Etapa 10: **Barras roscadas** (campos: `Tamanho / Bitola`, `Comprimento (mm)` opcional, `Quantidade`) e **Porcas** (`Tamanho / Bitola`, `Quantidade`).
   - Botões `+ Adicionar tamanho`, remover linha, validação inline de campos obrigatórios e contador total de peças por tipo.
3. **Novo `components/FabricacaoView.tsx`**:
   - Cabeçalho com seletor estilo *segmented control* entre **`Fabricação`** e **`Ferramentas`** (exibindo badge com contagem de etapas preenchidas em cada sub-aba).
   - Na sub-aba **`Fabricação`**:
     - Renderizar as etapas na ordem exata de 1 a 16 (etapas exclusivas de ferramentas podem ficar ocultas ou colapsadas na sub-aba `Fabricação`, e etapas em branco 8, 9, 13, 15 exibidas de forma limpa e discreta como "Etapa sem materiais definidos por enquanto").
     - Na Etapa 2 (**Montagem de barras**), respeitar `tipo_bobina`: exibir `isolacao_panqueca` (+ sobreposição) para Multiespiras; `isolacao_condutores` (entre espiras em Multiespiras / transposição + parâmetros em Roebel); `isolacao_entre_colunas` para Roebel.
     - Na Etapa 1, exibir Condutor + placeholders discretos (Fita crepe, Escova rotativa, Fita poliéster); na Etapa 10, exibir Armalon adesivado + placeholder Desmoldante; na Etapa 16, exibir Vareta Silfoscoper + Lâmina Silfoscoper (sem card de cálculo automático para lâmina ainda).
     - Exibir cards de resultado dinâmico inline (incluindo componentes A/B quando o material químico for bicomponente).
   - Na sub-aba **`Ferramentas`**:
     - Renderizar todas as etapas que possuem ferramentas (Etapas 3, 4, 5, 6, 10, 11, 12):
       - Etapa 3 (**Identificação**): mostrar badge **"Automático: {n} un. (1 por barra/bobina)"** + campo opcional de ajuste manual.
       - Etapa 4 (**Cura dos condutores**): inputs de quantidade para Pote plástico, Barra roscada, Porca, Formas + observações.
       - Etapa 5 (**Acabamento dos condutores pós-cura**): input de quantidade para Gabarito + badge **"Automático: {n} un. (1/barra ou 2/bobina)"** para Lixas com override manual opcional.
       - Etapa 6 (**Conferência dos dimensionais após a cura**): input Gabarito.
       - Etapa 10 (**Cura da isolação**): incorporar `<FixacaoCuraEditor />` (múltiplos tamanhos de Barra roscada e Porca).
       - Etapa 11 (**Conferência de dimensionais após a cura**): input Gabarito.
       - Etapa 12 (**Acabamento pós-cura**): input Lixa.
4. **Atualizar `components/BobinagemView.tsx`**:
   - Manter apenas os campos restantes da aba `Bobinagem` (Seção 3.2), com os cards de resultado dinâmico (incluindo explosão bicomponente para `resina_impregnacao` e `massa_condutiva`).
5. **Atualizar `MaquinaProntuarioApp.tsx`**:
   - Adicionar a aba **`Fabricação`** na navegação principal logo antes de **`Bobinagem`**.
   - Compartilhar o estado de materiais e de cálculo dinâmico entre `Fabricação` e `Bobinagem` no container pai, evitando perda de edições não salvas ao alternar entre as abas.
   - Atualizar URL via `history.replaceState` ao trocar entre `/fabricacao/` e `/bobinagem/`.

---

### FASE 5 — Reformulação da Página e Motor do App `orcamento` (Backend + React)

#### Tarefa 5.1 — Catálogo e Escopo em `orcamento/escopo.py`
Preservar todos os `setor.id` e `item.id` já usados em orçamentos salvos (para zero quebra em produção) enquanto organiza o catálogo no novo modelo **`Fabricação` (Fabricação / Ferramentas) × `Bobinagem`**:

1. Adicionar metadados estruturais em cada item de `ITENS_CATALOGO`:
   - `grupo_processo`: `"fabricacao"` | `"ferramentas"` | `"bobinagem"`
   - `etapa_fabricacao`: `int | None` (1..16 quando pertencer à Fabricação/Ferramentas; `None` para Bobinagem)
   - `etapa_nome`: nome oficial da etapa (para exibição agrupada na UI do Orçamento).
2. Adicionar novos setores/itens ao catálogo:
   - **`protecao_forma_sem_adesivo`**:
     - `nome`: `"Armalon sem adesivo (cura dos condutores)"`
     - `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `4`
     - `campo_material`: `"protecao_forma_sem_adesivo"`, `lista_materiais`: `"mat_protecao_forma_sem_adesivo"`, `modo_calculo`: `"automatico"`
     - `requer_geometria`: mesmos requisitos de `isolacao_antiaderente` (seção sem isolação principal + comprimentos).
   - **`tinta_acabamento`**:
     - `nome`: `"Tinta"` (sem nome comercial `"Iso 3004 A/B"`)
     - `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `14`
     - `campo_material`: `"tinta_acabamento"`, `lista_materiais`: `"mat_tinta_acabamento"`, `modo_calculo`: `"automatico"`.
   - **`lamina_solda`**:
     - `nome`: `"Lâmina Silfoscoper"`
     - `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `16`
     - `campo_material`: `"lamina_solda"`, `lista_materiais`: `"mat_lamina_solda"`, `modo_calculo`: `"manual"`.
   - **Novo setor `"ferramentas_fabricacao"`** (`nome`: `"Ferramentas de Fabricação"`, `grupo_processo`: `"ferramentas"`):
     - `ferr_etiquetas` (Etapa 3 — `modo_calculo`: `"automatico"`, `1/barra` ou `1/bobina`, override manual opcional)
     - `ferr_cura_condutores` (Etapa 4 — Pote plástico, Barra roscada, Porca, Formas — `modo_calculo`: `"manual"`)
     - `ferr_acab_condutores` (Etapa 5 — Gabarito manual + Lixas automático `1/barra` ou `2/bobina`)
     - `ferr_conf_cura_cond` (Etapa 6 — Gabarito — `modo_calculo`: `"manual"`)
     - `ferr_fixacoes_cura_iso` (Etapa 10 — Barra roscada e Porca multi-tamanho — `modo_calculo`: `"manual"`)
     - `ferr_conf_cura_iso` (Etapa 11 — Gabarito — `modo_calculo`: `"manual"`)
     - `ferr_acab_iso_lixa` (Etapa 12 — Lixa — `modo_calculo`: `"manual"`).
3. Atualizar rótulos e unificação nos itens existentes:
   - `consolidacao_condutores` → `nome`: `"Resina para consolidação"` (remover `"Iso 3004"`), `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `4`.
   - `isolacao_antiaderente` → `nome`: `"Armalon adesivado (cura da isolação)"`, `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `10`.
   - `resina_acabamento` → `nome`: `"Resina de acabamento"`, `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `14`.
   - `cadarco_fibra_vidro` → `nome`: `"Cadarço de fibra de vidro / Fita de acabamento"`, `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `14`.
   - **Retrocompatibilidade de `fita_acabamento`**: marcar `fita_acabamento` como oculto/alias de `cadarco_fibra_vidro` para novos orçamentos, mas em `resolver_escopo_orcamento(...)` mapear orçamentos antigos que contenham `"fita_acabamento"` para o item unificado `cadarco_fibra_vidro` sem perder dados salvos.
   - `material_solda` → `nome`: `"Vareta Silfoscoper"`, `grupo_processo`: `"fabricacao"`, `etapa_fabricacao`: `16`.
   - Itens de `Bobinagem` (`resina_impregnacao`, `massa_enchimento`, `massa_condutiva`, `fita_sacrificio`, `termorretratil`, `pavio_central`, `aros_amarracao`, `calcos_radiais`, `calcos_tangenciais`, `conexoes`, `barramentos_ligacao`, `cunhagem`, `sensor`): marcar com `grupo_processo="bobinagem"` e `etapa_fabricacao=None`.
4. Atualizar `PRESETS_ESCOPO`:
   - Adicionar presets coerentes com a nova estrutura (ex.: `"Fabricação Completa"`, `"Bobinagem Completa"`, `"Fabricação + Bobinagem Completa"`, mantendo os presets existentes úteis como `"Rebobinagem Roebel Completa"` atualizados para incluir `protecao_forma_sem_adesivo` e `tinta_acabamento`).

#### Tarefa 5.2 — Whitelists e carregamento sob demanda em `orcamento/views.py`
1. Atualizar `CAMPOS_MATERIAIS_ROEBEL` para incluir `"protecao_forma_sem_adesivo"`, `"tinta_acabamento"` e `"lamina_solda"`.
2. Atualizar `CHAVES_MATERIAIS_PERMITIDAS`, `_CHAVES_ISOLACAO`, `_CHAVES_RESINAS` e adicionar `_CHAVES_SOLDA`:
   - Incluir `"mat_protecao_forma_sem_adesivo"` em `_CHAVES_ISOLACAO` (filtrando via `finalidades_service`).
   - Garantir `"mat_tinta_acabamento"` em `_CHAVES_RESINAS` retornando tintas/resinas compatíveis.
   - Incluir `"mat_lamina_solda"` retornando `MaterialSolda` compatível.
   - Atualizar `"mat_cadarco"` em `_CHAVES_FITAS` para usar o filtro unificado (`cadarco` + `acabamento`).

#### Tarefa 5.3 — Motor de custos e quantitativos em `orcamento/custos.py`
1. Adicionar cálculo de linha quantificada para **`protecao_forma_sem_adesivo`** (Etapa 4):
   - Ler `protecao_forma_sem_adesivo_metros_total`, `protecao_forma_sem_adesivo_metros_margem`, `protecao_forma_sem_adesivo_rolos_total`, `protecao_forma_sem_adesivo_rolos_margem` do `consolidado`.
   - Aplicar mesma lógica de precificação (por rolo / metro / m² conforme unidade de preço do material) já utilizada em `isolacao_antiaderente`.
2. Adicionar cálculo de linha quantificada para **`tinta_acabamento`** (Etapa 14):
   - Ler `tinta_kg_total`, `tinta_kg_margem`, `tinta_embalagens_total`, `tinta_embalagens_margem`, `tinta_componentes` do `consolidado`.
   - Chamar `_montar_linhas_sistema_quimico(...)` com rótulo `"Tinta"`.
3. Atualizar `_montar_linhas_sistema_quimico(...)`:
   - Garantir que todas as resinas/tintas/vernizes/massas (`consolidacao_condutores`, `tinta_acabamento`, `verniz_condutivo`, `resina_acabamento`, `resina_impregnacao`, `massa_condutiva`) usem a explosão de componentes consistente com `calculos/calculos/quimicos.py` (quando houver `componentes_mistura` cadastrados, precificar cada componente individualmente; quando vier via fallback de `proporcao_mistura`, exibir o detalhamento dos componentes no resumo técnico sem gerar erro de preço por ID nulo).
4. Atualizar rótulos das linhas de custo:
   - `"Consolidação de condutores (Iso 3004)"` → `"Resina para consolidação"`.
   - `"Armalon"` / `"Manta antiaderente"` → `"Armalon adesivado"` (Etapa 10) e `"Armalon sem adesivo"` (Etapa 4).
   - `"Cadarço de fibra de vidro"` / `"Fita de acabamento"` → `"Cadarço de fibra de vidro / Fita de acabamento"` (com fallback lendo `mat.cadarco_fibra_vidro or mat.fita_acabamento`).
5. Adicionar suporte a **`lamina_solda`** (linha manual/complementar) e aos **itens de ferramentas** (Etiquetas e Lixas exibindo a quantidade automática calculada + override manual quando informado; demais ferramentas com quantidades informadas).
6. Incluir `grupo_processo` (`fabricacao` | `ferramentas` | `bobinagem`) e `etapa_fabricacao` nos dados de resumo por setor/grupo para renderização organizada na Etapa de Resultados.

#### Tarefa 5.4 — Serviço do editor em `orcamento/editor_service.py`
1. **Bootstrap (`construir_bootstrap_editor`)**:
   - Serializar os novos campos (`protecao_forma_sem_adesivo`, `tinta_acabamento`, `lamina_solda`) + fallback de `cadarco_fibra_vidro or fita_acabamento` + estado de ferramentas/fixações da Etapa 10.
   - Expor os novos metadados (`grupo_processo`, `etapa_fabricacao`, `etapa_nome`) no catálogo de setores/itens.
   - Ao importar dados de uma Máquina existente para o Orçamento, importar também `protecao_forma_sem_adesivo`, `tinta_acabamento`, `lamina_solda` e `ferramentas_fabricacao` (incluindo `fixacoes_cura_isolacao`).
2. **Validação e Persistência (`simular_orcamento_payload` e `salvar_orcamento_payload`)**:
   - Validar finalidades dos novos FKs via `_validar_finalidades_materiais(...)`.
   - Persistir os 3 novos FKs em `MateriaisOrcamentoRoebel` e os dados de ferramentas/fixações de forma transacional.
   - Atualizar cards técnicos retornados pela simulação para incluir **Armalon sem adesivo**, **Armalon adesivado**, **Resina para consolidação**, **Tinta**, **Cadarço / Fita de acabamento**, detalhamento de **componentes A/B** e resumo de **Ferramentas calculadas** (Etiquetas e Lixas).

#### Tarefa 5.5 — Frontend React do Editor de Orçamentos (`frontend/src/apps/orcamento/`)
1. **`editorTypes.ts`**:
   - Adicionar `grupo_processo?: "fabricacao" | "ferramentas" | "bobinagem"`, `etapa_fabricacao?: number | null`, `etapa_nome?: string` em `ItemCatalogo` / `SetorCatalogo`.
   - Tipar `ferramentas_fabricacao` e `fixacoes_cura_isolacao` em `OrcamentoFormState`, e `componentes` nos cards técnicos de `ResultadoSimulacao`.
2. **`editor/hooks/useOrcamentoEditor.ts`**:
   - Gerenciar estado e handlers de `ferramentas_fabricacao` e `fixacoes_cura_isolacao` (adicionar/editar/remover tamanhos de Barra roscada e Porca).
   - Agrupar abas da Etapa 4 (Entrada de Dados) com navegação clara entre **`Geometria`**, **`Fabricação`** (com sub-abas **`Fabricação`** | **`Ferramentas`**) e **`Bobinagem`** (mantendo compatibilidade com a lista dinâmica baseada apenas nos itens marcados na Etapa 3).
   - Manter o carregamento sob demanda de listas de materiais por aba/setor (já implementado) cobrindo `mat_protecao_forma_sem_adesivo`, `mat_tinta_acabamento` e `mat_lamina_solda`.
3. **`editor/components/EtapaSetores.tsx` e `EtapaItens.tsx`**:
   - Agrupar visualmente setores e itens sob os blocos **`Fabricação`**, **`Ferramentas de Fabricação`** e **`Bobinagem`**, exibindo o número/nome da etapa produtiva (ex.: `Etapa 4 — Cura dos condutores`, `Etapa 14 — Supressão de corona`) em cada item de fabricação para facilitar a leitura técnica.
4. **`editor/components/EtapaDados.tsx` e `editor/dados/MateriaisSetor.tsx`**:
   - Na entrada de dados de `Fabricação`, organizar os itens selecionados na ordem das 16 etapas com sub-abas **`Fabricação`** | **`Ferramentas`**.
   - Exibir o editor multi-tamanho de Barra roscada e Porca quando `ferr_fixacoes_cura_iso` estiver ativo, e os valores automáticos de Etiquetas (`1/barra` ou `1/bobina`) e Lixas (`1/barra` ou `2/bobina`) quando os respectivos itens estiverem ativos.
   - Na entrada de dados de `Bobinagem`, exibir os materiais restantes marcados no escopo.
   - Remover qualquer menção fixa a `"Iso 3004"` nos rótulos e corrigir acentuações ausentes em `MateriaisSetor.tsx` (ex.: `"Aplicacao preliminar da panqueca"` → `"Aplicação preliminar da panqueca"`).
5. **`editor/components/EtapaResultados.tsx`**:
   - Exibir os novos cards técnicos (**Armalon sem adesivo**, **Armalon adesivado**, **Resina para consolidação**, **Tinta**, **Cadarço / Fita de acabamento**) com o detalhamento por componente (A/B) nos sistemas bicomponentes.
   - Exibir totais e tabela de custos agrupados claramente por setor/processo (`Fabricação`, `Ferramentas`, `Bobinagem`), incluindo itens manuais/ferramentas sem distorcer o custo de materiais principais.

---

### FASE 6 — Verificação, Testes Automatizados e Atualização da Documentação

#### Tarefa 6.1 — Testes automatizados obrigatórios

1. **`calculos/tests.py`**:
   - **Armalon duplo**: testar `resultado_protecao_forma_sem_adesivo` (usando `largura_feixe_mm × altura_feixe_reta_mm`) vs. `resultado_armalon` (usando `largura_barra_isolada_mm × altura_barra_isolada_reta_mm`) em Roebel e Multiespira, confirmando valores distintos e exatos.
   - **Separação Resina para consolidação × Tinta**: testar que `consolidacao_condutores` (`resultado_resina_consolidacao`) e `tinta_acabamento` (`resultado_tinta`) calculam de forma totalmente independente (alterar dosagem/material de um não altera o outro).
   - **Explosão bicomponente universal**: testar que um material bicomponente (via `ComponenteMistura` **e** via fallback `proporcao_mistura = "100:40"`) gera `componentes` com `kg_total`, `kg_total_margem` e embalagens em **todas** as aplicações (`resina_consolidacao`, `tinta`, `verniz_condutivo`, `resina_f`, `resina_cy`, `massa_condutiva`), e que `massa_condutiva` respeita proporções diferentes de `100:40` (ex.: `100:25`).
   - **Unificação `cadarco_fibra_vidro` / `fita_acabamento`**: testar fallback quando apenas `fita_acabamento` estiver preenchido.
   - **Exportação Excel**: testar `coletar_itens_lista_materiais` incluindo `Armalon sem adesivo`, `Tinta`, rótulos limpos (sem `"Iso 3004"`) e linhas explodidas por componente.
   - **Encoding**: testar ausência de `?` corrompido nas mensagens de validação e textos retornados pelos cálculos.
2. **`maquinas/tests.py`**:
   - Testar carregamento da nova rota `/maquinas/<id>/fabricacao/` e manutenção da rota `/maquinas/<id>/bobinagem/`.
   - Testar presença de todas as 16 etapas em `serializar_prontuario_completo`, com isolações internas na Etapa 2 e campos restantes na aba `bobinagem`.
   - Testar salvamento isolado: salvar `fabricacao` preserva os campos de `bobinagem`, e salvar `bobinagem` preserva os campos de `fabricacao` e ferramentas.
   - Testar cálculo automático de **Etiquetas** (`1/barra` em Roebel e `1/bobina` em Multiespiras) e **Lixas** (`1/barra` em Roebel e `2/bobina` em Multiespiras) + respeito ao override manual.
   - Testar CRUD e validação de `FerramentasFabricacao` e `FixacaoCuraIsolacao` (múltiplos tamanhos de Barra roscada e Porca na Etapa 10).
   - Testar sincronização `bobinagem_sync.py` para os 3 novos FKs.
3. **`orcamento/tests.py`**:
   - Testar inclusão dos novos itens (`protecao_forma_sem_adesivo`, `tinta_acabamento`, `lamina_solda`, ferramentas) no catálogo, simulação e salvamento.
   - Testar cálculo de custo de `Armalon sem adesivo` e `Tinta` (incluindo sistema bicomponente).
   - Testar retrocompatibilidade de orçamento legado salvo com `fita_acabamento` e sem os novos campos.
   - Testar importação de máquina para orçamento trazendo os novos FKs e ferramentas/fixações.

#### Tarefa 6.2 — Comandos de validação
1. Backend (em banco temporário SQLite, sem alterar o banco de desenvolvimento):
   ```powershell
   $env:USE_POSTGRES='false'; .\.venv\Scripts\python.exe sistema_geradores\manage.py test calculos maquinas orcamento -v 2
   ```
2. Verificação de migrações pendentes:
   ```powershell
   $env:USE_POSTGRES='false'; .\.venv\Scripts\python.exe sistema_geradores\manage.py makemigrations --check --dry-run
   ```
3. Frontend (checagem de tipos e build de produção):
   - Typecheck (`frontend/`): `node node_modules\typescript\bin\tsc --noEmit`
   - Build (`frontend/`): `npm run build`

#### Tarefa 6.3 — Atualização obrigatória da documentação (`instrucoes/`)
Ao concluir a implementação, atualizar os arquivos seguindo o padrão do projeto:
- `instrucoes/maquinas.md`: nova aba/rota `fabricacao`, módulo `maquinas/prontuario/fabricacao.py`, modelos `FerramentasFabricacao` e `FixacaoCuraIsolacao`, componentes `FabricacaoView.tsx` e `FixacaoCuraEditor.tsx`.
- `instrucoes/calculos.md`: módulo `calculos/calculos/quimicos.py`, cálculos `resultado_protecao_forma_sem_adesivo` e `resultado_tinta`, explosão bicomponente unificada, correção de encoding e atualização da exportação Excel.
- `instrucoes/orcamento.md`: novos campos em `MateriaisOrcamentoRoebel`, ferramentas/fixações no orçamento, agrupamento `Fabricação / Ferramentas / Bobinagem` no editor, custos de `Armalon sem adesivo` e `Tinta` e retrocompatibilidade de `fita_acabamento`.
- `instrucoes/materiais.md`: atualização de `finalidades_service.py` (unificação `cadarco`/`acabamento`, `protecao_forma_sem_adesivo`, `tinta_acabamento`, `lamina_solda`).
S