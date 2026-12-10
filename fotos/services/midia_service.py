from pathlib import Path

from django.core.exceptions import ValidationError

from fotos.constants import EXTENSOES_VIDEO_MP4, EXTENSOES_VIDEO_NAO_CONVERTIDAS
from fotos.services.imagem_service import processar_arquivo_caminho, processar_imagem
from fotos.services.video_service import processar_video, processar_video_caminho


def _extensao_video(nome: str) -> str:
    return Path(nome).suffix.lower()


def processar_midia(arquivo, nome_original: str = ""):
    nome = nome_original or getattr(arquivo, "name", "")
    extensao = _extensao_video(nome)
    if extensao in EXTENSOES_VIDEO_MP4:
        return processar_video(arquivo, nome)
    if extensao in EXTENSOES_VIDEO_NAO_CONVERTIDAS or str(getattr(arquivo, "content_type", "")).startswith("video/"):
        raise ValidationError(
            "Este servidor aceita vídeos MP4. A conversão automática de outros formatos não está instalada."
        )
    return processar_imagem(arquivo, nome)


def processar_midia_caminho(caminho: str, nome_original: str | None = None):
    extensao = _extensao_video(caminho)
    if extensao in EXTENSOES_VIDEO_MP4:
        return processar_video_caminho(caminho, nome_original)
    if extensao in EXTENSOES_VIDEO_NAO_CONVERTIDAS:
        raise ValidationError(
            "Este servidor aceita vídeos MP4. A conversão automática de outros formatos não está instalada."
        )
    return processar_arquivo_caminho(caminho, nome_original)
