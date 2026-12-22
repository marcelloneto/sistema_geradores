from __future__ import annotations

import os
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from fotos.constants import normalizar_nome_servico
from fotos.models import FotoOS, ServicoFotosOS
from organizador.sync_fs import gerar_caminho_backup, podar_pastas_vazias, sanitizar_segmento


_PADRAO_ARQUIVO = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d+)\.[^.]+$", re.IGNORECASE)
_RESERVADOS_WINDOWS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def _raiz_segura() -> Path:
    return Path(settings.CAMINHO_BASE_PROJETOS).resolve(strict=False)


def caminho_contido(caminho: str | Path, raiz: str | Path | None = None) -> str:
    raiz_resolvida = Path(raiz or _raiz_segura()).resolve(strict=False)
    alvo = Path(caminho).resolve(strict=False)
    try:
        comum = os.path.commonpath([os.path.normcase(str(raiz_resolvida)), os.path.normcase(str(alvo))])
    except ValueError as exc:
        raise ValidationError("O caminho solicitado está fora da pasta de projetos.") from exc
    if comum != os.path.normcase(str(raiz_resolvida)):
        raise ValidationError("O caminho solicitado está fora da pasta de projetos.")
    return str(alvo)


def _segmento(texto: str, fallback: str) -> str:
    segmento = sanitizar_segmento(texto, fallback).strip().rstrip(" .")
    if not segmento or segmento.upper() in _RESERVADOS_WINDOWS:
        segmento = f"_{segmento or fallback}"
    return segmento


def resolver_caminho_os(ordem_servico) -> tuple[str, str]:
    """Retorna (pasta da OS, pasta do cliente), reutilizando o Organizador se existir."""
    from organizador.models.estrutura import OrdemServico as OrdemServicoOrganizador

    registro = (
        OrdemServicoOrganizador.objects.filter(ordem_cadastros_id=ordem_servico.pk)
        .select_related("ordem_cadastros__cliente", "usina")
        .order_by("pk")
        .first()
    )
    if registro:
        return (
            caminho_contido(registro.caminho_pasta),
            caminho_contido(registro.caminho_cliente_pasta),
        )

    cliente_nome = getattr(getattr(ordem_servico, "cliente", None), "nome", "")
    cliente_pasta = _segmento(cliente_nome, "SEM CLIENTE").upper()
    caminho_cliente = _raiz_segura() / cliente_pasta
    partes = [caminho_cliente]
    if ordem_servico.tipo_planta == "usina":
        usinas = ordem_servico.usinas_escopo
        if usinas and usinas[0].nome:
            partes.append(_segmento(usinas[0].nome, "").upper())
    else:
        unidade = (ordem_servico.unidade_fabril or "").strip()
        if unidade:
            partes.append(_segmento(unidade, "").upper())
    numero = _segmento(ordem_servico.numero, "OS")
    nome = _segmento(ordem_servico.nome, "Projeto")
    pasta_os = numero if nome.casefold() in numero.casefold() else f"{numero} - {nome}"
    partes.append(pasta_os)
    return caminho_contido(Path(*partes)), caminho_contido(caminho_cliente)


def caminho_pasta_fotos(ordem_servico) -> str:
    pasta_os, _ = resolver_caminho_os(ordem_servico)
    return caminho_contido(Path(pasta_os) / "Fotos")


def caminho_pasta_servico(servico: ServicoFotosOS) -> str:
    return caminho_contido(Path(caminho_pasta_fotos(servico.ordem_servico)) / servico.nome_pasta)


def _nome_pasta_servico(nome: str) -> str:
    return _segmento(nome, "Servico")[:160]


def criar_servico(ordem_servico, nome: str, descricao: str = "", criado_por=None) -> ServicoFotosOS:
    nome = str(nome or "").strip()
    normalizado = normalizar_nome_servico(nome)
    if not nome or len(nome) > 150 or not normalizado:
        raise ValidationError({"nome": "Informe um nome de serviço válido, com até 150 caracteres."})
    pasta = _nome_pasta_servico(nome)
    with transaction.atomic():
        servico = ServicoFotosOS.objects.create(
            ordem_servico=ordem_servico,
            nome=nome,
            nome_pasta=pasta,
            nome_normalizado=normalizado,
            descricao=str(descricao or "").strip(),
            criado_por=criado_por,
        )
        try:
            garantir_pasta_servico(servico)
        except Exception:
            servico.delete()
            raise
    return servico


def garantir_pasta_servico(servico: ServicoFotosOS) -> tuple[str, str]:
    pasta = caminho_pasta_servico(servico)
    thumbs = caminho_contido(Path(pasta) / ".thumbs")
    os.makedirs(pasta, exist_ok=True)
    os.makedirs(thumbs, exist_ok=True)
    return pasta, thumbs


def renomear_pasta_servico(servico: ServicoFotosOS, novo_nome: str) -> None:
    nome = str(novo_nome or "").strip()
    normalizado = normalizar_nome_servico(nome)
    if not nome or len(nome) > 150 or not normalizado:
        raise ValidationError({"nome": "Informe um nome de serviço válido, com até 150 caracteres."})

    with transaction.atomic():
        servico_lock = ServicoFotosOS.objects.select_for_update().get(pk=servico.pk)
        fotos_lock = list(FotoOS.objects.select_for_update().filter(servico=servico_lock).order_by("pk"))

        conflito = ServicoFotosOS.objects.filter(
            ordem_servico=servico_lock.ordem_servico,
            nome_normalizado=normalizado,
        ).exclude(pk=servico_lock.pk).exists()
        if conflito:
            raise ValidationError({"nome": "Já existe um serviço com esse nome nesta OS."})

        pasta_antiga = caminho_pasta_servico(servico_lock)
        novo_nome_pasta = _nome_pasta_servico(nome)
        pasta_nova = caminho_contido(Path(caminho_pasta_fotos(servico_lock.ordem_servico)) / novo_nome_pasta)
        os.makedirs(os.path.dirname(pasta_nova), exist_ok=True)
        pasta_movida = False
        if os.path.abspath(pasta_antiga) != os.path.abspath(pasta_nova) and os.path.isdir(pasta_antiga):
            if os.path.normcase(pasta_antiga) == os.path.normcase(pasta_nova):
                from uuid import uuid4

                intermediaria = caminho_contido(
                    Path(os.path.dirname(pasta_antiga)) / f".rename-{servico_lock.pk}-{uuid4().hex}"
                )
                os.replace(pasta_antiga, intermediaria)
                try:
                    os.replace(intermediaria, pasta_nova)
                except Exception:
                    os.replace(intermediaria, pasta_antiga)
                    raise
            else:
                if os.path.exists(pasta_nova):
                    raise ValidationError({"nome": "Já existe uma pasta física com esse nome nesta OS."})
                shutil.move(pasta_antiga, pasta_nova)
            pasta_movida = True

        prefixo_antigo = os.path.normcase(os.path.abspath(pasta_antiga))
        try:
            for foto in fotos_lock:
                for campo in ("caminho_arquivo", "caminho_thumb"):
                    valor = getattr(foto, campo)
                    if not valor:
                        continue
                    valor_abs = os.path.abspath(valor)
                    if os.path.normcase(valor_abs).startswith(prefixo_antigo + os.sep):
                        relativo = os.path.relpath(valor_abs, pasta_antiga)
                        setattr(foto, campo, os.path.join(pasta_nova, relativo))
                foto.save(update_fields=["caminho_arquivo", "caminho_thumb", "atualizado_em"])
            servico_lock.nome = nome
            servico_lock.nome_pasta = novo_nome_pasta
            servico_lock.nome_normalizado = normalizado
            servico_lock.save(update_fields=["nome", "nome_pasta", "nome_normalizado", "atualizado_em"])
        except Exception:
            if pasta_movida and os.path.isdir(pasta_nova) and not os.path.exists(pasta_antiga):
                try:
                    shutil.move(pasta_nova, pasta_antiga)
                except OSError:
                    pass
            servico.refresh_from_db()
            raise

    servico.nome = nome
    servico.nome_pasta = novo_nome_pasta
    servico.nome_normalizado = normalizado

def _maior_sequencial(servico: ServicoFotosOS, data_ref: date) -> int:
    maior_db = (
        FotoOS.objects.filter(servico=servico, data_referencia=data_ref)
        .order_by("-sequencial_dia")
        .values_list("sequencial_dia", flat=True)
        .first()
        or 0
    )
    pasta = caminho_pasta_servico(servico)
    maior_disco = 0
    if os.path.isdir(pasta):
        prefixo = data_ref.isoformat() + "-"
        for nome in os.listdir(pasta):
            if not nome.startswith(prefixo):
                continue
            match = _PADRAO_ARQUIVO.match(nome)
            if match and match.group(1) == data_ref.isoformat():
                maior_disco = max(maior_disco, int(match.group(2)))
    return max(maior_db, maior_disco)


def _gravar_exclusivo(caminho: str, conteudo) -> None:
    caminho_contido(caminho)
    descritor = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descritor, "wb") as destino:
            if isinstance(conteudo, (bytes, bytearray, memoryview)):
                destino.write(conteudo)
            elif isinstance(conteudo, (str, os.PathLike)):
                with open(conteudo, "rb") as origem:
                    shutil.copyfileobj(origem, destino, length=1024 * 1024)
            else:
                try:
                    conteudo.seek(0)
                except (AttributeError, OSError):
                    pass
                shutil.copyfileobj(conteudo, destino, length=1024 * 1024)
                try:
                    conteudo.seek(0)
                except (AttributeError, OSError):
                    pass
    except Exception:
        try:
            os.remove(caminho)
        except OSError:
            pass
        raise


def adicionar_foto(
    servico: ServicoFotosOS,
    midia,
    data_referencia: date,
    origem_data: str,
    usuario=None,
    fotografo=None,
    legenda: str = "",
    etapa: str = "",
    destaque: bool = False,
) -> tuple[FotoOS | None, bool]:
    """Persiste o arquivo e a miniatura opcional; retorna (registro, duplicada)."""
    max_tentativas_nome = 10
    with transaction.atomic():
        servico_lock = ServicoFotosOS.objects.select_for_update().get(pk=servico.pk)
        if midia.hash_sha256 and FotoOS.objects.filter(
            servico=servico_lock, hash_sha256=midia.hash_sha256
        ).exists():
            return None, True
        pasta, pasta_thumbs = garantir_pasta_servico(servico_lock)
        sequencial = _maior_sequencial(servico_lock, data_referencia) + 1

        for tentativa in range(max_tentativas_nome):
            caminho_original = caminho_thumb = ""
            while True:
                nome = f"{data_referencia:%Y-%m-%d}-{sequencial:03d}{midia.extensao}"
                caminho_original = caminho_contido(Path(pasta) / nome)
                caminho_thumb = (
                    caminho_contido(Path(pasta_thumbs) / f"{data_referencia:%Y-%m-%d}-{sequencial:03d}.webp")
                    if midia.conteudo_thumb is not None
                    else ""
                )
                thumb_ocupada = caminho_thumb and os.path.exists(caminho_thumb)
                if not os.path.exists(caminho_original) and not thumb_ocupada:
                    break
                sequencial += 1
            try:
                _gravar_exclusivo(caminho_original, midia.conteudo_original)
            except FileExistsError:
                sequencial += 1
                continue
            try:
                if midia.conteudo_thumb is not None:
                    _gravar_exclusivo(caminho_thumb, midia.conteudo_thumb)
                registro = FotoOS(
                    servico=servico_lock,
                    nome_arquivo=nome,
                    nome_original=Path(getattr(midia, "nome_original", "") or nome).name,
                    tipo_midia=getattr(midia, "tipo_midia", "imagem"),
                    caminho_arquivo=caminho_original,
                    caminho_thumb=caminho_thumb,
                    hash_sha256=midia.hash_sha256,
                    data_referencia=data_referencia,
                    sequencial_dia=sequencial,
                    data_captura_exif=midia.data_captura_exif,
                    origem_data=origem_data,
                    largura_px=midia.largura_px,
                    altura_px=midia.altura_px,
                    tamanho_bytes=midia.tamanho_bytes,
                    enviado_por=usuario,
                    legenda=str(legenda or "").strip()[:300],
                    etapa=etapa if etapa in dict(FotoOS._meta.get_field("etapa").choices) else "",
                    destaque_relatorio=bool(destaque),
                )
                if fotografo:
                    registro.fotografo_usuario = fotografo.usuario
                    registro.fotografo_funcionario = fotografo.funcionario
                    registro.fotografo_nome = fotografo.nome
                with transaction.atomic():
                    registro.save(force_insert=True)
                return registro, False
            except IntegrityError:
                for caminho in (caminho_thumb, caminho_original):
                    if not caminho:
                        continue
                    try:
                        os.remove(caminho)
                    except OSError:
                        pass
                if midia.hash_sha256 and FotoOS.objects.filter(
                    servico=servico_lock, hash_sha256=midia.hash_sha256
                ).exists():
                    return None, True
                if tentativa + 1 >= max_tentativas_nome:
                    raise
                sequencial += 1
            except Exception:
                for caminho in (caminho_thumb, caminho_original):
                    if not caminho:
                        continue
                    try:
                        os.remove(caminho)
                    except OSError:
                        pass
                raise
    raise ValidationError("Não foi possível reservar um nome único para o arquivo.")


def _pasta_backups_cliente(ordem_servico) -> str:
    _, pasta_cliente = resolver_caminho_os(ordem_servico)
    return caminho_contido(Path(pasta_cliente) / "backups")


def _mover_para_backup(caminho: str, raiz_backup: str, subpasta: str, nome: str | None = None) -> str | None:
    if not caminho or not os.path.isfile(caminho):
        return None
    origem = caminho_contido(caminho)
    destino_pasta = caminho_contido(Path(raiz_backup) / subpasta)
    os.makedirs(destino_pasta, exist_ok=True)
    destino = caminho_contido(Path(destino_pasta) / (nome or os.path.basename(origem)))
    if os.path.exists(destino):
        raise ValidationError("O arquivo já existe no backup; nenhuma foto foi removida.")
    shutil.move(origem, destino)
    return destino


def _resolver_pasta_backup_os(ordem_servico) -> str:
    pasta_cliente = _pasta_backups_cliente(ordem_servico)
    os.makedirs(pasta_cliente, exist_ok=True)
    pasta_backup = gerar_caminho_backup(ordem_servico.numero, pasta_cliente)
    os.makedirs(pasta_backup, exist_ok=True)
    return caminho_contido(pasta_backup)


def copiar_para_backup_edicao(foto: FotoOS) -> str:
    """Cria uma cópia do arquivo original anterior na estrutura de backup da OS antes de substituir."""
    origem = caminho_contido(foto.caminho_arquivo)
    if not os.path.isfile(origem):
        raise FileNotFoundError("Arquivo original não encontrado para backup.")
    pasta_backup = _resolver_pasta_backup_os(foto.servico.ordem_servico)
    destino_pasta = caminho_contido(Path(pasta_backup) / "Fotos" / "EdicaoImagem" / foto.servico.nome_pasta)
    os.makedirs(destino_pasta, exist_ok=True)

    base = Path(foto.nome_arquivo)
    candidato = caminho_contido(Path(destino_pasta) / f"foto-{foto.pk}-{base.name}")
    sufixo = 1
    while os.path.exists(candidato):
        candidato = caminho_contido(Path(destino_pasta) / f"foto-{foto.pk}-{base.stem}-{sufixo}{base.suffix}")
        sufixo += 1

    shutil.copy2(origem, candidato)
    return candidato


def _remover_silencioso(caminho: str | None) -> None:
    if not caminho:
        return
    try:
        os.remove(caminho)
    except OSError:
        pass


def substituir_arquivos_foto_com_backup(
    foto: FotoOS,
    midia,
    *,
    hook_pos_backup=None,
) -> dict[str, object]:
    """
    Prepara temporários exclusivos, cria cópia de backup do original anterior,
    substitui original e miniatura via os.replace e retorna contexto para limpeza
    ou compensação explícita em caso de falha antes ou durante o commit.
    """
    from uuid import uuid4

    origem_original = caminho_contido(foto.caminho_arquivo)
    if not os.path.isfile(origem_original):
        raise FileNotFoundError("Arquivo original não encontrado.")

    pasta_original = Path(origem_original).parent
    destino_thumb = (
        caminho_contido(foto.caminho_thumb)
        if foto.caminho_thumb
        else caminho_contido(pasta_original / ".thumbs" / f"{Path(foto.nome_arquivo).stem}.webp")
    )
    os.makedirs(os.path.dirname(destino_thumb), exist_ok=True)

    token = uuid4().hex
    tmp_original = caminho_contido(pasta_original / f".edit-{foto.pk}-{token}.tmp")
    tmp_thumb = caminho_contido(Path(destino_thumb).parent / f".edit-thumb-{foto.pk}-{token}.tmp")
    tmp_thumb_anterior = caminho_contido(Path(destino_thumb).parent / f".edit-thumb-prev-{foto.pk}-{token}.tmp")

    estado: dict[str, object] = {
        "origem_original": origem_original,
        "destino_thumb": destino_thumb,
        "tmp_original": tmp_original,
        "tmp_thumb": tmp_thumb,
        "tmp_thumb_anterior": tmp_thumb_anterior,
        "caminho_backup": None,
        "thumb_existia": False,
        "original_substituido": False,
        "thumb_substituida": False,
    }

    try:
        _gravar_exclusivo(tmp_original, midia.conteudo_original)
        _gravar_exclusivo(tmp_thumb, midia.conteudo_thumb)

        caminho_backup = copiar_para_backup_edicao(foto)
        estado["caminho_backup"] = caminho_backup

        if os.path.isfile(destino_thumb):
            shutil.copy2(destino_thumb, tmp_thumb_anterior)
            estado["thumb_existia"] = True

        if hook_pos_backup:
            hook_pos_backup(estado)

        os.replace(tmp_original, origem_original)
        estado["original_substituido"] = True

        os.replace(tmp_thumb, destino_thumb)
        estado["thumb_substituida"] = True
        return estado
    except Exception:
        restaurar_substituicao_foto(estado)
        raise


def restaurar_substituicao_foto(estado: dict[str, object]) -> bool:
    """Restaura original e miniatura anteriores após falha; retorna True se a restauração foi confirmada."""
    restaurado_ok = True
    origem_original = str(estado.get("origem_original") or "")
    destino_thumb = str(estado.get("destino_thumb") or "")
    caminho_backup = estado.get("caminho_backup")
    tmp_thumb_anterior = str(estado.get("tmp_thumb_anterior") or "")
    thumb_existia = bool(estado.get("thumb_existia"))

    if estado.get("original_substituido"):
        if caminho_backup and os.path.isfile(str(caminho_backup)):
            try:
                tmp_restore = caminho_contido(Path(origem_original).parent / f".edit-restore-{os.getpid()}.tmp")
                shutil.copy2(str(caminho_backup), tmp_restore)
                os.replace(tmp_restore, origem_original)
            except OSError:
                restaurado_ok = False
        else:
            restaurado_ok = False

    if estado.get("thumb_substituida"):
        if thumb_existia:
            if tmp_thumb_anterior and os.path.isfile(tmp_thumb_anterior):
                try:
                    os.replace(tmp_thumb_anterior, destino_thumb)
                except OSError:
                    restaurado_ok = False
            else:
                restaurado_ok = False
        else:
            _remover_silencioso(destino_thumb)

    _remover_silencioso(str(estado.get("tmp_original") or ""))
    _remover_silencioso(str(estado.get("tmp_thumb") or ""))
    if restaurado_ok:
        _remover_silencioso(tmp_thumb_anterior)
    return restaurado_ok


def limpar_temporarios_substituicao(estado: dict[str, object]) -> None:
    _remover_silencioso(str(estado.get("tmp_original") or ""))
    _remover_silencioso(str(estado.get("tmp_thumb") or ""))
    _remover_silencioso(str(estado.get("tmp_thumb_anterior") or ""))


def fazer_backup_fotos(servico: ServicoFotosOS, fotos: list[FotoOS]) -> str | None:
    arquivos_existentes = [foto for foto in fotos if foto.caminho_arquivo and os.path.isfile(foto.caminho_arquivo)]
    pasta_backup = _resolver_pasta_backup_os(servico.ordem_servico) if arquivos_existentes else None
    movidos = 0
    subpasta = os.path.join("Fotos", servico.nome_pasta)
    for foto in fotos:
        if pasta_backup:
            destino = _mover_para_backup(foto.caminho_arquivo, pasta_backup, subpasta, foto.nome_arquivo)
            movidos += bool(destino)
        if foto.caminho_thumb:
            try:
                os.remove(caminho_contido(foto.caminho_thumb))
            except FileNotFoundError:
                pass
    return pasta_backup if movidos else None


def apagar_pasta_servico_com_backup(servico: ServicoFotosOS) -> str | None:
    with transaction.atomic():
        servico_lock = ServicoFotosOS.objects.select_for_update().get(pk=servico.pk)
        list(FotoOS.objects.select_for_update().filter(servico=servico_lock).order_by("pk"))
        pasta = caminho_pasta_servico(servico_lock)
        arquivos = []
        if os.path.isdir(pasta):
            for raiz, dirs, nomes in os.walk(pasta):
                dirs[:] = [d for d in dirs if d != ".thumbs"]
                for nome in nomes:
                    if nome.startswith(".edit-"):
                        continue
                    caminho = caminho_contido(Path(raiz) / nome)
                    if ".thumbs" not in Path(caminho).parts:
                        arquivos.append(caminho)
        pasta_backup = None
        if arquivos:
            pasta_backup = _resolver_pasta_backup_os(servico_lock.ordem_servico)
            for origem in arquivos:
                relativo = os.path.relpath(origem, pasta)
                destino = caminho_contido(Path(pasta_backup) / "Fotos" / servico_lock.nome_pasta / relativo)
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                shutil.move(origem, destino)
        if os.path.isdir(pasta):
            shutil.rmtree(pasta, ignore_errors=True)
        podar_pastas_vazias(os.path.dirname(pasta), settings.CAMINHO_BASE_PROJETOS)
        return pasta_backup


def excluir_foto_com_backup(foto: FotoOS) -> str | None:
    return fazer_backup_fotos(foto.servico, [foto])


def mover_foto_para_servico(foto: FotoOS, destino: ServicoFotosOS) -> FotoOS:
    if foto.servico_id == destino.pk:
        return foto
    lock_ids = sorted({foto.servico_id, destino.pk})
    with transaction.atomic():
        servicos_map = {
            s.pk: s
            for s in ServicoFotosOS.objects.select_for_update()
            .filter(pk__in=lock_ids)
            .order_by("pk")
        }
        foto_lock = FotoOS.objects.select_for_update().get(pk=foto.pk)
        if foto_lock.servico_id == destino.pk:
            return foto_lock
        origem_servico = servicos_map.get(foto_lock.servico_id) or ServicoFotosOS.objects.select_for_update().get(
            pk=foto_lock.servico_id
        )
        destino_lock = servicos_map[destino.pk]
        if (
            foto_lock.hash_sha256
            and FotoOS.objects.filter(servico=destino_lock, hash_sha256=foto_lock.hash_sha256)
            .exclude(hash_sha256="")
            .exists()
        ):
            raise ValidationError("Essa foto já existe no serviço de destino.")
        pasta_origem = caminho_pasta_servico(origem_servico)
        pasta_destino, pasta_thumbs = garantir_pasta_servico(destino_lock)
        maior = _maior_sequencial(destino_lock, foto_lock.data_referencia)
        sequencial = maior + 1
        extensao = Path(foto_lock.nome_arquivo).suffix.lower()
        nome_novo = f"{foto_lock.data_referencia:%Y-%m-%d}-{sequencial:03d}{extensao}"
        novo_original = caminho_contido(Path(pasta_destino) / nome_novo)
        novo_thumb = caminho_contido(Path(pasta_thumbs) / f"{foto_lock.data_referencia:%Y-%m-%d}-{sequencial:03d}.webp")
        antigo_original = caminho_contido(foto_lock.caminho_arquivo)
        antigo_thumb = caminho_contido(foto_lock.caminho_thumb) if foto_lock.caminho_thumb else ""
        if os.path.exists(novo_original) or os.path.exists(novo_thumb):
            raise ValidationError("Não foi possível reservar um nome único no serviço de destino.")
        shutil.move(antigo_original, novo_original)
        try:
            if antigo_thumb and os.path.exists(antigo_thumb):
                shutil.move(antigo_thumb, novo_thumb)
            foto_lock.servico = destino_lock
            foto_lock.nome_arquivo = nome_novo
            foto_lock.sequencial_dia = sequencial
            foto_lock.caminho_arquivo = novo_original
            foto_lock.caminho_thumb = novo_thumb if antigo_thumb else ""
            foto_lock.save()
        except Exception:
            try:
                shutil.move(novo_original, antigo_original)
                if os.path.exists(novo_thumb) and antigo_thumb:
                    shutil.move(novo_thumb, antigo_thumb)
            except OSError:
                pass
            raise
        if os.path.isdir(pasta_origem):
            try:
                os.rmdir(pasta_origem)
            except OSError:
                pass
        return foto_lock

def sincronizar_pasta_servico(servico: ServicoFotosOS, usuario=None) -> dict:
    from uuid import uuid4

    from fotos.services.midia_service import processar_midia_caminho

    pasta, pasta_thumbs = garantir_pasta_servico(servico)
    resumo = {"adicionadas": 0, "duplicadas": 0, "ignoradas_cadastradas": 0, "erros": []}
    nomes_cadastrados = {
        nome.casefold()
        for nome in FotoOS.objects.filter(servico=servico).values_list("nome_arquivo", flat=True)
    }
    arquivos = sorted(
        (
            Path(pasta) / nome
            for nome in os.listdir(pasta)
            if nome != ".thumbs" and not nome.startswith(".edit-")
        ),
        key=lambda caminho: caminho.name.casefold(),
    )
    for origem in arquivos:
        if not origem.is_file():
            continue
        if origem.name.casefold() in nomes_cadastrados:
            resumo["ignoradas_cadastradas"] += 1
            continue
        temporario = caminho_contido(Path(pasta_thumbs) / f".sync-{uuid4().hex}{origem.suffix.lower()}")
        try:
            caminho_contido(origem)
            shutil.move(str(origem), temporario)
            midia = processar_midia_caminho(temporario, origem.name)
            existente = FotoOS.objects.filter(servico=servico, hash_sha256=midia.hash_sha256).exists()
            if existente:
                shutil.move(temporario, str(origem))
                resumo["duplicadas"] += 1
                continue
            if midia.data_captura_exif:
                data_ref = timezone.localtime(midia.data_captura_exif).date()
                origem_data = FotoOS.OrigemData.EXIF
            else:
                data_ref = timezone.localdate()
                origem_data = FotoOS.OrigemData.UPLOAD
            foto, duplicada = adicionar_foto(
                servico,
                midia,
                data_ref,
                origem_data,
                usuario=usuario,
            )
            if duplicada or foto is None:
                shutil.move(temporario, str(origem))
                resumo["duplicadas"] += 1
            else:
                os.remove(temporario)
                resumo["adicionadas"] += 1
        except Exception as exc:
            if os.path.exists(temporario) and not origem.exists():
                try:
                    shutil.move(temporario, str(origem))
                except OSError:
                    pass
            resumo["erros"].append({"arquivo": origem.name, "mensagem": str(exc)})
    return resumo
