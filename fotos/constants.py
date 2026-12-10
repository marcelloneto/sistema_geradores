from __future__ import annotations

import unicodedata


EXTENSOES_IMAGEM = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
EXTENSOES_HEIF = {".heic", ".heif"}
EXTENSOES_VIDEO_MP4 = {".mp4"}
EXTENSOES_VIDEO_NAO_CONVERTIDAS = {".avi", ".flv", ".m2ts", ".m4v", ".mkv", ".mov", ".mpg", ".mpeg", ".mts", ".ogv", ".webm", ".wmv", ".3gp"}
LIMITE_THUMBNAIL_PX = 480
QUALIDADE_THUMBNAIL = 80
LIMITE_UPLOAD_BYTES = 50 * 1024 * 1024

ETAPAS = [
    ("", "Sem etapa"),
    ("antes", "Antes"),
    ("durante", "Durante"),
    ("depois", "Depois"),
    ("pendencia", "Pendência / Não conformidade"),
]

SUGESTOES_SERVICOS = [
    "Recebimento e Inspeção Inicial",
    "Desmontagem",
    "Reforma do Estator",
    "Recuperação das Bobinas",
    "Isolação das Bobinas",
    "Montagem e Acabamento",
    "Ensaios Elétricos e Mecânicos",
    "Expedição",
]


def normalizar_nome_servico(nome: str) -> str:
    texto = unicodedata.normalize("NFKD", str(nome or "").strip().casefold())
    sem_acentos = "".join(char for char in texto if not unicodedata.combining(char))
    return " ".join(sem_acentos.split())