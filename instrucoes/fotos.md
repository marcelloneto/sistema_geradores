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
- `fotos/services/imagem_service.py`: valida imagem com Pillow, obtém EXIF, aplica orientação EXIF e cria thumbnail WebP; HEIC/HEIF requer `pillow-heif` opcional.
- fotos/services/video_service.py e midia_service.py: aceitam MP4 com validação do contêiner, hash em blocos e limite configurado; formatos alternativos de vídeo são rejeitados porque FFmpeg não está instalado. O original é copiado em fluxo, sem carregá-lo inteiro na memória.
- fotos/services/storage_service.py: resolve caminhos contidos sob a raiz, cria/renomeia serviços, reserva sequenciais, grava originais em fluxo e thumbnails opcionais, detecta duplicatas, move arquivos para backup e sincroniza imagens e MP4s.
- `fotos/services/fotografos_service.py`: combina usuários ativos e funcionários ativos do PCP, une pares ligados por `usuario_sistema` e resolve as opções no upload/edição.
- `fotos/services/galeria_service.py`: consultas e serialização de OS, serviço, fotos, filtros e datas de alteração.
- fotos/services/zip_service.py: gera ZIP de serviço ou OS, inclui somente originais cadastrados, copia arquivos sem carregá-los em memória e não comprime vídeos MP4.
- `fotos/views/paginas.py`: shells HTML autenticados da lista e galeria.
- `fotos/views/api_galeria.py`: lista/pesquisa OS, retorna galeria e cria/edita/exclui serviços.
- `fotos/views/api_fotos.py`: upload, edição de metadados, sincronização e ações em lote.
- fotos/views/arquivos.py: entrega autenticada de originais, thumbnails e ZIPs; transmite MP4 com suporte a requisições HTTP Range para reprodução e busca por trecho.
- `fotos/views/utils.py`: leitura JSON e formatação de erros de validação.
- `fotos/templates/fotos/`: templates shell React com `json_script` e versão de build.

## Armazenamento e nomenclatura

- Caminho: `<raiz>/<cliente>/<usina-ou-unidade>/<OS>/Fotos/<serviço>/`.
- Nome de mídia: AAAA-MM-DD-NNN.ext; a data manual tem prioridade, imagens usam EXIF quando disponível e vídeos ou imagens sem EXIF usam a data local do upload. A sequência não reutiliza lacunas.
- A deduplicação SHA-256 é limitada ao serviço.
- Miniaturas quadradas de 480 px são geradas para imagens em .thumbs/. Como FFmpeg não está disponível, vídeos MP4 aparecem com um marcador e são reproduzidos sob demanda no visualizador.
- Exclusões movem os originais para `<cliente>/backups/backup-<OS>-<data>/Fotos/<serviço>/`; thumbnails são removidas. A resolução de caminhos bloqueia saída de `CAMINHO_BASE_PROJETOS`.

## Rotas

As rotas desta app estão montadas no URLconf principal sob /fotos/ e usam o namespace fotos.

- Páginas: `GET /fotos/`, `GET /fotos/os/<os_id>/`.
- APIs: `GET /fotos/api/os/`, `GET /fotos/api/os/<os_id>/galeria/`, `POST /fotos/api/os/<os_id>/servicos/`, `PATCH|DELETE /fotos/api/servicos/<servico_id>/`, `GET /fotos/api/servicos/<servico_id>/fotos/`, `POST /fotos/api/servicos/<servico_id>/upload/`, `POST /fotos/api/servicos/<servico_id>/sincronizar/`, `PATCH /fotos/api/fotos/<foto_id>/`, `POST /fotos/api/fotos/acao-lote/`.
- Arquivos: `/fotos/arquivo/<foto_id>/thumb/`, `/fotos/arquivo/<foto_id>/original/`, `/fotos/servicos/<servico_id>/zip/`, `/fotos/os/<os_id>/zip/`.
- As páginas e endpoints exigem login; operações POST/PATCH/DELETE também usam proteção CSRF.

## Frontend

- `frontend/src/apps/fotos/types.ts`: contratos de resposta.
- `services/fotosApi.ts`: cliente HTTP, CSRF, upload com progresso e download ZIP.
- `hooks/useFotosLista.ts` e `hooks/useFotosOs.ts`: carregamento de lista e galeria.
- `FotosListaApp.tsx`: pesquisa e cards de OS com totais e miniaturas.
- `FotosOsApp.tsx`: coordena criação de serviços, upload e ações da galeria; `components/OsFotosHeader.tsx` renderiza o cabeçalho da OS e ações rápidas.
- `components/ServicoGaleriaCard.tsx`: resumo, miniaturas, dropzone e menu do serviço.
- `components/NovoServicoModal.tsx`: criação/edição com sugestões de nomes.
- `components/UploadFotosModal.tsx`: lote, drag & drop, Ctrl+V, fotógrafo, etapa, data manual, legenda e progresso.
- `components/ServicoTodasFotosModal.tsx`: filtros, grupos por data, seleção e ações em lote.
- `components/FotoLightboxModal.tsx`: visualizador, zoom, navegação por teclado e edição de metadados.
- frontend/src/entries/fotos_lista.tsx e fotos_os.tsx estão registrados em frontend/vite.config.ts e geram os bundles fotos_lista.js e fotos_os.js.

## Validação

- Configuração de testes: fotos/test_settings.py reaproveita sistema.settings sem duplicar o app e usa fotos.test_urls; o runner Django cria e remove seu banco temporário.
- Testes: `python manage.py test fotos --settings=fotos.test_settings`.
- Migrações: fotos.0001_initial cria o esquema; fotos.0002_fotoos_tipo_midia adiciona tipo_midia, preenchido como imagem para registros existentes.
- Frontend: npm run typecheck e npm run build verificam os contratos e geram os bundles em static/react/. A galeria reproduz MP4 no navegador; o limite padrão de cada vídeo é 500 MB e pode ser ajustado pela variável FOTOS_LIMITE_VIDEO_BYTES.
