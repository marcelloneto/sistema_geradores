from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

from fotos.constants import EXTENSOES_VIDEO_MP4


_CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class VideoProcessado:
    nome_original: str
    conteudo_original: object
    conteudo_thumb: bytes | None
    extensao: str
    hash_sha256: str
    largura_px: int | None
    altura_px: int | None
    tamanho_bytes: int
    data_captura_exif: None = None
    tipo_midia: str = "video"


def _limite_video() -> int:
    return int(getattr(settings, "FOTOS_LIMITE_VIDEO_BYTES", 500 * 1024 * 1024))


def _inspecionar(arquivo, nome: str) -> tuple[str, int]:
    extensao = Path(nome).suffix.lower()
    if extensao not in EXTENSOES_VIDEO_MP4:
        raise ValidationError(
            "Este servidor aceita vídeos MP4. A conversão automática de outros formatos não está instalada."
        )

    limite = _limite_video()
    tamanho_declarado = getattr(arquivo, "size", None)
    if tamanho_declarado is not None and tamanho_declarado > limite:
        raise ValidationError(f"Cada vídeo deve ter no máximo {limite // (1024 * 1024)} MB.")

    try:
        arquivo.seek(0)
        cabecalho = arquivo.read(12)
        arquivo.seek(0)
    except (AttributeError, OSError) as exc:
        raise ValidationError("Não foi possível ler o vídeo enviado.") from exc
    if len(cabecalho) < 12 or cabecalho[4:8] != b"ftyp":
        raise ValidationError("O arquivo não parece ser um vídeo MP4 válido.")

    digest = hashlib.sha256()
    tamanho_real = 0
    try:
        while bloco := arquivo.read(_CHUNK_SIZE):
            tamanho_real += len(bloco)
            if tamanho_real > limite:
                raise ValidationError(f"Cada vídeo deve ter no máximo {limite // (1024 * 1024)} MB.")
            digest.update(bloco)
        arquivo.seek(0)
    except ValidationError:
        try:
            arquivo.seek(0)
        except (AttributeError, OSError):
            pass
        raise
    except (AttributeError, OSError) as exc:
        raise ValidationError("Não foi possível ler o vídeo enviado.") from exc

    if tamanho_real == 0:
        raise ValidationError("O vídeo enviado está vazio.")
    return digest.hexdigest(), tamanho_real


def processar_video(arquivo, nome_original: str = "") -> VideoProcessado:
    nome = Path(nome_original or getattr(arquivo, "name", "video.mp4")).name
    hash_sha256, tamanho = _inspecionar(arquivo, nome)
    return VideoProcessado(
        nome_original=nome,
        conteudo_original=arquivo,
        conteudo_thumb=None,
        extensao=".mp4",
        hash_sha256=hash_sha256,
        largura_px=None,
        altura_px=None,
        tamanho_bytes=tamanho,
    )


def processar_video_caminho(caminho: str | Path, nome_original: str | None = None) -> VideoProcessado:
    origem = Path(caminho)
    nome = Path(nome_original or origem.name).name
    try:
        with origem.open("rb") as arquivo:
            hash_sha256, tamanho = _inspecionar(arquivo, nome)
    except OSError as exc:
        raise ValidationError("Não foi possível ler o vídeo no disco.") from exc
    return VideoProcessado(
        nome_original=nome,
        conteudo_original=origem,
        conteudo_thumb=None,
        extensao=".mp4",
        hash_sha256=hash_sha256,
        largura_px=None,
        altura_px=None,
        tamanho_bytes=tamanho,
    )
