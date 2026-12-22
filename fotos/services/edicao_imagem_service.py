from __future__ import annotations

import errno
import hashlib
import io
import logging
import os
from dataclasses import dataclass
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from PIL import Image

from fotos.constants import LIMITE_UPLOAD_BYTES
from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.fotografos_service import FotografoResolvido
from fotos.services.imagem_service import (
    EXTENSOES_POR_FORMATO,
    FORMATOS_EDITAVEIS,
    ImagemProcessada,
    abrir_imagem_segura,
    gerar_miniatura_webp,
    imagem_tem_transparencia,
    normalizar_extensao_imagem,
)
from fotos.services.storage_service import (
    adicionar_foto,
    caminho_contido,
    limpar_temporarios_substituicao,
    restaurar_substituicao_foto,
    substituir_arquivos_foto_com_backup,
)

logger = logging.getLogger(__name__)

LIMITE_PREVIA_EDICAO_PX = 1600
_FORMATOS_COM_ALFA = {"PNG", "WEBP", "TIFF"}
_ERRNOS_TRANSITORIOS = {
    errno.EACCES,
    errno.EAGAIN,
    errno.EBUSY,
    getattr(errno, "ETXTBSY", -1),
    getattr(errno, "ENETUNREACH", -1),
    getattr(errno, "EHOSTUNREACH", -1),
    getattr(errno, "ETIMEDOUT", -1),
}
_WINERRORS_TRANSITORIOS = {5, 32, 33, 53, 59, 64, 67, 1231}


class ErroEdicaoImagem(Exception):
    def __init__(self, mensagem: str, status: int = 400, codigo: str = "requisicao_invalida"):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status
        self.codigo = codigo


@dataclass(frozen=True)
class PreviaEdicao:
    conteudo_png: bytes
    largura_original: int
    altura_original: int
    versao: str


@dataclass(frozen=True)
class RetanguloRecorte:
    x: int
    y: int
    largura: int
    altura: int


def _eh_erro_os_transitorio(exc: OSError) -> bool:
    if isinstance(exc, PermissionError):
        return True
    if exc.errno in _ERRNOS_TRANSITORIOS:
        return True
    winerror = getattr(exc, "winerror", None)
    return winerror in _WINERRORS_TRANSITORIOS


def _traduzir_os_error(exc: OSError, contexto: str) -> ErroEdicaoImagem:
    if isinstance(exc, FileNotFoundError):
        return ErroEdicaoImagem("O arquivo da imagem não foi encontrado.", status=404, codigo="arquivo_nao_encontrado")
    logger.warning("Falha de armazenamento em %s: %s", contexto, exc)
    if _eh_erro_os_transitorio(exc):
        return ErroEdicaoImagem(
            "O arquivo está temporariamente bloqueado ou o armazenamento está indisponível. Tente novamente em instantes.",
            status=503,
            codigo="armazenamento_indisponivel",
        )
    return ErroEdicaoImagem(
        "Não foi possível concluir a gravação da imagem no armazenamento.",
        status=500,
        codigo="erro_armazenamento",
    )


def calcular_versao_foto(foto_id: int, servico_id: int, conteudo: bytes) -> str:
    hash_bytes = hashlib.sha256(conteudo).hexdigest()
    return hashlib.sha256(f"{foto_id}:{servico_id}:{hash_bytes}".encode("utf-8")).hexdigest()


def _ler_bytes_foto(foto: FotoOS) -> bytes:
    try:
        caminho = caminho_contido(foto.caminho_arquivo)
    except ValidationError as exc:
        raise ErroEdicaoImagem("A localização do arquivo é inválida.", status=400, codigo="caminho_invalido") from exc
    if not os.path.isfile(caminho):
        raise ErroEdicaoImagem("O arquivo original da foto não foi encontrado.", status=404, codigo="arquivo_nao_encontrado")
    try:
        with open(caminho, "rb") as arquivo:
            conteudo = arquivo.read(LIMITE_UPLOAD_BYTES + 1)
    except OSError as exc:
        raise _traduzir_os_error(exc, f"leitura foto {foto.pk}") from exc
    if not conteudo:
        raise ErroEdicaoImagem("O arquivo da imagem está vazio.", status=400, codigo="imagem_invalida")
    if len(conteudo) > LIMITE_UPLOAD_BYTES:
        raise ErroEdicaoImagem("A imagem excede o limite de 50 MB para edição.", status=400, codigo="imagem_grande")
    return conteudo


def _validar_foto_editavel(foto: FotoOS) -> None:
    if foto.tipo_midia != "imagem":
        raise ErroEdicaoImagem("Apenas imagens estáticas podem ser editadas.", status=400, codigo="midia_nao_editavel")


def _abrir_origem_editavel(conteudo: bytes) -> tuple[Image.Image, str, bytes | None]:
    try:
        orientada, formato, _, icc_profile = abrir_imagem_segura(conteudo, exigir_quadro_unico=True)
    except ValidationError as exc:
        mensagem = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
        raise ErroEdicaoImagem(mensagem, status=400, codigo="imagem_invalida") from exc
    if formato not in FORMATOS_EDITAVEIS:
        orientada.close()
        raise ErroEdicaoImagem(
            "Este formato de imagem não é suportado para edição. Baixe o arquivo original se necessário.",
            status=400,
            codigo="formato_nao_editavel",
        )
    return orientada, formato, icc_profile


def gerar_previa_edicao(foto_id: int) -> PreviaEdicao:
    foto = (
        FotoOS.objects.select_related("servico", "servico__ordem_servico")
        .filter(pk=foto_id)
        .first()
    )
    if foto is None:
        raise ErroEdicaoImagem("Foto não encontrada.", status=404, codigo="foto_nao_encontrada")
    _validar_foto_editavel(foto)

    conteudo = _ler_bytes_foto(foto)
    versao = calcular_versao_foto(foto.pk, foto.servico_id, conteudo)
    orientada, _, _ = _abrir_origem_editavel(conteudo)
    try:
        largura_original, altura_original = orientada.size
        base = orientada.convert("RGBA") if imagem_tem_transparencia(orientada) else orientada.convert("RGB")
        if max(largura_original, altura_original) > LIMITE_PREVIA_EDICAO_PX:
            base.thumbnail((LIMITE_PREVIA_EDICAO_PX, LIMITE_PREVIA_EDICAO_PX), Image.Resampling.LANCZOS)
        saida = io.BytesIO()
        base.save(saida, format="PNG")
        return PreviaEdicao(
            conteudo_png=saida.getvalue(),
            largura_original=largura_original,
            altura_original=altura_original,
            versao=versao,
        )
    finally:
        orientada.close()


def _achatar_alfa_branco(imagem: Image.Image) -> Image.Image:
    rgba = imagem.convert("RGBA")
    fundo = Image.new("RGB", rgba.size, (255, 255, 255))
    fundo.paste(rgba, mask=rgba.getchannel("A"))
    return fundo


def _codificar_imagem_editada(
    transformada: Image.Image,
    formato: str,
    icc_profile: bytes | None,
    foto: FotoOS,
    destino: str,
) -> ImagemProcessada:
    extensao_atual = Path(foto.nome_arquivo).suffix.lower()
    extensoes_compativeis = EXTENSOES_POR_FORMATO.get(formato, set())
    if destino == "arquivo":
        if extensao_atual not in extensoes_compativeis:
            raise ErroEdicaoImagem(
                "A extensão física do arquivo não corresponde ao formato interno da imagem para substituição segura.",
                status=400,
                codigo="extensao_incompativel",
            )
        extensao_saida = extensao_atual
    else:
        extensao_saida = normalizar_extensao_imagem(extensao_atual, formato)

    tem_alfa = imagem_tem_transparencia(transformada)
    if formato in _FORMATOS_COM_ALFA:
        imagem_final = transformada.convert("RGBA") if tem_alfa else transformada.convert("RGB")
    else:
        imagem_final = _achatar_alfa_branco(transformada) if tem_alfa else transformada.convert("RGB")

    opcoes_save: dict[str, object] = {}
    if formato == "JPEG":
        opcoes_save = {"format": "JPEG", "quality": 92, "optimize": True}
        if icc_profile:
            opcoes_save["icc_profile"] = icc_profile
    elif formato == "PNG":
        opcoes_save = {"format": "PNG", "optimize": True}
        if icc_profile:
            opcoes_save["icc_profile"] = icc_profile
    elif formato == "WEBP":
        opcoes_save = {"format": "WEBP", "lossless": True, "method": 6}
        if icc_profile:
            opcoes_save["icc_profile"] = icc_profile
    elif formato == "TIFF":
        opcoes_save = {"format": "TIFF", "compression": "tiff_deflate"}
        if icc_profile:
            opcoes_save["icc_profile"] = icc_profile
    elif formato == "BMP":
        opcoes_save = {"format": "BMP"}
    else:
        raise ErroEdicaoImagem("Formato de saída não suportado.", status=400, codigo="formato_nao_editavel")

    saida = io.BytesIO()
    try:
        imagem_final.save(saida, **opcoes_save)
    except (OSError, ValueError) as exc:
        if "icc_profile" in opcoes_save:
            opcoes_save.pop("icc_profile", None)
            saida = io.BytesIO()
            imagem_final.save(saida, **opcoes_save)
        else:
            raise ErroEdicaoImagem("Não foi possível codificar a imagem editada.", status=400, codigo="erro_codificacao") from exc

    conteudo_final = saida.getvalue()
    if not conteudo_final:
        raise ErroEdicaoImagem("A imagem editada ficou vazia.", status=400, codigo="erro_codificacao")
    if len(conteudo_final) > LIMITE_UPLOAD_BYTES:
        raise ErroEdicaoImagem("A imagem resultante excede o limite de 50 MB.", status=400, codigo="imagem_grande")

    conteudo_thumb = gerar_miniatura_webp(imagem_final, preservar_transparencia=formato in _FORMATOS_COM_ALFA)
    largura, altura = imagem_final.size
    return ImagemProcessada(
        nome_original=foto.nome_original or foto.nome_arquivo,
        conteudo_original=conteudo_final,
        conteudo_thumb=conteudo_thumb,
        extensao=extensao_saida,
        hash_sha256=hashlib.sha256(conteudo_final).hexdigest(),
        largura_px=largura,
        altura_px=altura,
        tamanho_bytes=len(conteudo_final),
        data_captura_exif=foto.data_captura_exif,
    )


def _aplicar_transformacao(
    conteudo: bytes,
    foto: FotoOS,
    operacao: str,
    destino: str,
    retangulo: RetanguloRecorte | None = None,
    graus: int | None = None,
) -> ImagemProcessada:
    orientada, formato, icc_profile = _abrir_origem_editavel(conteudo)
    try:
        largura_img, altura_img = orientada.size
        if operacao == "recortar":
            if retangulo is None:
                raise ErroEdicaoImagem("Informe o retângulo de recorte.", status=400, codigo="retangulo_invalido")
            if (
                retangulo.x < 0
                or retangulo.y < 0
                or retangulo.largura <= 0
                or retangulo.altura <= 0
                or retangulo.x + retangulo.largura > largura_img
                or retangulo.y + retangulo.altura > altura_img
            ):
                raise ErroEdicaoImagem(
                    "A área de recorte deve estar integralmente dentro das dimensões da imagem.",
                    status=400,
                    codigo="retangulo_fora_limites",
                )
            if (
                retangulo.x == 0
                and retangulo.y == 0
                and retangulo.largura == largura_img
                and retangulo.altura == altura_img
            ):
                raise ErroEdicaoImagem(
                    "Selecione uma área menor que a imagem inteira para recortar.",
                    status=400,
                    codigo="recorte_sem_alteracao",
                )
            transformada = orientada.crop(
                (retangulo.x, retangulo.y, retangulo.x + retangulo.largura, retangulo.y + retangulo.altura)
            )
        elif operacao == "girar":
            mapa_rotacao = {
                90: Image.Transpose.ROTATE_270,
                180: Image.Transpose.ROTATE_180,
                270: Image.Transpose.ROTATE_90,
            }
            if graus not in mapa_rotacao:
                raise ErroEdicaoImagem("Ângulo de rotação inválido. Use 90, 180 ou 270 graus.", status=400, codigo="graus_invalidos")
            transformada = orientada.transpose(mapa_rotacao[graus])
        else:
            raise ErroEdicaoImagem("Operação de edição inválida.", status=400, codigo="operacao_invalida")

        try:
            return _codificar_imagem_editada(transformada, formato, icc_profile, foto, destino)
        finally:
            transformada.close()
    finally:
        orientada.close()


def _bloquear_servico_e_foto(foto_id: int) -> tuple[ServicoFotosOS, FotoOS]:
    for _ in range(3):
        servico_id = FotoOS.objects.filter(pk=foto_id).values_list("servico_id", flat=True).first()
        if servico_id is None:
            raise ErroEdicaoImagem("Foto não encontrada.", status=404, codigo="foto_nao_encontrada")
        servico_lock = ServicoFotosOS.objects.select_for_update().filter(pk=servico_id).first()
        if servico_lock is None:
            raise ErroEdicaoImagem("Serviço da foto não encontrado.", status=404, codigo="foto_nao_encontrada")
        foto_lock = FotoOS.objects.select_for_update().filter(pk=foto_id).first()
        if foto_lock is None:
            raise ErroEdicaoImagem("Foto não encontrada.", status=404, codigo="foto_nao_encontrada")
        if foto_lock.servico_id == servico_lock.pk:
            return servico_lock, foto_lock
    raise ErroEdicaoImagem(
        "A foto foi movida durante a operação. Recarregue a imagem e tente novamente.",
        status=409,
        codigo="imagem_alterada",
    )


def _garantir_versao_atual(foto: FotoOS, conteudo: bytes, versao_esperada: str) -> None:
    versao_atual = calcular_versao_foto(foto.pk, foto.servico_id, conteudo)
    if versao_atual != versao_esperada:
        raise ErroEdicaoImagem(
            "A imagem foi alterada ou movida desde que o editor foi aberto. Recarregue a imagem antes de salvar.",
            status=409,
            codigo="imagem_alterada",
        )


def _fotografo_da_foto(foto: FotoOS) -> FotografoResolvido | None:
    if foto.fotografo_usuario_id or foto.fotografo_funcionario_id or foto.fotografo_nome:
        return FotografoResolvido(
            usuario=foto.fotografo_usuario,
            funcionario=foto.fotografo_funcionario,
            nome=foto.fotografo_nome,
        )
    return None


def editar_e_salvar_foto(
    *,
    foto_id: int,
    operacao: str,
    destino: str,
    versao_esperada: str,
    usuario,
    retangulo: RetanguloRecorte | None = None,
    graus: int | None = None,
) -> FotoOS:
    if operacao == "recortar" and destino != "nova":
        raise ErroEdicaoImagem(
            "Recorte deve ser salvo sempre como uma nova foto.",
            status=400,
            codigo="destino_invalido",
        )
    if destino not in {"arquivo", "nova"}:
        raise ErroEdicaoImagem("Destino de salvamento inválido.", status=400, codigo="destino_invalido")

    if destino == "nova":
        return _salvar_como_nova_foto(
            foto_id=foto_id,
            operacao=operacao,
            versao_esperada=versao_esperada,
            usuario=usuario,
            retangulo=retangulo,
            graus=graus,
        )
    return _substituir_no_arquivo(
        foto_id=foto_id,
        operacao=operacao,
        versao_esperada=versao_esperada,
        graus=graus,
    )


def _salvar_como_nova_foto(
    *,
    foto_id: int,
    operacao: str,
    versao_esperada: str,
    usuario,
    retangulo: RetanguloRecorte | None,
    graus: int | None,
) -> FotoOS:
    try:
        with transaction.atomic():
            servico_lock, foto_lock = _bloquear_servico_e_foto(foto_id)
            _validar_foto_editavel(foto_lock)
            conteudo = _ler_bytes_foto(foto_lock)
            _garantir_versao_atual(foto_lock, conteudo, versao_esperada)

            processada = _aplicar_transformacao(
                conteudo,
                foto_lock,
                operacao=operacao,
                destino="nova",
                retangulo=retangulo,
                graus=graus,
            )

            nova_foto, duplicada = adicionar_foto(
                servico=servico_lock,
                midia=processada,
                data_referencia=foto_lock.data_referencia,
                origem_data=foto_lock.origem_data,
                usuario=usuario,
                fotografo=_fotografo_da_foto(foto_lock),
                legenda=foto_lock.legenda,
                etapa=foto_lock.etapa,
                destaque=False,
            )
            if duplicada or nova_foto is None:
                raise ErroEdicaoImagem(
                    "Já existe uma imagem idêntica cadastrada neste serviço.",
                    status=409,
                    codigo="duplicada",
                )
            return nova_foto
    except ErroEdicaoImagem:
        raise
    except ValidationError as exc:
        mensagem = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
        raise ErroEdicaoImagem(mensagem, status=400, codigo="requisicao_invalida") from exc
    except OSError as exc:
        raise _traduzir_os_error(exc, f"nova foto a partir de {foto_id}") from exc


def _substituir_no_arquivo(
    *,
    foto_id: int,
    operacao: str,
    versao_esperada: str,
    graus: int | None,
) -> FotoOS:
    estado_disco: dict[str, object] | None = None
    hash_anterior_db: str | None = None
    servico_id_original: int | None = None
    db_salvo = False

    try:
        with transaction.atomic():
            servico_lock, foto_lock = _bloquear_servico_e_foto(foto_id)
            _validar_foto_editavel(foto_lock)
            servico_id_original = servico_lock.pk
            hash_anterior_db = foto_lock.hash_sha256

            conteudo_atual = _ler_bytes_foto(foto_lock)
            _garantir_versao_atual(foto_lock, conteudo_atual, versao_esperada)

            processada = _aplicar_transformacao(
                conteudo_atual,
                foto_lock,
                operacao=operacao,
                destino="arquivo",
                graus=graus,
            )

            if processada.conteudo_original == conteudo_atual:
                raise ErroEdicaoImagem(
                    "A rotação selecionada não alterou o conteúdo do arquivo atual.",
                    status=400,
                    codigo="sem_alteracao",
                )

            if (
                FotoOS.objects.filter(servico=servico_lock, hash_sha256=processada.hash_sha256)
                .exclude(pk=foto_lock.pk)
                .exists()
            ):
                raise ErroEdicaoImagem(
                    "O arquivo resultante é idêntico a outra foto já cadastrada neste serviço.",
                    status=409,
                    codigo="duplicada",
                )

            try:
                estado_disco = substituir_arquivos_foto_com_backup(foto_lock, processada)
                foto_lock.hash_sha256 = processada.hash_sha256
                foto_lock.largura_px = processada.largura_px
                foto_lock.altura_px = processada.altura_px
                foto_lock.tamanho_bytes = processada.tamanho_bytes
                foto_lock.caminho_thumb = str(estado_disco["destino_thumb"])
                foto_lock.atualizado_em = timezone.now()
                foto_lock.save(
                    update_fields=[
                        "hash_sha256",
                        "largura_px",
                        "altura_px",
                        "tamanho_bytes",
                        "caminho_thumb",
                        "atualizado_em",
                    ]
                )
                db_salvo = True
            except Exception:
                # Ainda sob bloqueio da transação: restaura os arquivos anteriores imediatamente.
                if estado_disco is not None:
                    restaurar_substituicao_foto(estado_disco)
                    estado_disco = None
                raise
    except ErroEdicaoImagem:
        raise
    except ValidationError as exc:
        mensagem = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
        raise ErroEdicaoImagem(mensagem, status=400, codigo="requisicao_invalida") from exc
    except OSError as exc:
        if estado_disco is not None:
            _compensar_falha_commit(foto_id, servico_id_original, hash_anterior_db, estado_disco)
        raise _traduzir_os_error(exc, f"substituicao foto {foto_id}") from exc
    except Exception:
        # Falha no commit (após db_salvo=True e arquivos substituídos): reconfirmar versão antes de restaurar.
        if estado_disco is not None and db_salvo:
            _compensar_falha_commit(foto_id, servico_id_original, hash_anterior_db, estado_disco)
        raise

    if estado_disco is not None:
        limpar_temporarios_substituicao(estado_disco)
    return FotoOS.objects.select_related("servico", "servico__ordem_servico", "enviado_por").get(pk=foto_id)


def _compensar_falha_commit(
    foto_id: int,
    servico_id_original: int | None,
    hash_anterior_db: str | None,
    estado_disco: dict[str, object],
) -> None:
    try:
        with transaction.atomic():
            if servico_id_original is not None:
                ServicoFotosOS.objects.select_for_update().filter(pk=servico_id_original).first()
            foto_atual = FotoOS.objects.select_for_update().filter(pk=foto_id).first()
            if (
                foto_atual is not None
                and foto_atual.servico_id == servico_id_original
                and foto_atual.hash_sha256 == hash_anterior_db
            ):
                restaurar_substituicao_foto(estado_disco)
            else:
                limpar_temporarios_substituicao(estado_disco)
    except Exception:
        logger.exception("Falha ao compensar arquivos após erro de commit na foto %s; backup preservado.", foto_id)
