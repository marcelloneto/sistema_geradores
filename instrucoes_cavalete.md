# Plano de Implementação — Bobinas de Vários Tamanhos e Cálculo de Bobinas Cavalete

## 1. Objetivo

Permitir o cadastro e o cálculo completo de **múltiplos tamanhos de bobina** em uma mesma máquina ou orçamento (habilitável em qualquer tipo de bobinado Multiespiras, e estruturado para atender **Bobinas Cavalete**), mantendo 100% de compatibilidade com os registros existentes de tamanho único.

**Princípio central:**
- Mantém-se o campo de quantidade total de bobinas (`DadosEstator.numero_bobinas` no Prontuário e `Orcamento.quantidade_barras` no Orçamento).
- Junto ao campo **Passo**, o usuário pode marcar a opção **"Possui vários tamanhos de bobina?"**.
  - **Desmarcado (padrão):** usa o passo único e as medidas únicas atuais, que correspondem à **Bobina 1**, preservando todos os dados já salvos sem alteração.
  - **Marcado:** libera uma lista dinâmica (no padrão de `CalcoRanhura`) para adicionar **Bobina 1, Bobina 2, ..., Bobina N**, informando `passo` e `quantidade` de cada tamanho, com validação obrigatória de que a soma das quantidades feche com o total de bobinas.
- Na tela/seção de **Geometria / Medidas da Bobina**, o sistema exibe automaticamente as bobinas já cadastradas para preenchimento das medidas individuais (cada bobina podendo ter sua própria **parte reta** e **cabeceira**).
- No motor de cálculo (`calculos/`), cada variação gera sua instância de `BobinaMultiespira` e o `CompiladorCalculos` consolida todas as variações automaticamente (cobre, isolação entre espiras, panqueca, isolação principal, condutiva, semicondutiva, acabamento, Armalon, químicos, custos e resumo por bobina).

---

## 2. Preparação e Segurança

Antes de editar:
1. Leia `instrucoes/calculos.md`, `instrucoes/maquinas.md` e `instrucoes/orcamento.md`.
2. Inspecione `maquinas/prontuario/calcos_ranhura.py` e o componente de calços no frontend do Prontuário para replicar exatamente o padrão de lista dinâmica do projeto.
3. Execute `git status --short` dentro de `sistema_geradores/` e preserve alterações pré-existentes.
4. Faça migrações estritamente aditivas. Não remova nem sobrescreva `croqui_j`, `croqui_k`, `croqui_l`, `croqui_ponta` ou `passo` existentes.
5. Não rode `migrate` no banco de desenvolvimento durante os testes; execute os testes com banco temporário (`$env:USE_POSTGRES='false'`).

---

## 3. Regras Funcionais e Matemáticas

### 3.1 Identificação de Variações (Passo e Quantidade)
- Opção `possui_varios_tamanhos_bobina` (`BooleanField`, default `False`), disponível nos fluxos de **Prontuário** e **Orçamento** para bobinas **Multiespiras** (Imbricado, Ondulado e Cavalete; nunca para Barra Roebel).
- Quando `possui_varios_tamanhos_bobina == False`:
  - Usa o campo `passo` único e as cotas únicas atuais (implicitamente **Bobina 1**).
- Quando `possui_varios_tamanhos_bobina == True`:
  - Cada item da lista dinâmica possui:
    - `ordem` (`1, 2, ..., N` → rótulo automático `Bobina 1`, `Bobina 2`, ..., `Bobina N`);
    - `passo` (texto curto, ex.: `"1-8"`, `"1-10"` ou `"10"`, obrigatório);
    - `quantidade` (inteiro `> 0`, obrigatório).
  - **Validador de quantidade (UI em tempo real + validação obrigatória no backend):**
    - Se `numero_bobinas` / `quantidade_barras` estiver informado, exigir `sum(item.quantidade) == total_bobinas`.
    - Exibir na interface um badge claro: ex. `60 / 60 bobinas (OK)` em verde, ou `48 / 60 — faltam 12 bobinas` / `excedem 5 bobinas` em alerta.
    - Se o usuário marcar `possui_varios_tamanhos_bobina` pela primeira vez em um registro que já tinha dados preenchidos, inicializar `Bobina 1` pré-preenchida com `passo`, `quantidade = total_bobinas` e as medidas existentes (`croqui_k`, `croqui_j`, `croqui_l`, `croqui_ponta`), preservando tudo.
  - **Preservação de medidas ao editar passos:** ao atualizar a lista na aba Estator (ex.: alterar quantidade de Bobina 2 ou adicionar Bobina 6), atualizar os registros preservando as medidas geométricas já preenchidas por `id` (nunca fazer `delete()` + `bulk_create()` cego que apague as medidas da aba Bobina!).

### 3.2 Medidas por Bobina na Geometria / Croqui
Na aba **Bobina** (Prontuário) e etapa **Dados / Geometria** (Orçamento), quando `possui_varios_tamanhos_bobina == True`:
- Exibir um bloco/tabela com todas as bobinas já cadastradas na etapa de Passo (`Bobina 1 — Passo ... (Qtd ...)`, `Bobina 2 — ...`), sem obrigar o usuário a recadastrar passos/quantidades.
- Oferecer atalho útil na UI: botão **"Aplicar parte reta da Bobina 1 nas demais"** (agiliza casos em que todas as bobinas têm a mesma parte reta, mantendo a liberdade de editar individualmente quando forem diferentes).
- Campos de medida por variação:
  - **Quando `tipo_bobinado == "cavalete"`:**
    - `parte_reta_mm` — comprimento de 1 lado reto (`A` no croqui da cavalete);
    - `cabeceira_a_mm` — exibido como **"Comprimento da cabeceira (mm)"**;
    - `raio_cabeceira_mm` — **"Raio da cabeceira (mm)"** (opcional, informativo/documental);
    - `ponta_mm` — **"Pontas (mm)"** (opcional, default `0`).
  - **Quando `tipo_bobinado` for `"imbricado"` ou `"ondulado"`:**
    - `parte_reta_mm` (`K`), `cabeceira_a_mm` (`J`), `cabeceira_b_mm` (`L`) e `ponta_mm`.

### 3.3 Comprimentos por arquitetura e por variacao

As medidas de cada bobina sao persistidas em milimetros. Nao misture as formulas entre arquiteturas:

- Cavalete: o comprimento da espira de cobre e `2 * (parte_reta + cabeceira_a)`. A tira de Armalon por perna e sempre `parte_reta + 250 mm`; nao depende da medida da cabeceira.
- Roebel: o comprimento da tira de Armalon e `parte_reta + cabeceira_a + cabeceira_b` (equivalente a `L + A + B` do calculo existente).
- Bobinas multiespiras convencionais (imbricada/ondulada): o comprimento da tira de Armalon e `parte_reta + cabeceira_a/2 + cabeceira_b/2`.
- Cavalete possui duas pernas de bobina por unidade. A formula de Armalon acima e o comprimento de cada tira por perna; o motor multiplica pela quantidade de pernas e bobinas.
- O comprimento de cobre de cada bobina e o comprimento da espira vezes o numero de espiras, acrescido das duas pontas quando informadas. Nao use a formula de Armalon para calcular cobre.

Caso real de referencia para validar o comprimento da espira Cavalete: com `parte_reta = 1150 mm`, e cabeceiras `1410`, `1485`, `1755`, `1970` e `2220 mm`, os comprimentos esperados sao `5120`, `5270`, `5810`, `6240` e `6740 mm`.

Teste tambem a regra independente de Armalon: para qualquer comprimento de cabeceira Cavalete, com parte reta `1150 mm`, a tira por perna deve medir `1400 mm`.

### 3.4 Tipo de canal da ranhura

- Reutilizar o campo existente `tipo_canal` em `DadosGeometricosMaquina` e `DadosGeometricosRoebel`; nao criar `camadas_ranhura` nem outro campo duplicado.
- Valores existentes: `cheia` = uma perna por ranhura; `duplo` = duas pernas por ranhura.
- O padrao permanece `duplo`, inclusive para Cavalete e para registros antigos. Nao alterar o valor automaticamente ao trocar o tipo de bobinado; o usuario pode escolher o tipo de canal explicitamente.
- O calculo do enchimento usa o numero de pernas definido por `tipo_canal` para compor a altura ocupada e o espaco de calco, respeitando a geometria persistida da maquina.

### 3.5 Consolidação de Múltiplas Variações no `CompiladorCalculos`
- Quando `possui_varios_tamanhos_bobina == False` (ou sem variações): mantém o fluxo atual com 1 única instância de `BobinaMultiespira`.
- Quando `possui_varios_tamanhos_bobina == True`:
  - Instanciar uma `BobinaMultiespira` para cada variação $i$ com `numero_bobinas = quantidade_i` (e suas medidas `parte_reta_i`, `cabeceira_a_i`, `cabeceira_b_i`, `ponta_i`).
  - Se houver `sobressalente_bobinas > 0`, aplicar uma regra explícita e transparente (ex.: distribuir proporcionalmente ou somar na variação de maior comprimento para manter segurança conservadora, registrando no resumo).
  - Estender `_consolidar_resultados` em `calculos/calculos/compilador.py` para aceitar uma lista genérica `lados: list` (atendendo tanto `[fundo, topo]` de Roebel quanto `[var_1, var_2, ..., var_N]` de Multiespiras):
    - **Somar** cobre (kg), metros líquidos e com margem de todas as fitas/isolações, químicos (kg) e solda (varetas/kg);
    - **Calcular rolos e embalagens sobre o total consolidado** (ex.: `ceil(metros_total_margem / comp_rolo_m)` e, no Armalon, `ceil(sum(fracao_rolos_margem))`), evitando somar múltiplos arredondamentos individuais.
  - Expor no dicionário retornado por `CompiladorCalculos`:
    - `variacoes_bobinas`: lista serializável com `ordem`, `nome`, `passo`, `quantidade`, `parte_reta_mm`, `cabeceira_a_mm`, `cabeceira_b_mm`, `raio_cabeceira_mm`, `comprimento_espira_media_mm`, `peso_cobre_total_kg`, `peso_cobre_total_margem_kg`.
    - Manter `fundo` apontando para a primeira variação (`Bobina 1`) para preservar retrocompatibilidade da seção transversal SVG e demais consumidores (já que a seção na ranhura/condutor é comum a todas as variações).

---

## 4. Modelagem e Migrações

### 4.1 `cadastros/models.py`
1. Em `DadosEstator`:
   - `possui_varios_tamanhos_bobina = models.BooleanField("Possui vários tamanhos de bobina?", default=False)`
   - Nao adicionar campo de canal em `DadosEstator`; reutilizar `DadosGeometricosMaquina.tipo_canal`, ja existente, com padrao `duplo`.
2. Novo modelo `BobinaVariacaoEstator`:
   - `dados_estator = models.ForeignKey(DadosEstator, on_delete=models.CASCADE, related_name="variacoes_bobinas")`
   - `ordem = models.PositiveSmallIntegerField("Ordem", default=1)`
   - `passo = models.CharField("Passo", max_length=30, blank=True)`
   - `quantidade = models.PositiveIntegerField("Quantidade de bobinas")`
   - `parte_reta_mm = models.DecimalField("Parte reta (mm)", max_digits=10, decimal_places=2, null=True, blank=True)`
   - `cabeceira_a_mm = models.DecimalField("Cabeceira / Cabeceira A (mm)", max_digits=10, decimal_places=2, null=True, blank=True)`
   - `cabeceira_b_mm = models.DecimalField("Cabeceira B (mm)", max_digits=10, decimal_places=2, null=True, blank=True)`
   - `raio_cabeceira_mm = models.DecimalField("Raio da cabeceira (mm)", max_digits=10, decimal_places=2, null=True, blank=True)`
   - `ponta_mm = models.DecimalField("Pontas (mm)", max_digits=10, decimal_places=2, null=True, blank=True)`
   - `Meta`: `ordering = ["ordem", "id"]`, `verbose_name = "Variação de Bobina do Estator"`.

### 4.2 `orcamento/models.py`
1. Em `DadosGeometricosRoebel`:
   - `possui_varios_tamanhos_bobina = models.BooleanField("Possui vários tamanhos de bobina?", default=False)`
   - Em `DadosGeometricosRoebel`, usar `tipo_canal = models.CharField(max_length=10, choices=[("cheia", "Ranhura cheia - uma perna"), ("duplo", "Canal duplo - duas pernas")], default="duplo")`.
   - `passo = models.CharField("Passo", max_length=30, blank=True)`
2. Novo modelo `BobinaVariacaoOrcamento` (espelhando `BobinaVariacaoEstator`):
   - `dados_roebel = models.ForeignKey(DadosGeometricosRoebel, on_delete=models.CASCADE, related_name="variacoes_bobinas")`
   - Mesmos campos (`ordem`, `passo`, `quantidade`, `parte_reta_mm`, `cabeceira_a_mm`, `cabeceira_b_mm`, `raio_cabeceira_mm`, `ponta_mm`).

---

## 5. Arquivos e Responsabilidades (Backend e Frontend)

### 5.1 Motor de Cálculo (`calculos/`)
- **`calculos/calculos/bobina_multiespira.py`:**
  - Aceitar `tipo_bobinado` e `tipo_canal` em `parametros` (padrao `imbricado` e `duplo`); Cavalete nao troca o tipo de canal automaticamente.
  - No modo `cavalete`, calcular o comprimento da espira de cobre com a regra ja usada pelo modelo de bobina; calcular Armalon por perna como `H + 250 mm`. Para bobinas multiespiras convencionais, calcular Armalon como `H + G/2 + I/2`. A regra Roebel (`L + A + B`) fica no modulo Roebel.
  - Usar `tipo_canal` para interpretar a quantidade de pernas por canal durante a validacao/visualizacao do enchimento da ranhura; nao criar ou referenciar `camadas_ranhura`.
- **`calculos/calculos/compilador.py`:**
  - Ler `possui_varios_tamanhos_bobina`, `tipo_canal` e `variacoes_bobinas` da maquina e do orcamento, incluindo simulacao em memoria via `overrides`.
  - Consolidar `1..N` instâncias de `BobinaMultiespira` e incluir `variacoes_bobinas` no payload de retorno.

### 5.2 Prontuário de Máquinas (`maquinas/` + `frontend/src/apps/maquinas/prontuario/`)
- **`maquinas/prontuario/variacoes_bobina.py`**: `serializar_variacoes_bobina`, `validar_variacoes_bobina` e `salvar_variacoes_bobina` validam, serializam e fazem upsert por ID, preservando medidas de itens mantidos; `sincronizar_croqui_legado` copia as medidas da primeira variacao para os campos `croqui_*`.
- **`maquinas/prontuario/serializacao.py` e `persistencia.py`:**
  - Aba **Estator**: apresentar total, opção de vários tamanhos e passos no card **Passos da Bobina Cavalete**. O `tipo_canal` permanece na geometria da máquina.
  - Aba **Bobina**: quando `possui_varios_tamanhos_bobina == True`, expor `coil_variants` com rótulo/passo/quantidade vindos do Estator e campos editáveis de medidas (adaptando colunas quando `tipo_bobinado == "cavalete"`).
  - Nao trocar `tipo_canal` automaticamente quando o usuario selecionar Cavalete; manter `duplo` como padrao e permitir escolha explicita.
- **Frontend Prontuário (`frontend/src/apps/maquinas/prontuario/`):**
  - `components/VariacoesBobinaEditor.tsx` serve os modos `passos` e `medidas`: edita passo/quantidade na aba Estator, medidas na secao Croqui/Construtivos e replica parte reta quando solicitado. Para Cavalete, exibe parte reta, comprimento da cabeceira, raio informativo e pontas; nao exibe cabeceira oposta.
  - Atualizar `types.ts`, `MaquinaProntuarioApp.tsx` e `components/BobinagemView.tsx` (exibindo resumo consolidado + tabela das variações quando houver mais de 1 tamanho).

### 5.3 Orçamento (`orcamento/` + `frontend/src/apps/orcamento/`)
- **`orcamento/editor_service.py`:**
  - Serializar, validar (inclusive soma das quantidades == `quantidade_barras`), simular em memoria (passando `variacoes_bobinas` e `tipo_canal` ao `CompiladorCalculos`) e persistir `BobinaVariacaoOrcamento` transacionalmente.
  - Expor `variacoes_bobinas` no resumo técnico da etapa de Resultados.
- **Frontend Orçamento (`frontend/src/apps/orcamento/`):**
  - Atualizar `editorTypes.ts`, `editor/hooks/useOrcamentoEditor.ts`, `editor/components/EtapaCadastro.tsx` (ou cabeçalho de `GeometriaFields.tsx` para `tipo_canal`, `passo`, toggle "Vários tamanhos" e lista dinâmica de passos/quantidades com validador), `editor/dados/GeometriaFields.tsx` (quadro de medidas de `Bobina 1..N` com botão de replicar parte reta) e `editor/components/EtapaResultados.tsx` (tabela resumida por variação quando houver vários tamanhos).

---

## 6. Critérios de Aceite, Testes e Documentação

1. **Testes automatizados (`calculos`, `maquinas`, `orcamento`):**
   - Teste do caso real das 5 bobinas cavalete (`parte_reta = 1150`, cabeceiras `1410, 1485, 1755, 1970, 2220`): validar `L_espira` individual (`5120, 5270, 5810, 6240, 6740 mm`), soma exata de cobre, fitas e consolidação de rolos sem duplo arredondamento.
   - Teste de `parte_reta` diferente por bobina (garantir que cada variação usa sua própria `parte_reta_mm`).
   - Teste do validador de soma de quantidades (rejeitar quando `sum(quantidades) != numero_bobinas` / `quantidade_barras`, aceitar quando igual).
   - Teste de `tipo_canal`: `cheia` significa uma perna por ranhura; `duplo`, duas. O valor padrao e `duplo` para bobina Cavalete, imbricada/ondulada e registros legados; nao deve haver troca automatica por tipo de bobinado.
   - Teste de preservação de dados existentes: registro com `possui_varios_tamanhos_bobina = False` mantém exatamente o cálculo anterior; editar quantidade na aba Estator não apaga medidas já salvas na aba Bobina.
   - Teste de simulação em memória e salvamento no Orçamento com múltiplas variações.
2. **Validação de build e testes:**
   - Backend: `$env:USE_POSTGRES='false'; .\.venv\Scripts\python.exe sistema_geradores\manage.py test calculos maquinas orcamento`.
   - Frontend: `tsc --noEmit` e `npm run build` em `frontend/`.
3. **Documentação:**
   - Atualizar `instrucoes/calculos.md`, `instrucoes/maquinas.md` e `instrucoes/orcamento.md` com os novos modelos, módulos de serviço/prontuário e componentes React.
