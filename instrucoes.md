# Instruções para Carregamento Sob Demanda no Editor Modular de Orçamentos

Este documento especifica a implementação do **carregamento sob demanda em dois níveis** para o Editor Modular de Orçamentos (`/orcamento/novo/` e `/orcamento/<id>/editar/`):

- **Nível 1 (Frontend):** dividir o bundle por etapa usando `React.lazy` e `Suspense`, baixando o JavaScript de cada etapa apenas quando ela for acessada.
- **Nível 2 (Backend + Frontend):** deixar de consultar todas as tabelas de materiais na abertura da página e buscar via API **somente as listas de materiais exigidas pelos itens selecionados na Etapa 3**, com cache em sessão no frontend.

---

## 1. Objetivo e Limites

- **Preservar 100% o comportamento atual:** fluxo de 5 etapas, presets, regras de negócio, cálculo/simulação (`POST /orcamento/api/simular/`), salvamento (`POST /orcamento/api/criar/` e `/orcamento/api/<id>/salvar/`), visual e modo escuro.
- **Não alterar o banco de dados:** nenhuma alteração em `models.py` e nenhuma migration nova.
- **Não alterar o módulo de Cálculos Rápidos** (`calculos-rapidos/`) nem outros apps fora de `orcamento`.
- **Manter compatibilidade total** entre criação (`/orcamento/novo/`) e edição (`/orcamento/<id>/editar/`) de orçamentos existentes (inclusive orçamentos legados).

### Diretrizes de Arquitetura Modular (Obrigatório)
A implementação deve seguir estritamente o padrão modular já adotado no projeto — **funções pequenas e bem definidas, separação clara de responsabilidades e sem centralização exagerada**:
- **Views Django finas (`orcamento/views.py`):** a nova view `api_materiais_editor` deve apenas ler/validar o parâmetro `listas`, delegar a consulta/serialização à camada de serviço e retornar `JsonResponse` (sem lógica de negócio ou queries inline na view).
- **Serviço coeso no backend (`orcamento/editor_service.py`):** concentrar a resolução seletiva e serialização dos materiais em funções pequenas e reutilizáveis, sem duplicar lógica de agrupamento.
- **Hook dedicado no frontend (`editor/hooks/useMateriaisEditor.ts`):** **não** inflar `useOrcamentoEditor.ts` com controle de cache, `AbortController`, loading e retry de materiais. Criar um hook focado exclusivamente no carregamento sob demanda e cache de materiais (`useMateriaisEditor.ts`), mantendo `useOrcamentoEditor.ts` responsável apenas pelo estado do formulário e navegação entre etapas.
- **Camada HTTP isolada (`editor/services/orcamentoEditorApi.ts`):** concentrar o `fetch` e tratamento de resposta/erro em `buscarMateriaisEditorApi`, sem misturar lógica de React ou estado.
- **Componentes de etapa puros:** `EtapaDados.tsx` apenas renderiza os estados recebidos via props (`catalogoMateriais`, `carregandoMateriais`, `erroMateriais`, `onRecarregarMateriais`), sem disparar `fetch` diretamente nem duplicar estado.

---

## 2. Arquivos de Referência

### Backend
- `sistema_geradores/orcamento/views.py`: `get_materiais_agrupados()`, `novo_orcamento`, endpoints JSON.
- `sistema_geradores/orcamento/views_edicao.py`: `editar_orcamento`.
- `sistema_geradores/orcamento/editor_service.py`: `serializar_materiais_agrupados()`, `construir_bootstrap_editor()`.
- `sistema_geradores/orcamento/urls.py`: registro das rotas do app `orcamento`.
- `sistema_geradores/orcamento/escopo.py`: `ITENS_CATALOGO` (campo `lista_materiais` de cada item).
- `sistema_geradores/orcamento/tests.py`: `OrcamentoModularTests`.

### Frontend
- `sistema_geradores/frontend/src/apps/orcamento/OrcamentoEditorApp.tsx`
- `sistema_geradores/frontend/src/apps/orcamento/editorTypes.ts`
- `sistema_geradores/frontend/src/apps/orcamento/editor/hooks/useOrcamentoEditor.ts`
- `sistema_geradores/frontend/src/apps/orcamento/editor/services/orcamentoEditorApi.ts`
- `sistema_geradores/frontend/src/apps/orcamento/editor/components/EtapaCadastro.tsx`
- `sistema_geradores/frontend/src/apps/orcamento/editor/components/EtapaSetores.tsx`
- `sistema_geradores/frontend/src/apps/orcamento/editor/components/EtapaItens.tsx`
- `sistema_geradores/frontend/src/apps/orcamento/editor/components/EtapaDados.tsx`
- `sistema_geradores/frontend/src/apps/orcamento/editor/components/EtapaResultados.tsx`

---

## 3. Coordenadas de Execução — Nível 1 (Lazy Loading no Frontend)

### 3.1. Garantir exportação compatível com `React.lazy`
Em cada componente de etapa abaixo, adicione `export default` (mantendo o `export function ...` nomeado existente para não quebrar imports):
- `editor/components/EtapaSetores.tsx` → `export default EtapaSetores;`
- `editor/components/EtapaItens.tsx` → `export default EtapaItens;`
- `editor/components/EtapaDados.tsx` → `export default EtapaDados;`
- `editor/components/EtapaResultados.tsx` → `export default EtapaResultados;`

> **Observação:** `EtapaCadastro` é sempre a primeira tela exibida ao abrir o editor, portanto deve permanecer com **import estático** para evitar flash de carregamento logo na abertura da página.

### 3.2. Atualizar `OrcamentoEditorApp.tsx`
1. Substituir os imports estáticos de `EtapaSetores`, `EtapaItens`, `EtapaDados` e `EtapaResultados` por `lazy(() => import(...))`:
   ```tsx
   const EtapaSetores = lazy(() => import("./editor/components/EtapaSetores"));
   const EtapaItens = lazy(() => import("./editor/components/EtapaItens"));
   const EtapaDados = lazy(() => import("./editor/components/EtapaDados"));
   const EtapaResultados = lazy(() => import("./editor/components/EtapaResultados"));
   ```
2. Envolver o bloco de renderização condicional das etapas 2 a 5 em `<Suspense fallback={<CarregandoEtapa />}>`, com um indicador discreto (spinner/texto *"Carregando etapa..."*).
3. **Preservação de estado:** como todo o estado do formulário já reside em `useOrcamentoEditor(initialData)` no componente pai (`OrcamentoEditorApp`), alternar entre etapas com `React.lazy` não descarta nem reinicia nenhum campo digitado.

---

## 4. Coordenadas de Execução — Nível 2 (Materiais Sob Demanda no Backend + Frontend)

### 4.1. Backend — Consulta seletiva de materiais (`orcamento/views.py`)
Hoje `get_materiais_agrupados()` executa todas as ~20 queries de materiais sempre que é chamada.
1. Evolua `get_materiais_agrupados(listas: set[str] | list[str] | None = None)` para:
   - Quando `listas is None`: manter o comportamento atual (retorna todas as chaves — garante retrocompatibilidade total com qualquer outro ponto do sistema).
   - Quando `listas` for informada: construir e executar **somente** as queries das chaves presentes em `listas` (ignorando chaves desconhecidas).
   - Evitar criar QuerySets de `ResinaVerniz`, `Fita` ou `CordaoPavio` se nenhuma chave daquele grupo estiver em `listas`.
2. Exportar uma constante `CHAVES_MATERIAIS_PERMITIDAS: set[str]` listando todas as chaves válidas (`condutores`, `mat_isolacao`, `mat_iso_antiaderente`, `mat_resina`, `mat_tinta_acabamento`, `mat_massa`, `mat_massa_isolante`, `mat_massa_condutiva`, `mat_verniz`, `mat_fita`, `mat_fita_sacrificio`, `mat_fita_acabamento`, `mat_cadarco`, `mat_termoretratil`, `mat_solda`, `mat_pavio`, `mat_aro`, `mat_calco`, `mat_conexao`, `mat_barramento`, `mat_cunha`, `mat_sensor`).

### 4.2. Backend — Serialização seletiva e bootstrap enxuto (`orcamento/editor_service.py`)
1. Atualizar `serializar_materiais_agrupados(listas: set[str] | list[str] | None = None) -> dict[str, list[dict]]` para repassar `listas` a `get_materiais_agrupados(listas=listas)`.
2. Em `construir_bootstrap_editor(orcamento=None)`:
   - Alterar `"materiais": serializar_materiais_agrupados()` para `"materiais": {}` (evitando consultar todas as tabelas de materiais no `GET /orcamento/novo/` e `GET /orcamento/<id>/editar/`).
   - Adicionar em `"urls"`:
     ```python
     "materiais": reverse("orcamento:api_materiais"),
     ```

### 4.3. Backend — Novo endpoint JSON (`orcamento/views.py` e `orcamento/urls.py`)
1. Criar a view `api_materiais_editor(request)` (método `GET`, protegido pela autenticação padrão do sistema — não usar `@csrf_exempt` nem desativar login):
   - Ler o parâmetro de query `listas` (ex.: `GET /orcamento/api/materiais/?listas=condutores,mat_isolacao,mat_fita`).
   - Fazer split por vírgula, remover espaços e filtrar pela whitelist `CHAVES_MATERIAIS_PERMITIDAS`.
   - Se `listas` vier vazio ou sem nenhuma chave válida, retornar `JsonResponse({"materiais": {}})` sem tocar o banco.
   - Caso contrário, retornar:
     ```python
     JsonResponse({"materiais": serializar_materiais_agrupados(listas=chaves_validas)})
     ```
2. Registrar a rota em `orcamento/urls.py`:
   ```python
   path("api/materiais/", views.api_materiais_editor, name="api_materiais"),
   ```

### 4.4. Frontend — Tipagem e serviço HTTP (`editorTypes.ts` e `orcamentoEditorApi.ts`)
1. Em `editorTypes.ts`:
   - Adicionar `materiais: string` dentro de `OrcamentoEditorInitialData["urls"]`.
2. Em `editor/services/orcamentoEditorApi.ts`:
   - Criar `buscarMateriaisEditorApi(url: string, listas: string[], signal?: AbortSignal)`:
     - Monta a query `?listas=${encodeURIComponent(listas.join(","))}`.
     - Faz `GET` com `credentials: "same-origin"` e `signal`.
     - Retorna `{ ok: true; materiais: Record<string, OpcaoMaterial[]> }` ou `{ ok: false; erro: string }`.

### 4.5. Frontend — Hook dedicado de cache sob demanda (`editor/hooks/useMateriaisEditor.ts`)
Para evitar centralização excessiva em `useOrcamentoEditor.ts`, criar o hook dedicado **`frontend/src/apps/orcamento/editor/hooks/useMateriaisEditor.ts`** com responsabilidade única sobre o cache e busca de materiais:
1. Recebe `{ urlMateriais, materiaisIniciais, listasNecessarias, ativo }` (onde `ativo` é `etapa === "dados"`).
2. Mantém internamente:
   - `materiaisCache`: `useState<Record<string, OpcaoMaterial[]>>(() => materiaisIniciais || {})`
   - `carregandoMateriais`: `useState<boolean>(false)`
   - `erroMateriais`: `useState<string>("")`
   - `carregadosRef`: `useRef<Set<string>>(new Set(Object.keys(materiaisIniciais || {})))` (controla quais chaves já foram buscadas sem depender de re-render).
3. Função `carregarMateriaisFaltantes` (`useCallback`):
   - Filtra `listasNecessarias` mantendo apenas as chaves que ainda **não** estão em `carregadosRef.current`.
   - Se não houver nenhuma chave faltante, não faz requisição.
   - Caso haja chaves faltantes:
     - Usa `AbortController` (cancelando requisição anterior se o usuário mudar de etapa rapidamente ou alterar itens).
     - Marca `carregandoMateriais = true` e `erroMateriais = ""`.
     - Chama `buscarMateriaisEditorApi(urlMateriais, faltantes, controller.signal)`.
     - No sucesso: registra cada chave retornada em `carregadosRef.current` e faz merge imutável em `materiaisCache` (`prev => ({ ...prev, ...res.materiais })`).
     - No erro (ignorando `AbortError`): define `erroMateriais` sem apagar o cache já carregado.
4. `useEffect` dispara `carregarMateriaisFaltantes()` **somente quando `ativo` for `true`** (ou seja, ao entrar na Etapa 4).
5. Em `useOrcamentoEditor.ts`, apenas calcular `listasMateriaisNecessarias` (via `useMemo` a partir de `itensAtivos` + `"condutores"` quando `temCondutorNoEscopo`) e compor o hook `useMateriaisEditor(...)`, reexpondo `materiaisCache`, `carregandoMateriais`, `erroMateriais` e `recarregarMateriais`.

### 4.6. Frontend — Feedback visual na Etapa 4 (`EtapaDados.tsx` e `OrcamentoEditorApp.tsx`)
1. Em `OrcamentoEditorApp.tsx`, passar `catalogoMateriais={editor.materiaisCache}`, `carregandoMateriais={editor.carregandoMateriais}`, `erroMateriais={editor.erroMateriais}` e `onRecarregarMateriais={editor.recarregarMateriais}` para `EtapaDados`.
2. Em `EtapaDados.tsx`:
   - Se `carregandoMateriais` for `true`, exibir uma barra/aviso discreto (*"Carregando listas de materiais do escopo selecionado..."*) sem desmontar os campos geométricos.
   - Se `erroMateriais` estiver preenchido, exibir alerta com botão **"Tentar novamente"** chamando `onRecarregarMateriais`.
   - Quando o orçamento estiver em modo de edição (`/orcamento/<id>/editar/`), assim que `materiaisCache` receber as listas da Etapa 4, os `<select>` de materiais já selecionarão automaticamente os IDs salvos em `form.materiais` e `form.geometria.fundo_condutor`/`topo_condutor`.

---

## 5. Testes Automatizados a Adicionar (`orcamento/tests.py`)

Em `OrcamentoModularTests`, adicionar cobertura para:
1. `GET /orcamento/novo/` retorna `initial_data.orcamento` e `initial_data.materiais == {}` (confirmando que nenhuma lista de materiais foi enviada no bootstrap inicial) e inclui `initial_data.urls.materiais`.
2. `GET /orcamento/api/materiais/?listas=condutores,mat_isolacao` retorna apenas as chaves solicitadas (`condutores` e `mat_isolacao`) com os materiais ativos cadastrados, ignorando chaves inválidas (ex.: `listas=condutores,invalida_xyz`).
3. `GET /orcamento/api/materiais/` (sem parâmetro `listas`) retorna `{"materiais": {}}` com status `200`.

---

## 6. Critérios de Aceitação

- Ao abrir `/orcamento/novo/` ou `/orcamento/<id>/editar/`, o HTML inicial não carrega listas de materiais (`materiais: {}`).
- O bundle `orcamento_editor.js` fica menor e o Vite gera chunks separados sob demanda para `EtapaSetores`, `EtapaItens`, `EtapaDados` e `EtapaResultados`.
- Ao avançar para a Etapa 4, o frontend dispara `GET /orcamento/api/materiais/?listas=...` contendo **somente** as listas dos itens selecionados na Etapa 3.
- Ao voltar para a Etapa 3, adicionar um novo item e retornar à Etapa 4, o frontend busca **apenas** a(s) lista(s) ainda não presentes no cache (sem refazer requisições já concluídas).
- Ao navegar entre todas as etapas, nenhum valor digitado é perdido.
- A edição de um orçamento já salvo continua exibindo os materiais previamente escolhidos nos `<select>` assim que a Etapa 4 carrega.
- A simulação (Etapa 5) e o salvamento continuam funcionando sem alterações no contrato.

---

## 7. Verificação Obrigatória

1. **Frontend** (na pasta `sistema_geradores/frontend`):
   ```bash
   npm run typecheck
   npm run build
   ```
   Confirmar na saída do `vite build` a criação dos chunks lazy das etapas do editor e a redução do tamanho de `orcamento_editor.js`.

2. **Backend** (na raiz do workspace, com `$env:DEBUG='True'`):
   ```bash
   python sistema_geradores/manage.py check
   python sistema_geradores/manage.py makemigrations --check --dry-run
   python sistema_geradores/manage.py test orcamento.tests.OrcamentoModularTests orcamento.tests.LinhasSistemaQuimicoTests --verbosity=2
   ```

3. **Relatório final:** apresentar os arquivos alterados, os chunks gerados pelo Vite (antes vs. depois), os resultados de todos os comandos executados e qualquer limitação observada.
