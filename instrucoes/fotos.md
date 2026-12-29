# App Fotos — Registro Fotográfico por OS

## Escopo

O app fotos registra imagens e vídeos de campo e oficina associados a cadastros.OrdemServico. Cada serviço da OS possui uma galeria independente. Os arquivos ficam sob CAMINHO_BASE_PROJETOS e reutilizam organizador.OrdemServico.caminho_pasta quando a OS está vinculada ao Organizador.

A implementação está integrada: o app consta em INSTALLED_APPS, as URLs estão montadas em /fotos/, os grupos de permissão consideram fotos, o Portal apresenta o card e o detalhe do Organizador mostra o atalho para OS oficial vinculada. O app aceita imagens e MP4; conversão de outros formatos de vídeo está indisponível sem FFmpeg.

## Modelos

- `ServicoFotosOS` (`fotos/models/servicos.py`): OS, nome e nome sanitizado da pasta, nome normalizado sem acentos/caixa, descrição e autoria temporal. A restrição única é por OS + nome normalizado.
- FotoOS (fotos/models/fotos.py): nome original e padronizado, tipo de mídia (imagem/vídeo), caminhos de original e thumbnail opcional, hash SHA-256, data/sequencial, origem EXIF/manual/upload, dimensões de imagem, fotógrafo, remetente, legenda, etapa e destaque para relatório.
- A migração inicial fotos.0001_initial cria o esquema do app e depende de cadastros.0066, pcp.0003 e do usuário configurado no Django; aplicar com python manage.py migrate fotos.

## Arquivos principais

- fotos/constants.py: formatos de imagem e vídeo aceitos, etapas, qualidade de thumbnail, sugestões de serviços e normalização de nomes; sistema/settings.py define FOTOS_LIMITE_VIDEO_BYTES (500 MiB por padrão).
- `fotos/services/imagem_service.py`: valida imagem com Pillow (`abrir_imagem_segura` com limite de bytes/pixels e opção de quadro único), obtém EXIF, aplica orientação EXIF uma única vez, calcula hash SHA-256 sobre o arquivo efetivamente salvo e cria thumbnail WebP proporcional (`gerar_miniatura_webp`, sem barras brancas); HEIC/HEIF requer `pillow-heif` opcional.
- `fotos/services/edicao_imagem_service.py`: gera prévia PNG orientada de até 1.600 px (`gerar_previa_edicao`) com token de versão derivado de ID, serviço e SHA-256 dos bytes lidos (`calcular_versao_foto`), processa recorte retangular livre e rotação de 90°/180°/270° em pixels reais (JPEG, PNG, WebP, BMP e TIFF estáticos, preservando transparência/perfil ICC e removendo EXIF obsoleto) e coordena o salvamento como nova foto ou substituição no arquivo com compensação de erro.
- fotos/services/video_service.py e midia_service.py: aceitam MP4 com validação do contêiner, hash em blocos e limite configurado; formatos alternativos de vídeo são rejeitados porque FFmpeg não está instalado. O original é copiado em fluxo, sem carregá-lo inteiro na memória.
- `fotos/services/storage_service.py`: resolve caminhos contidos sob a raiz, cria/renomeia serviços sob lock canônico (`ServicoFotosOS` → `FotoOS`), reserva sequenciais com retentativa em colisão de nome, grava originais em fluxo e thumbnails opcionais, detecta duplicatas, move arquivos para backup, realiza cópia de backup da edição (`copiar_para_backup_edicao`) + substituição atômica por `os.replace` com restauração (`substituir_arquivos_foto_com_backup` / `restaurar_substituicao_foto`), e sincroniza apenas arquivos novos da pasta (ignorando `.thumbs`, temporários `.edit-*` e nomes já cadastrados).
- `fotos/services/permissoes_service.py`: centraliza regras de permissão por perfil (`TOTAL`/`GESTAO`/`OPERACAO`/`LEITURA` e permissões Django `fotos.*`) e serializa flags de ações para a UI.
- `fotos/services/fotografos_service.py`: combina usuários ativos e funcionários ativos do PCP, une pares ligados por `usuario_sistema` e resolve as opções no upload/edição.
- `fotos/services/galeria_service.py`: consultas e serialização de OS, serviço, fotos (versionando `original_url` e `thumb_url` de imagens com `?v=<hash_sha256>` sem alterar vídeos), filtros, permissões e datas de alteração.
- `fotos/services/zip_service.py`: gera ZIP de serviço ou OS usando `ZIP_STORED` para mídias já comprimidas (`.jpg`, `.png`, `.webp`, `.mp4`), bloqueia ZIP vazio e inclui somente originais cadastrados.
- `fotos/services/relatorio_pdf_service.py`: base estrutural para Relatório Fotográfico em PDF (`ConfiguracaoRelatorioFotos`, `coletar_dados_relatorio_os` e `gerar_pdf_relatorio_fotos` via ReportLab), pronta para futura adequação ao layout visual institucional da empresa.
- `fotos/views/paginas.py`: shells HTML autenticados da lista e galeria.
- `fotos/views/api_galeria.py`: lista/pesquisa OS, retorna galeria e cria/edita/exclui serviços.
- `fotos/views/api_fotos.py`: upload, edição de metadados, sincronização e ações em lote (com exclusão sob locks canônicos).
- `fotos/views/api_edicao_imagem.py`: endpoint `GET`/`POST` `/fotos/api/fotos/<foto_id>/edicao-imagem/` (`fotos:api_edicao_imagem`) para prévia PNG (`Cache-Control: private, no-store`, `X-Foto-Largura`, `X-Foto-Altura`, `X-Foto-Versao`) e salvamento de recorte/rotação com validação estrita de contrato, permissões (`editar_midia` ou `enviar_midia` para prévia, `editar_midia` para substituir arquivo, `enviar_midia` para salvar nova foto) e códigos de erro (`imagem_alterada`, `duplicada`, `armazenamento_indisponivel`).
- `fotos/views/arquivos.py`: entrega autenticada de originais, thumbnails (com regeneração protegida por lock/hash contra corrida de edição) e ZIPs; transmite MP4 com suporte a requisições HTTP Range para reprodução e busca por trecho.
- `fotos/views/utils.py`: leitura JSON e formatação de erros de validação.
- `fotos/templates/fotos/`: templates shell React com `json_script` e versão de build.

## Armazenamento e nomenclatura

- Caminho: `<raiz>/<cliente>/<usina-ou-unidade>/<OS>/Fotos/<serviço>/`.
- Nome de mídia: AAAA-MM-DD-NNN.ext; a data manual tem prioridade, imagens usam EXIF quando disponível e vídeos ou imagens sem EXIF usam a data local do upload. A sequência não reutiliza lacunas.
- A deduplicação SHA-256 é limitada ao serviço.
- Miniaturas proporcionais (lado maior até 480 px) são geradas para imagens em `.thumbs/`. Como FFmpeg não está disponível, vídeos MP4 aparecem com um marcador e são reproduzidos sob demanda no visualizador.
- Exclusões movem os originais para `<cliente>/backups/backup-<OS>-<data>/Fotos/<serviço>/`; thumbnails são removidas. A resolução de caminhos bloqueia saída de `CAMINHO_BASE_PROJETOS`.
- **Edição de imagem e recuperação de substituição interrompida**:
  - **Salvar como nova foto** (recorte ou rotação) cria outro sequencial na mesma `data_referencia`, herda `origem_data`, `data_captura_exif`, identidade do fotógrafo (`usuario`/`funcionario`/`nome`), `etapa` e `legenda`, registra quem salvou como `enviado_por` e mantém `destaque_relatorio=False`.
  - **Salvar no arquivo** (somente rotação) gera temporários exclusivos (`.edit-<id>-<token>.tmp` e `.edit-thumb-<id>-<token>.tmp`) no mesmo sistema de arquivos, copia o original anterior para `<cliente>/backups/backup-<OS>-<data>/Fotos/EdicaoImagem/<serviço>/foto-<id>-<nome_arquivo>` e substitui original e miniatura via `os.replace`.
  - Em interrupção abrupta do processo durante uma substituição: localize o backup em `.../Fotos/EdicaoImagem/<serviço>/foto-<id>-...`, compare o SHA-256 do arquivo ativo em disco com `FotoOS.hash_sha256` no banco antes de agir (para não sobrescrever uma edição posterior válida); se o banco ainda apontar para o hash antigo, copie o backup de volta para `FotoOS.caminho_arquivo`, remova eventuais `.edit-*` órfãos e remova a miniatura desatualizada em `.thumbs/` para regeneração automática no próximo acesso.

## Navegação pela Central de Projetos

A rota global de Fotos reaproveita a lista de galerias. A API de lista aceita `contexto=projetos` para devolver links que abrem a galeria dentro da Central. `fotos/views/paginas.py` fornece o retorno contextual a Todos os projetos. Permissões, upload e downloads continuam pelos endpoints originais.

## Rotas

As rotas desta app estão montadas no URLconf principal sob /fotos/ e usam o namespace fotos.

- Páginas: `GET /fotos/`, `GET /fotos/os/<os_id>/`.
- APIs: `GET /fotos/api/os/`, `GET /fotos/api/os/<os_id>/galeria/`, `POST /fotos/api/os/<os_id>/servicos/`, `PATCH|DELETE /fotos/api/servicos/<servico_id>/`, `GET /fotos/api/servicos/<servico_id>/fotos/`, `POST /fotos/api/servicos/<servico_id>/upload/`, `POST /fotos/api/servicos/<servico_id>/sincronizar/`, `PATCH /fotos/api/fotos/<foto_id>/`, `GET|POST /fotos/api/fotos/<foto_id>/edicao-imagem/`, `POST /fotos/api/fotos/acao-lote/`.
- Arquivos e exportações: `/fotos/arquivo/<foto_id>/thumb/`, `/fotos/arquivo/<foto_id>/original/`, `/fotos/servicos/<servico_id>/zip/`, `/fotos/os/<os_id>/zip/`, `/fotos/os/<os_id>/relatorio-pdf/` (base rascunho de relatório PDF; aceita `?apenas_destaques=1`, `?servico_id=<id>`, `?fotos_por_pagina=2|4`).
- As páginas e endpoints exigem login e verificam permissões por perfil (`add`/`change`/`delete` nas operações mutáveis); operações POST/PATCH/DELETE também usam proteção CSRF.

## Frontend

- `frontend/src/apps/fotos/types.ts`: contratos de resposta.
- `services/fotosApi.ts`: cliente HTTP, CSRF, `ErroApiFotos` (status + código), `listarFotos` com `page`, `page_size` e `AbortSignal`, exclusão unitária `excluirFoto(fotoId, osId)`, `obterPreviaEdicaoImagem` (Blob + headers `X-Foto-*`), `salvarEdicaoImagem`, upload com progresso e download ZIP.
- `hooks/useFotosLista.ts`, `hooks/useFotosOs.ts` e `hooks/useLightboxPaginado.ts`: carregamento de lista (com debounce e `AbortController`), galeria da OS e sessão de navegação paginada do Lightbox (índice global, navegação relativa `navegarDelta`, cache por página com chave `response.page`, proteção contra respostas antigas sobrescreverem edições recentes, cobertura explícita da prévia parcial, deduplicação de GETs, prefetch nas bordas de página e invalidação/atualização segura após edição ou exclusão).
- `FotosListaApp.tsx`: listagem de OS usando o cabeçalho compartilhado `frontend/src/components/CabecalhoListagem.tsx` (variante `slate`, largura `padrao` / `max-w-7xl`, link **Voltar ao Portal** via `initialData.portal_home`, sem ações no cabeçalho), preservando busca, filtro "Apenas OSs com mídias", cards de miniaturas, ordenação e paginação fornecidas pela API.
- `FotosOsApp.tsx`: coordena criação de serviços, upload, abertura direta do Lightbox pelas miniaturas dos cards (iniciando na prévia parcial com `ordem: 'recentes'`, navegação via `navegarDelta`, exclusão via `fotosApi.excluirFoto` e confirmação/recarga ao criar nova foto editada) e ações da galeria; `components/OsFotosHeader.tsx` renderiza o cabeçalho da OS, permissões, ZIP e menu rascunho de Relatório PDF.
- `components/ServicoGaleriaCard.tsx`: resumo, miniaturas clicáveis direto para o Lightbox, dropzone com feedback visual e menu do serviço fechando ao clicar fora/`Esc`.
- `components/NovoServicoModal.tsx`: criação/edição com sugestões de nomes.
- `components/UploadFotosModal.tsx`: envio em sublotes (com registro individual de sucesso/duplicidade/falha e botão de reenvio apenas das falhas), criação rápida de novo serviço inline, drag & drop, Ctrl+V, fotógrafo, etapa, data manual, legenda e progresso.
- `components/ServicoTodasFotosModal.tsx`: filtros (com debounce e `AbortController`), grupos por data, abertura do Lightbox na posição global da consulta filtrada reaproveitando a página exibida, navegação via `navegarDelta`, exclusão unitária via `fotosApi.excluirFoto`, recarga e confirmação preservando filtros/página quando uma nova foto é criada no editor, sincronização da página da grade ao fechar o Lightbox, restauração de foco para a grade, seleção e ações em lote respeitando permissões.
- `components/FotoLightboxModal.tsx`, `components/FotoLightboxPalco.tsx`, `components/FotoLightboxPainel.tsx` e `components/FotoEditorImagem.tsx`: visualizador em `<dialog>` nativo (`90vw × 90dvh` com fallback `90vh`), palco com zoom 50%–300% ancorado no cursor, PAN por botão esquerdo/scroll e reset ao alterar a URL versionada do original, painel com rolagem própria, URL de download montada via `URL` preservando `?v=<hash>`, botão **Editar imagem** e modo de edição embutido no mesmo diálogo (modos separados **Recortar** com seleção por ponteiro/alças/inputs em pixels e **Girar** em passos de 90° com prévia reenquadrada, confirmação explícita para substituir arquivo com backup, proteção de rascunho em clique fora/`Esc`, recarga em conflito 409 e devolução de foco).
- frontend/src/entries/fotos_lista.tsx e fotos_os.tsx estão registrados em frontend/vite.config.ts e geram os bundles fotos_lista.js e fotos_os.js.

## Validação

- Configuração de testes: fotos/test_settings.py reaproveita sistema.settings sem duplicar o app e usa fotos.test_urls; o runner Django cria e remove seu banco temporário.
- Testes: `& .\.venv\Scripts\python.exe .\sistema_geradores\manage.py test fotos --settings=fotos.test_settings`.
- Migrações: fotos.0001_initial cria o esquema; fotos.0002_fotoos_tipo_midia adiciona tipo_midia, preenchido como imagem para registros existentes.
- Frontend: `npm --prefix sistema_geradores/frontend run typecheck` (`tsc --noEmit`) e `npm --prefix sistema_geradores/frontend run build` verificam os contratos e geram os bundles em `static/react/` (`fotos_os.js` e chunks). A galeria reproduz MP4 no navegador; o limite padrão de cada vídeo é 500 MB e pode ser ajustado pela variável `FOTOS_LIMITE_VIDEO_BYTES`.
