from __future__ import annotations

import io
import zipfile
from pathlib import Path
from tempfile import SpooledTemporaryFile

from django.core.exceptions import ValidationError

from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.storage_service import caminho_contido


_LIMITE_MEMORIA_ZIP = 10 * 1024 * 1024
_EXTENSOES_JA_COMPRIMIDAS = {".jpg", ".jpeg", ".png", ".webp", ".mp4"}


def _incluir_foto(arquivo_zip: zipfile.ZipFile, foto: FotoOS, prefixo: str = "") -> bool:
    caminho = caminho_contido(foto.caminho_arquivo)
    if not Path(caminho).is_file():
        return False
    nome = f"{prefixo}{foto.nome_arquivo}"
    extensao = Path(foto.nome_arquivo).suffix.lower()
    sem_compressao = foto.tipo_midia == "video" or extensao in _EXTENSOES_JA_COMPRIMIDAS
    compressao = zipfile.ZIP_STORED if sem_compressao else zipfile.ZIP_DEFLATED
    arquivo_zip.write(caminho, arcname=nome, compress_type=compressao)
    return True


def zip_servico(servico: ServicoFotosOS, foto_ids: list[int] | None = None):
    fotos = servico.fotos.all().order_by("data_referencia", "sequencial_dia", "id")
    if foto_ids is not None:
        fotos = fotos.filter(pk__in=foto_ids)
    spool = SpooledTemporaryFile(max_size=_LIMITE_MEMORIA_ZIP, mode="w+b")
    incluidas = 0
    with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as arquivo_zip:
        for foto in fotos:
            if _incluir_foto(arquivo_zip, foto):
                incluidas += 1
    if incluidas == 0:
        spool.close()
        raise ValidationError("Não há mídias disponíveis neste serviço para gerar o arquivo ZIP.")
    spool.seek(0)
    if not zipfile.is_zipfile(spool):
        spool.close()
        raise ValidationError("Não foi possível criar o arquivo ZIP.")
    spool.seek(0)
    nome = f"fotos_{servico.nome_pasta}.zip"
    return spool, nome


def zip_os(ordem_servico, foto_ids: list[int] | None = None):
    fotos = FotoOS.objects.filter(servico__ordem_servico=ordem_servico).select_related("servico")
    if foto_ids is not None:
        ids_validos = set(fotos.filter(pk__in=foto_ids).values_list("pk", flat=True))
        if ids_validos != set(foto_ids):
            raise ValidationError("A seleção contém fotos que não pertencem a esta OS.")
        fotos = fotos.filter(pk__in=ids_validos)
    fotos = fotos.order_by("servico__nome_normalizado", "data_referencia", "sequencial_dia", "id")
    spool = SpooledTemporaryFile(max_size=_LIMITE_MEMORIA_ZIP, mode="w+b")
    incluidas = 0
    with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as arquivo_zip:
        for foto in fotos:
            prefixo = f"{foto.servico.nome_pasta}/"
            if _incluir_foto(arquivo_zip, foto, prefixo):
                incluidas += 1
    if incluidas == 0:
        spool.close()
        raise ValidationError("Não há mídias disponíveis nesta OS para gerar o arquivo ZIP.")
    spool.seek(0)
    if not zipfile.is_zipfile(spool):
        spool.close()
        raise ValidationError("Não foi possível criar o arquivo ZIP.")
    spool.seek(0)
    numero = str(ordem_servico.numero).replace("/", "-")
    return spool, f"fotos_OS_{numero}.zip"