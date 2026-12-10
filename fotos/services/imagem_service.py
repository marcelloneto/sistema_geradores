from __future__ import annotations

import io
import warnings
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from django.core.exceptions import ValidationError
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError
from PIL import ExifTags

from fotos.constants import (
    EXTENSOES_HEIF,
    EXTENSOES_IMAGEM,
    LIMITE_THUMBNAIL_PX,
    LIMITE_UPLOAD_BYTES,
    QUALIDADE_THUMBNAIL,
)


@dataclass(frozen=True)
class ImagemProcessada:
    nome_original: str
    conteudo_original: bytes
    conteudo_thumb: bytes
    extensao: str
    hash_sha256: str
    largura_px: int
    altura_px: int
    tamanho_bytes: int
    data_captura_exif: datetime | None
    tipo_midia: str = "imagem"


def _registrar_heif():
    try:
        import pillow_heif
    except ImportError:
        return False
    pillow_heif.register_heif_opener()
    return True


def _ler_exif_data(imagem: Image.Image) -> datetime | None:
    try:
        exif = imagem.getexif()
        dados = dict(exif)
        try:
            dados.update(exif.get_ifd(ExifTags.IFD.Exif))
        except (AttributeError, KeyError, TypeError):
            pass
        for tag_id in (36867, 36868, 306):
            valor = dados.get(tag_id)
            if not valor:
                continue
            try:
                capturada = datetime.strptime(str(valor).strip(), "%Y:%m:%d %H:%M:%S")
            except ValueError:
                continue
            return timezone.make_aware(capturada, timezone.get_current_timezone())
    except Exception:
        return None
    return None


def _normalizar_extensao(extensao: str, formato: str | None) -> str:
    fmt = (formato or "").upper()
    por_formato = {
        "JPEG": ".jpg",
        "JPG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp",
        "BMP": ".bmp",
        "TIFF": ".tiff",
    }
    if fmt in por_formato:
        return por_formato[fmt]
    ext = Path(extensao).suffix.lower()
    return ".jpg" if ext in {".jpeg", ".heic", ".heif"} else ext


def processar_imagem(arquivo, nome_original: str = "") -> ImagemProcessada:
    nome = Path(nome_original or getattr(arquivo, "name", "imagem")).name
    extensao = Path(nome).suffix.lower()
    heif = extensao in EXTENSOES_HEIF
    if extensao not in EXTENSOES_IMAGEM | EXTENSOES_HEIF:
        raise ValidationError("Formato não aceito. Envie JPG, PNG, WEBP, BMP ou TIFF.")
    if heif and not _registrar_heif():
        raise ValidationError("Arquivos HEIC/HEIF não estão habilitados. Converta a imagem para JPG.")

    conteudo = arquivo.read(LIMITE_UPLOAD_BYTES + 1)
    try:
        arquivo.seek(0)
    except (AttributeError, OSError):
        pass
    if not conteudo:
        raise ValidationError("O arquivo enviado está vazio.")
    if len(conteudo) > LIMITE_UPLOAD_BYTES:
        raise ValidationError("Cada foto deve ter no máximo 50 MB.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(conteudo)) as imagem:
                imagem.verify()
            with Image.open(io.BytesIO(conteudo)) as imagem:
                data_exif = _ler_exif_data(imagem)
                orientada = ImageOps.exif_transpose(imagem)
                orientada.load()
                largura, altura = orientada.size
                if largura < 1 or altura < 1:
                    raise ValidationError("A imagem não possui dimensões válidas.")
                formato = imagem.format
                imagem_rgb = orientada.convert("RGB")
                miniatura = ImageOps.pad(
                    imagem_rgb,
                    (LIMITE_THUMBNAIL_PX, LIMITE_THUMBNAIL_PX),
                    method=Image.Resampling.LANCZOS,
                    color=(255, 255, 255),
                )
                saida_thumb = io.BytesIO()
                miniatura.save(saida_thumb, format="WEBP", quality=QUALIDADE_THUMBNAIL, method=5)
                if heif:
                    saida_original = io.BytesIO()
                    imagem_rgb.save(saida_original, format="JPEG", quality=92, optimize=True)
                    conteudo_salvo = saida_original.getvalue()
                    extensao_saida = ".jpg"
                else:
                    conteudo_salvo = conteudo
                    extensao_saida = _normalizar_extensao(extensao, formato)
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValidationError("O arquivo não é uma imagem íntegra ou excede o limite seguro de pixels.") from exc

    import hashlib

    return ImagemProcessada(
        nome_original=nome,
        conteudo_original=conteudo_salvo,
        conteudo_thumb=saida_thumb.getvalue(),
        extensao=extensao_saida,
        hash_sha256=hashlib.sha256(conteudo).hexdigest(),
        largura_px=largura,
        altura_px=altura,
        tamanho_bytes=len(conteudo_salvo),
        data_captura_exif=data_exif,
    )


def processar_arquivo_caminho(caminho: str, nome_original: str | None = None) -> ImagemProcessada:
    with open(caminho, "rb") as arquivo:
        return processar_imagem(arquivo, nome_original or Path(caminho).name)