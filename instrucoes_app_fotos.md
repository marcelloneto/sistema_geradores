# Plano de Implementação — App `fotos` (Registro Fotográfico por OS)

## 1. Objetivo e Decisão Arquitetural

Criar um **novo app Django dedicado (`fotos`)** para gerenciar o registro fotográfico vinculado às Ordens de Serviço (`cadastros.OrdemServico`), com organização física padronizada no servidor de arquivos, galeria ágil com miniaturas e recursos voltados à rotina de engenharia e oficina.

**Por que um app próprio (`fotos`) e não um submódulo do `organizador`:**
- Finalidade de domínio distinta: o `organizador` controla hierarquia documental técnica (Conjunto → Subconjunto → Item → Documento, revisões CAD/PDF, LM e rotas PCP), enquanto `fotos` controla registros fotográficos de campo e oficina por serviço executado.
- Independência de ciclo de vida: permite anexar fotos a qualquer `cadastros.OrdemServico` oficial mesmo quando a OS ainda não possui árvore de documentos cadastrada no `organizador`.
- Permissões, rotas, modelos, serviços e bundles frontend desacoplados, mantendo a arquitetura modular do projeto (views finas, serviços especialistas, componentes React pequenos e tipados).
- Reaproveitamento controlado: reutiliza a mesma raiz física (`settings.CAMINHO_BASE_PROJETOS`) e utilitários de sanitização/backup de `organizador/sync_fs.py`, garantindo coerência de diretórios sem duplicar lógica.

---

## 2. Preparação e Segurança

Antes de editar ou criar arquivos:
1. Leia `instrucoes/organizador.md`, `instrucoes/portal.md` (se existir) e `instrucoes/cadastros.md` (se existir) para preservar convenções.
2. Execute `git status --short` dentro de `sistema_geradores/` e preserve todas as alterações pré-existentes.
3. Confirme a disponibilidade do `Pillow` (já listado em `requirements.txt`). Não instale dependências novas sem necessidade; trate `pillow-heif` (suporte a `.heic`/`.heif`) de forma opcional com degradação graciosa.
4. Todos os testes devem usar banco temporário e diretório temporário (`override_settings(CAMINHO_BASE_PROJETOS=...)`), **nunca** escrevendo em pastas reais de projetos durante testes.
5. Ao concluir, criar `instrucoes/fotos.md` seguindo o padrão dos arquivos existentes na pasta `instrucoes/` e atualizar a documentação dos apps tocados (`portal`, `organizador`, `cadastros`).

---

## 3. Regras de Armazenamento Físico e Nomenclatura

### 3.1 Estrutura de pastas
Cada OS oficial (`cadastros.OrdemServico`) terá sua pasta de fotos no mesmo nível da pasta `Projetos/`:

```text
<CAMINHO_BASE_PROJETOS>/
└── <CLIENTE>/
    ├── backups/
    │   └── backup-<OS>-<DATA>/
    └── [<USINA ou UNIDADE_FABRIL>/]
        └── <NUMERO_OS - NOME_OS>/
            ├── Projetos/                 # documentos técnicos (app organizador)
            └── Fotos/                    # novo nível para registro fotográfico (app fotos)
                └── <Nome do Serviço>/
                    ├── .thumbs/          # miniaturas otimizadas (ocultas/uso interno)
                    ├── 2026-12-10-001.jpg
                    ├── 2026-12-10-002.jpg
                    └── 2026-12-11-001.jpg
```

Regras obrigatórias de caminho:
- Se já existir um registro `organizador.OrdemServico` vinculado à `cadastros.OrdemServico` (`ordem_cadastros`), reutilizar exatamente o mesmo `caminho_pasta` dele para evitar divergência de diretórios.
- Caso contrário, derivar o caminho com a mesma regra de `organizador.models.estrutura.OrdemServico` (`CLIENTE / [USINA ou UNIDADE_FABRIL] / <OS - NOME>`), usando `sanitizar_segmento` de `organizador/sync_fs.py`.
- O nome da subpasta do serviço deve ser sanitizado com `sanitizar_segmento` e validado de forma case-insensitive e sem acentos duplicados dentro da mesma OS (evitando conflito no Windows entre `Reforma do Estator` e `reforma do estator`).
- Sempre validar **path containment** (garantir via `os.path.commonpath` que todo arquivo lido/servido/movido pertence a `CAMINHO_BASE_PROJETOS`) contra path traversal.

### 3.2 Nomenclatura das fotos (`AAAA-MM-DD-NNN.ext`)
- Formato obrigatório da cópia anexada na pasta do serviço:
  `YYYY-MM-DD-NNN.<ext>` (ex.: `2026-12-10-001.jpg`, `2026-12-10-002.jpg`).
- Usar zero à esquerda em mês (`01`–`12`), dia (`01`–`31`) e sequencial (`001`–`999`, expandindo para `1000`+ se ultrapassar 999) para garantir ordenação cronológica exata no Windows Explorer.
- **Resolução da data (`data_referencia`):**
  1. Se o usuário informar uma data manual no upload, usar a data manual (`origem_data = "manual"`).
  2. Caso contrário, ler os metadados EXIF da imagem (`DateTimeOriginal` → fallback `DateTimeDigitized` → fallback `DateTime`) e usar a data extraída (`origem_data = "exif"`).
  3. Se a foto não possuir EXIF válido, usar a data local atual do upload (`timezone.localdate()`, `origem_data = "upload"`).
- **Cálculo do sequencial (`NNN`) sem colisão:**
  - **Nunca** usar `total_de_fotos + 1` (pois excluir uma foto intermediária causaria colisão).
  - Calcular `max(sequencial_existente_na_data) + 1` verificando **tanto o banco (`FotoOS`) quanto os arquivos físicos existentes na pasta do serviço**, dentro de bloco transacional (`transaction.atomic()`).
- **Extensões aceitas:** `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`, `.tiff` (normalizadas em minúsculas; `.jpeg` pode ser preservado ou padronizado como `.jpg`). Se `pillow-heif` estiver instalado, aceitar `.heic`/`.heif` convertendo a cópia salva para `.jpg`; se não estiver instalado, rejeitar com mensagem clara orientando conversão para JPG.
- **Deduplicação por conteúdo:** calcular `hash_sha256` do arquivo original; impedir duplicação dentro do mesmo serviço e retornar no resumo do lote quantas fotos foram adicionadas, ignoradas por duplicidade e rejeitadas por erro.

### 3.3 Miniaturas (Thumbnails) e Performance na Rede
- Ao salvar cada foto original em `Fotos/<Serviço>/AAAA-MM-DD-NNN.ext`:
  - Validar que o arquivo é realmente uma imagem íntegra via `Pillow`.
  - Gerar automaticamente uma miniatura leve (em quadrado de `480px`, qualidade ~80%, formato `.webp` ou `.jpg`) dentro de `Fotos/<Serviço>/.thumbs/`, aplicando `ImageOps.exif_transpose` para corrigir orientação de fotos tiradas na vertical no celular.
  - Extrair e persistir `largura_px`, `altura_px` (já considerando orientação) e `tamanho_bytes`.
- O endpoint de visualização de imagem deve servir miniaturas na galeria e o original apenas sob demanda (Lightbox / download), com `FileResponse`, `ETag` e `Cache-Control: private, max-age=3600`.

### 3.4 Exclusão Segura e Sincronização com Disco
- Ao excluir uma foto ou um serviço inteiro, **não apagar definitivamente**: mover os arquivos originais para `<CLIENTE>/backups/backup-<OS>-<DATA>/` (reutilizando `gerar_caminho_backup` e `podar_pastas_vazias` de `organizador/sync_fs.py`) e remover apenas as miniaturas em `.thumbs/`.
- Ao renomear um serviço, renomear a pasta física correspondente de forma segura e atualizar `caminho_arquivo` e `caminho_thumb` das fotos vinculadas dentro de transação.
- Disponibilizar ação **"Sincronizar pasta"** por serviço para indexar imagens copiadas manualmente pelo Windows Explorer para `Fotos/<Serviço>/` (aplicando nomenclatura padrão ou indexando sem perda e gerando as miniaturas faltantes).

---

## 4. Modelagem de Dados (`fotos/models/`)

Criar pacote modular `fotos/models/` (`__init__.py`, `servicos.py`, `fotos.py`):

### 4.1 `ServicoFotosOS` (`fotos/models/servicos.py`)
Representa cada pasta/serviço fotográfico dentro de uma OS (ex.: *Reforma do Estator*, *Recuperação das Bobinas*, *Isolação das Bobinas*):
- `ordem_servico`: `ForeignKey("cadastros.OrdemServico", on_delete=models.PROTECT, related_name="servicos_fotos")`
- `nome`: `CharField("Nome do serviço", max_length=150)`
- `nome_pasta`: `CharField("Nome da pasta", max_length=160)` (derivado de `sanitizar_segmento(nome)`)
- `nome_normalizado`: `CharField(max_length=160, db_index=True)` (sem acentos e em minúsculas, para unicidade real por OS no Windows)
- `descricao`: `TextField("Descrição / Observações", blank=True)`
- `criado_por`: `ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="servicos_fotos_criados")`
- `criado_em`: `DateTimeField(auto_now_add=True)`
- `atualizado_em`: `DateTimeField(auto_now=True)`
- `Meta.constraints`: `UniqueConstraint(fields=("ordem_servico", "nome_normalizado"), name="uniq_servico_fotos_os_nome_norm")`

**Datas exibidas em cada serviço:**
- **Primeira alteração:** menor data entre `MIN(fotos.criado_em)` (ou `criado_em` do serviço quando ainda não houver fotos).
- **Última alteração:** maior data entre `atualizado_em` do serviço e `MAX(fotos.atualizado_em)`.

**Sugestões padrão de serviços** (constante configurável em `fotos/constants.py`, usada como autocomplete/chips no modal de criação sem impedir digitação livre):
- `Recebimento e Inspeção Inicial`
- `Desmontagem`
- `Reforma do Estator`
- `Recuperação das Bobinas`
- `Isolação das Bobinas`
- `Montagem e Acabamento`
- `Ensaios Elétricos e Mecânicos`
- `Expedição`
- *(Complementar dinamicamente com `ordem_servico.tipos_servico_labels` e `ordem_servico.componentes_labels` já cadastrados na OS.)*

### 4.2 `FotoOS` (`fotos/models/fotos.py`)
Representa cada foto anexada em um serviço:
- `servico`: `ForeignKey(ServicoFotosOS, on_delete=models.CASCADE, related_name="fotos")`
- `nome_arquivo`: `CharField(max_length=255)` (ex.: `2026-12-10-001.jpg`)
- `nome_original`: `CharField(max_length=255, blank=True)` (rastreabilidade do arquivo enviado)
- `caminho_arquivo`: `CharField(max_length=600)`
- `caminho_thumb`: `CharField(max_length=600, blank=True)`
- `hash_sha256`: `CharField(max_length=64, db_index=True, blank=True)`
- `data_referencia`: `DateField(db_index=True)` (data refletida no nome `AAAA-MM-DD`)
- `sequencial_dia`: `PositiveIntegerField()`
- `data_captura_exif`: `DateTimeField(null=True, blank=True)`
- `origem_data`: `CharField(max_length=12, choices=[("exif", "EXIF da câmera"), ("upload", "Data do envio"), ("manual", "Data informada")], default="upload")`
- `largura_px`: `PositiveIntegerField(null=True, blank=True)`
- `altura_px`: `PositiveIntegerField(null=True, blank=True)`
- `tamanho_bytes`: `PositiveIntegerField(null=True, blank=True)`
- **Autores / Responsáveis:**
  - `fotografo_usuario`: `ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fotos_registradas")`
  - `fotografo_funcionario`: `ForeignKey("pcp.Funcionario", on_delete=models.SET_NULL, null=True, blank=True, related_name="fotos_registradas")`
  - `fotografo_nome`: `CharField("Quem tirou a foto", max_length=150, blank=True)` *(snapshot textual preenchido sempre que houver vínculo, preservando histórico caso usuário/funcionário seja desativado ou renomeado)*
  - `enviado_por`: `ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fotos_enviadas")`
- **Metadados de engenharia (escopo inicial):**
  - `legenda`: `CharField("Legenda / Descrição", max_length=300, blank=True)`
  - `etapa`: `CharField("Etapa", max_length=20, choices=[("", "Sem etapa"), ("antes", "Antes"), ("durante", "Durante"), ("depois", "Depois"), ("pendencia", "Pendência / Não conformidade")], blank=True, default="")`
  - `destaque_relatorio`: `BooleanField("Destaque para relatório", default=False, db_index=True)`
- `criado_em`: `DateTimeField(auto_now_add=True)`
- `atualizado_em`: `DateTimeField(auto_now=True)`
- `Meta`:
  - `ordering = ["-data_referencia", "-sequencial_dia", "-id"]`
  - `UniqueConstraint(fields=("servico", "nome_arquivo"), name="uniq_foto_os_servico_nome")`
  - `UniqueConstraint(fields=("servico", "hash_sha256"), condition=~Q(hash_sha256=""), name="uniq_foto_os_servico_hash")`

### 4.3 Regra da Lista "Foto tirada por" (`fotografos_service.py`)
Quem faz o upload no sistema frequentemente não é quem tirou a foto em campo/oficina. Por isso, o campo **Foto tirada por** é separado de `enviado_por` e alimentado por uma lista unificada:
- **Composição da lista:** união deduplicada dos **usuários cadastrados ativos** (`User.objects.filter(is_active=True)`, respeitando `PerfilUsuario.nome_exibicao` quando existir) com o **quadro de funcionários ativos do PCP** (`pcp.models.funcionarios.Funcionario.objects.filter(ativo=True)`).
- **Deduplicação:**
  1. Se um `Funcionario` possuir `usuario_sistema_id`, mesclar ambos em **uma única opção** carregando os dois IDs (`usuario_id` e `funcionario_id`) e rótulo ex.: `Nome Completo — Cargo (Usuário)`.
  2. Se um `Funcionario` não tiver `usuario_sistema`, incluir como opção própria (`funcionario:<id>`, exibindo `Nome — Cargo`).
  3. Usuários sem vínculo em `Funcionario` entram como opção própria (`usuario:<id>`, exibindo `Nome — Função/Perfil` se existir).
  4. Ordenação alfabética por nome de exibição.
- **No upload:** permitir escolher o fotógrafo uma única vez para todo o lote enviado (opcional ou obrigatório conforme preferir, recomendado **seleção explícita com padrão vazio** para não atribuir erroneamente a quem está fazendo upload), e permitir editar depois individualmente ou em massa.

> **Nota para confirmação rápida antes da execução:** a regra acima implementa a **união deduplicada** (Usuários Ativos ∪ Funcionários Ativos, mesclando quem está nos dois) para que tanto técnicos de campo sem login quanto engenheiros sem cadastro de operador possam ser selecionados. Caso deseje literalmente apenas pessoas presentes em ambas as tabelas simultaneamente, ajustar o filtro em `fotografos_service.py`.

---

## 5. Arquitetura Backend (`fotos/`)

Seguir estritamente o padrão modular do projeto (sem views monolíticas):

```text
sistema_geradores/fotos/
├── __init__.py
├── apps.py
├── admin.py
├── constants.py                    # extensões, etapas, sugestões padrão de serviços
├── urls.py
├── models/
│   ├── __init__.py
│   ├── servicos.py                 # ServicoFotosOS
│   └── fotos.py                    # FotoOS
├── services/
│   ├── __init__.py
│   ├── imagem_service.py           # validação Pillow, leitura EXIF, exif_transpose, thumbnails
│   ├── storage_service.py          # resolução caminho OS/Fotos, sequencial, cópia, backup, sync
│   ├── fotografos_service.py       # lista unificada (User + pcp.Funcionario) e resolução
│   ├── galeria_service.py          # queries agregadas, serialização OS/serviços/fotos
│   └── zip_service.py              # geração de ZIP por serviço, seleção ou OS
├── views/
│   ├── __init__.py
│   ├── paginas.py                  # views HTML (lista de OS e galeria da OS)
│   ├── api_galeria.py              # APIs de listagem de OS, galeria da OS, CRUD de serviços
│   ├── api_fotos.py                # upload em lote, edição, ação em massa, sincronização
│   └── arquivos.py                 # entrega segura de thumb/original e download ZIP
├── templates/fotos/
│   ├── lista_os.html               # shell React versionado com {{ react_build_version }}
│   └── galeria_os.html             # shell React versionado com {{ react_build_version }}
├── migrations/
└── tests.py
```

### Rotas (`fotos/urls.py`, montadas em `/fotos/` via `sistema/urls.py`)
Usar prefixo `/api/` nos endpoints JSON para compatibilidade automática com `AutenticacaoObrigatoriaMiddleware` e `BarraFlutuanteGlobalMiddleware` em `sistema/middleware.py`:

- **Páginas HTML:**
  - `GET /fotos/` (`fotos:lista_os`) — Painel de OSs com registro fotográfico.
  - `GET /fotos/os/<int:os_id>/` (`fotos:galeria_os`) — Galeria fotográfica da OS por serviço.
- **Endpoints JSON (`/fotos/api/...`):**
  - `GET /fotos/api/os/` — Listagem paginada/filtrável de OSs (busca por nº, cliente, usina/planta; filtro "todas" vs "com fotos"; totais de serviços/fotos e até 3 miniaturas de capa recentes).
  - `GET /fotos/api/os/<int:os_id>/galeria/` — Dados completos da OS, lista de fotógrafos, sugestões de serviço e blocos de serviços com: `id`, `nome`, `nome_pasta`, `descricao`, `total_fotos`, `primeira_alteracao_em`, `ultima_alteracao_em` e `fotos_preview` (as **5 primeiras miniaturas** ordenadas).
  - `POST /fotos/api/os/<int:os_id>/servicos/` — Cria novo serviço e sua pasta física.
  - `PATCH /fotos/api/servicos/<int:servico_id>/` — Edita nome/descrição (renomeando a pasta física com segurança).
  - `DELETE /fotos/api/servicos/<int:servico_id>/` — Move arquivos do serviço para backup e remove registro.
  - `GET /fotos/api/servicos/<int:servico_id>/fotos/` — Retorna **todas** as fotos do serviço (filtros: `etapa`, `fotografo`, `data_inicio`, `data_fim`, `apenas_destaque`, `busca`, `ordem`).
  - `POST /fotos/api/servicos/<int:servico_id>/upload/` — Upload em lote (`multipart/form-data`: `arquivos[]`, `fotografo_key`, `etapa`, `data_manual`, `legenda`, `destaque_relatorio`). Retorna lista de criadas + resumo (`adicionadas`, `duplicadas`, `erros`).
  - `POST /fotos/api/servicos/<int:servico_id>/sincronizar/` — Sincroniza imagens copiadas manualmente na pasta física do serviço.
  - `PATCH /fotos/api/fotos/<int:foto_id>/` — Atualiza `legenda`, `etapa`, `destaque_relatorio` e `fotografo_key`.
  - `POST /fotos/api/fotos/acao-lote/` — Ações em massa (`definir_fotografo`, `definir_etapa`, `marcar_destaque`, `mover_servico`, `excluir`).
- **Arquivos e Downloads:**
  - `GET /fotos/arquivo/<int:foto_id>/thumb/` — Miniatura otimizada (fallback regenera thumb sob demanda se ausente).
  - `GET /fotos/arquivo/<int:foto_id>/original/` — Arquivo original (`?download=1` força `Content-Disposition: attachment`).
  - `GET /fotos/servicos/<int:servico_id>/zip/` — Baixa ZIP com todas as fotos do serviço (sem `.thumbs/`).
  - `POST /fotos/os/<int:os_id>/zip/` — Baixa ZIP da OS inteira (com subpastas por serviço) ou apenas dos `foto_ids` selecionados.

---

## 6. Arquitetura Frontend React (`frontend/src/apps/fotos/`)

Seguir o padrão dos apps modernos do projeto (Tailwind + Lucide + TypeScript estrito, sem duplicar lógica de negócio no React):

```text
frontend/src/
├── entries/
│   ├── fotos_lista.tsx
│   └── fotos_os.tsx
└── apps/fotos/
    ├── types.ts
    ├── services/
    │   └── fotosApi.ts
    ├── hooks/
    │   ├── useFotosLista.ts
    │   └── useFotosOs.ts
    ├── FotosListaApp.tsx               # listagem de OSs e atalho para anexar fotos
    ├── FotosOsApp.tsx                  # coordenador da galeria da OS
    └── components/
        ├── OsFotosHeader.tsx           # resumo da OS, busca/filtros, "+ Novo Serviço", "+ Enviar Fotos", "ZIP da OS"
        ├── ServicoGaleriaCard.tsx      # título, 1ª/última alteração, 5 miniaturas, "+N Ver todas", dropzone
        ├── NovoServicoModal.tsx        # criação/edição de serviço com sugestões rápidas
        ├── UploadFotosModal.tsx        # drag&drop múltiplo, Ctrl+V, fotógrafo, etapa, data manual, progresso
        ├── ServicoTodasFotosModal.tsx  # galeria completa do serviço (agrupada por data + seleção múltipla + ações em lote)
        └── FotoLightboxModal.tsx       # visualização em tela cheia, zoom, ←/→/Esc, edição inline de metadados
```

### Experiência de Uso e Layout (Diretrizes Visuais)
1. **Tela `/fotos/` (`FotosListaApp`):**
   - Visual limpo em cards/tabela de OSs com filtro rápido por número da OS, cliente, usina/planta e alternância *"Apenas OSs com fotos"* / *"Todas as OSs"*.
   - Cada OS mostra: número, nome, cliente/usina, quantidade de serviços, total de fotos, data da última foto e até 3 miniaturas de prévia.
   - Botão direto **"Abrir galeria"** (e atalho para já criar o primeiro serviço quando a OS ainda não tem fotos).

2. **Tela `/fotos/os/<id>/` (`FotosOsApp`):**
   - **Cabeçalho:** breadcrumb (`Portal > Fotos > OS`), dados da OS, seletor rápido para alternar de OS, filtros rápidos (`etapa`, `fotógrafo`, `somente destaques`, busca textual), botão **"+ Novo Serviço"**, **"+ Enviar Fotos"** e **"Baixar ZIP da OS"**.
   - **Blocos de Serviço (`ServicoGaleriaCard`):**
     - **Cabeçalho do serviço:** título em destaque (ex.: *Reforma do Estator*), badge com contagem (`24 fotos`), linha discreta com **1ª alteração:** `dd/mm/aaaa` e **Última alteração:** `dd/mm/aaaa`, e botões de ação (`+ Enviar fotos`, `Ver todas`, `ZIP`, menu `Renomear / Sincronizar pasta / Excluir`).
     - **Galeria resumida logo abaixo do título:** grade responsiva com as **5 primeiras miniaturas** em proporção fixa (`aspect-[4/3]`, `object-cover`, `loading="lazy"`).
     - Quando houver mais de 5 fotos, a 5ª miniatura (ou card/faixa adjacente) exibe overlay claro **`+19 fotos • Ver todas`**.
     - Hover na miniatura mostra discretamente: nome do arquivo (`2026-12-10-001.jpg`), badge da etapa (se houver), ícone de estrela (se destaque) e nome de quem tirou.
     - **Dropzone integrada:** arrastar fotos do computador para cima do card do serviço já abre o modal de envio com aquele serviço pré-selecionado e os arquivos carregados.
   - **Visão "Ver todas" (`ServicoTodasFotosModal`):**
     - Exibe todas as fotos do serviço **agrupadas por data** (`10/12/2026`, `09/12/2026`, ...), com filtros por etapa, fotógrafo e destaque.
     - Modo **seleção múltipla** com barra de ações em lote: *Baixar ZIP selecionadas*, *Definir fotógrafo*, *Alterar etapa*, *Marcar/Desmarcar destaque*, *Mover para outro serviço* e *Excluir*.
   - **Modal de Upload (`UploadFotosModal`):**
     - Seleção múltipla, drag & drop e **colar imagem (`Ctrl+V`)**.
     - Campos do lote: Serviço (ou criar novo inline), **Quem tirou a foto** (select pesquisável com a lista unificada de usuários + funcionários), Etapa (*Sem etapa / Antes / Durante / Depois / Pendência*), Data manual opcional (aviso: *"Deixe vazio para usar a data EXIF da foto, com fallback para hoje"*), Legenda opcional e flag *Destaque para relatório*.
     - Pré-visualização das miniaturas escolhidas, barra de progresso e resumo ao concluir (enviadas, duplicadas ignoradas, erros).
   - **Lightbox (`FotoLightboxModal`):**
     - Foto em alta resolução com zoom, navegação por setas do teclado (`←` / `→`) e `Esc` para fechar.
     - Painel lateral com: nome padronizado, nome original, data (`EXIF` / `Upload` / `Manual`), dimensões/tamanho, quem enviou, e edição rápida inline de **Quem tirou a foto**, **Etapa**, **Legenda** e **Destaque para relatório**, além de botões *Baixar original* e *Excluir*.

---

## 7. Integrações com Apps Existentes

Alterar apenas o necessário nos apps existentes:
1. **`sistema/settings.py`:** adicionar `'fotos'` em `INSTALLED_APPS`.
2. **`sistema/urls.py`:** registrar `path("fotos/", include("fotos.urls"))`.
3. **`cadastros/models.py`:** incluir `"fotos"` em `APPS_SISTEMA_PERMISSOES` para que `PerfilUsuario.configurar_grupos_permissao()` aplique permissões automaticamente aos grupos.
4. **`portal/views.py` e `frontend/src/apps/portal/PortalApp.tsx`:**
   - Adicionar `"fotos": reverse("fotos:lista_os")` em `urls` (e estatística opcional de fotos/serviços se útil).
   - Criar o **card "Registro Fotográfico / Fotos"** no Portal (ícone `Camera` do `lucide-react`, categoria `engenharia`, keywords `fotos imagens galeria os reforma campo`).
5. **`organizador/views/os_detalhe.py` e `frontend/src/apps/organizador/OrganizadorDetalheApp.tsx`:**
   - Expor link rápido **"Fotos da OS"** (quando `os_obj.ordem_cadastros_id` existir) apontando para `/fotos/os/<ordem_cadastros_id>/` (com badge de contagem de fotos daquela OS).
6. **`frontend/vite.config.ts`:** adicionar os novos entrypoints `fotos_lista` e `fotos_os` em `rollupOptions.input`.

---

## 8. Critérios de Aceite e Validação

### Backend (`python manage.py test fotos`)
Criar testes cobrindo no mínimo:
- Criação de serviço sanitizando nome da pasta e bloqueando duplicata por diferença de acento/caixa na mesma OS.
- Resolução do caminho físico respeitando `organizador.OrdemServico.caminho_pasta` quando existir e derivando corretamente quando não existir.
- Upload múltiplo gerando cópias em `Fotos/<Serviço>/AAAA-MM-DD-NNN.ext`:
  - extraindo data real de EXIF quando presente;
  - fazendo fallback para data do upload quando sem EXIF;
  - respeitando data manual quando informada;
  - incrementando sequencial sem colisão após exclusão de foto intermediária (ex.: após excluir `-002`, próxima deve ser `-004`, nunca `-002` ou `-003`).
- Deduplicação por `hash_sha256` no mesmo serviço (sem impedir a mesma foto em serviços diferentes se necessário).
- Geração automática de thumbnail em `.thumbs/` com `exif_transpose` e entrega autenticada via endpoint (retornando `401`/`302` para anônimo e bloqueando path traversal).
- Lista unificada de fotógrafos deduplicando `pcp.Funcionario` vinculado a `User` (`usuario_sistema`) e mantendo separados funcionários sem login e usuários sem cadastro de funcionário.
- Persistência de `fotografo_*`, `legenda`, `etapa`, `destaque_relatorio` e ações em lote (incluindo mover foto para outro serviço movendo o arquivo físico e regenerando nome/sequencial no destino sem colisão).
- Cálculo exato de `primeira_alteracao_em`, `ultima_alteracao_em` e recorte de 5 miniaturas na galeria da OS.
- Renomeação de serviço atualizando pasta física e caminhos no banco.
- Exclusão de foto e serviço movendo arquivos para `<CLIENTE>/backups/backup-<OS>-<DATA>/`.
- Download de ZIP por serviço e por OS sem incluir arquivos de `.thumbs/`.
- Sincronização de pasta indexando imagem colocada manualmente no disco.

### Frontend (`frontend/`)
- Executar `npm run typecheck` e `npm run build` sem erros.
- Conferir que os bundles `fotos_lista.js` e `fotos_os.js` foram gerados em `static/react/`.

### Documentação
- Criar `instrucoes/fotos.md` descrevendo escopo, funcionalidades, rotas, modelos, serviços, views, frontend e integrações no padrão dos demais arquivos da pasta `instrucoes/`.
- Atualizar `instrucoes/organizador.md` caso haja alteração visível na tela de detalhe da OS.
