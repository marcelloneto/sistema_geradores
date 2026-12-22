from __future__ import annotations

import hashlib
import mimetypes
import os
from pathlib import Path

from uuid import uuid4

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, HttpResponseNotModified, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from cadastros.models import OrdemServico
from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.galeria_service import obter_foto
from fotos.services.imagem_service import processar_arquivo_caminho
from fotos.services.relatorio_pdf_service import ConfiguracaoRelatorioFotos, gerar_pdf_relatorio_fotos
from fotos.services.storage_service import caminho_contido
from fotos.services.zip_service import zip_os, zip_servico
from fotos.views.utils import ler_json, mensagens_validacao


def _resposta_arquivo(request, caminho: str, etag: str, nome: str, attachment: bool = False):
    if request.META.get("HTTP_IF_NONE_MATCH", "").strip() == etag:
        resposta = HttpResponseNotModified()
        resposta["ETag"] = etag
        resposta["Cache-Control"] = "private, max-age=3600"
        return resposta
    try:
        arquivo = open(caminho, "rb")
    except OSError as exc:
        raise Http404("Arquivo não encontrado.") from exc
    content_type = mimetypes.guess_type(nome)[0] or "application/octet-stream"
    resposta = FileResponse(arquivo, as_attachment=attachment, filename=nome if attachment else None, content_type=content_type)
    resposta["ETag"] = etag
    resposta["Cache-Control"] = "private, max-age=3600"
    return resposta


def _iterar_intervalo(caminho: str, inicio: int, fim: int, tamanho_bloco: int = 1024 * 1024):
    with open(caminho, "rb") as arquivo:
        arquivo.seek(inicio)
        restante = fim - inicio + 1
        while restante > 0:
            bloco = arquivo.read(min(tamanho_bloco, restante))
            if not bloco:
                break
            restante -= len(bloco)
            yield bloco


def _resposta_video(request, caminho: str, etag: str, nome: str):
    del nome
    if request.META.get("HTTP_IF_NONE_MATCH", "").strip() == etag:
        resposta = HttpResponseNotModified()
        resposta["ETag"] = etag
        resposta["Cache-Control"] = "private, max-age=3600"
        return resposta

    tamanho = os.path.getsize(caminho)
    faixa = request.headers.get("Range", "").strip()
    if_range = request.headers.get("If-Range")
    if if_range and if_range != etag:
        faixa = ""

    inicio, fim, status = 0, max(0, tamanho - 1), 200
    if faixa:
        try:
            unidade, valores = faixa.split("=", 1)
            if unidade.strip().lower() != "bytes" or "," in valores or tamanho == 0:
                raise ValueError
            inicio_texto, fim_texto = valores.split("-", 1)
            if inicio_texto:
                inicio = int(inicio_texto)
                fim = int(fim_texto) if fim_texto else tamanho - 1
            else:
                sufixo = int(fim_texto)
                if sufixo <= 0:
                    raise ValueError
                inicio = max(0, tamanho - sufixo)
                fim = tamanho - 1
            if inicio < 0 or inicio >= tamanho or fim < inicio:
                raise ValueError
            fim = min(fim, tamanho - 1)
            status = 206
        except (ValueError, TypeError):
            resposta = HttpResponse(status=416)
            resposta["Content-Range"] = f"bytes */{tamanho}"
            resposta["Accept-Ranges"] = "bytes"
            return resposta

    resposta = StreamingHttpResponse(
        _iterar_intervalo(caminho, inicio, fim),
        status=status,
        content_type="video/mp4",
    )
    resposta["Accept-Ranges"] = "bytes"
    resposta["Content-Length"] = str(fim - inicio + 1 if tamanho else 0)
    resposta["ETag"] = etag
    resposta["Cache-Control"] = "private, max-age=3600"
    resposta["X-Content-Type-Options"] = "nosniff"
    if status == 206:
        resposta["Content-Range"] = f"bytes {inicio}-{fim}/{tamanho}"
    return resposta


@login_required
def arquivo_foto(request, foto_id: int, tipo: str):
    foto = obter_foto(foto_id)
    original = caminho_contido(foto.caminho_arquivo)
    if tipo == "original":
        if not os.path.isfile(original):
            raise Http404("Foto original não encontrada.")
        etag_base = foto.hash_sha256 or hashlib.sha256(f"{os.path.getsize(original)}:{os.stat(original).st_mtime_ns}".encode()).hexdigest()
        etag = f'"{etag_base}"'
        download = request.GET.get("download") == "1"
        if foto.tipo_midia == "video" and not download:
            return _resposta_video(request, original, etag, foto.nome_arquivo)
        return _resposta_arquivo(request, original, etag, foto.nome_arquivo, download)
    if tipo != "thumb":
        raise Http404

    if foto.tipo_midia == "video":
        raise Http404("Vídeos não possuem miniatura nesta instalação.")
    thumb = caminho_contido(foto.caminho_thumb) if foto.caminho_thumb else caminho_contido(
        Path(original).parent / ".thumbs" / f"{Path(foto.nome_arquivo).stem}.webp"
    )
    if not os.path.isfile(thumb):
        if not os.path.isfile(original):
            raise Http404("Foto original não encontrada para regenerar a miniatura.")
        imagem = processar_arquivo_caminho(original)
        with transaction.atomic():
            ServicoFotosOS.objects.select_for_update().filter(pk=foto.servico_id).first()
            foto_lock = FotoOS.objects.select_for_update().filter(pk=foto.pk).first()
            if foto_lock is None:
                raise Http404("Foto não encontrada.")
            thumb_atual = (
                caminho_contido(foto_lock.caminho_thumb)
                if foto_lock.caminho_thumb
                else caminho_contido(Path(caminho_contido(foto_lock.caminho_arquivo)).parent / ".thumbs" / f"{Path(foto_lock.nome_arquivo).stem}.webp")
            )
            if not os.path.isfile(thumb_atual):
                if not foto_lock.hash_sha256 or foto_lock.hash_sha256 == imagem.hash_sha256:
                    os.makedirs(os.path.dirname(thumb_atual), exist_ok=True)
                    temporario = caminho_contido(
                        Path(thumb_atual).parent / f".edit-thumb-repair-{foto_lock.pk}-{uuid4().hex}.tmp"
                    )
                    try:
                        with open(temporario, "wb") as saida:
                            saida.write(imagem.conteudo_thumb)
                        os.replace(temporario, thumb_atual)
                    except Exception:
                        try:
                            os.remove(temporario)
                        except OSError:
                            pass
                        raise
                    foto_lock.caminho_thumb = thumb_atual
                    foto_lock.save(update_fields=["caminho_thumb", "atualizado_em"])
            thumb = thumb_atual
            foto = foto_lock
    etag_base = hashlib.sha256(f"{foto.hash_sha256}:thumb:{os.path.getsize(thumb)}".encode()).hexdigest()
    return _resposta_arquivo(request, thumb, f'"{etag_base}"', f"{Path(thumb).name}")


@login_required
@require_http_methods(["GET"])
def zip_servico_view(request, servico_id: int):
    servico = get_object_or_404(ServicoFotosOS, pk=servico_id)
    try:
        spool, nome = zip_servico(servico)
    except ValidationError as exc:
        return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)
    return FileResponse(spool, as_attachment=True, filename=nome, content_type="application/zip")


@login_required
@require_http_methods(["GET", "POST"])
def zip_os_view(request, os_id: int):
    ordem = get_object_or_404(OrdemServico, pk=os_id)
    try:
        ids = None
        if request.method == "POST":
            dados = ler_json(request)
            if "foto_ids" in dados:
                ids = [int(valor) for valor in dados["foto_ids"]]
        spool, nome = zip_os(ordem, ids)
    except (ValidationError, ValueError, TypeError) as exc:
        mensagem = " ".join(mensagens_validacao(exc)) if isinstance(exc, ValidationError) else "Seleção de fotos inválida."
        return JsonResponse({"erro": mensagem}, status=400)
    return FileResponse(spool, as_attachment=True, filename=nome, content_type="application/zip")


@login_required
@require_http_methods(["GET"])
def relatorio_pdf_os_view(request, os_id: int):
    ordem = get_object_or_404(OrdemServico.objects.select_related("cliente"), pk=os_id)
    try:
        apenas_destaques = request.GET.get("apenas_destaques", "").lower() in {"1", "true", "sim"}
        servico_raw = request.GET.get("servico_id", "").strip()
        servico_id = int(servico_raw) if servico_raw else None
        por_pagina_raw = request.GET.get("fotos_por_pagina", "4").strip()
        fotos_por_pagina = 2 if por_pagina_raw == "2" else 4
        config = ConfiguracaoRelatorioFotos(
            apenas_destaques=apenas_destaques,
            servico_id=servico_id,
            fotos_por_pagina=fotos_por_pagina,
        )
        pdf_buffer, nome = gerar_pdf_relatorio_fotos(ordem, config)
    except (ValidationError, ValueError, TypeError) as exc:
        mensagem = " ".join(mensagens_validacao(exc)) if isinstance(exc, ValidationError) else "Parâmetros do relatório inválidos."
        return JsonResponse({"erro": mensagem}, status=400)
    return FileResponse(pdf_buffer, as_attachment=True, filename=nome, content_type="application/pdf")