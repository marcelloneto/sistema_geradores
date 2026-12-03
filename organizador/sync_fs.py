import os
import re
import shutil
from datetime import datetime

from django.conf import settings


_CHARS_INVALIDOS_PASTA = re.compile(r'[<>:"/\\|?*]+')


def sanitizar_segmento(texto: str, padrao: str = "SEM DEFINICAO") -> str:
    limpo = _CHARS_INVALIDOS_PASTA.sub("-", str(texto or "")).strip().rstrip(".")
    limpo = re.sub(r"\s+", " ", limpo)
    return limpo or padrao


def norm_caminho(caminho: str) -> str:
    return os.path.normcase(os.path.abspath(caminho)) if caminho else ""


def podar_pastas_vazias(pasta_inicial: str, limite_raiz: str) -> None:
    """Remove pastas vazias de baixo para cima até `limite_raiz` (sem remover `limite_raiz`)."""
    if not pasta_inicial or not limite_raiz:
        return
    atual = os.path.abspath(pasta_inicial)
    raiz = os.path.abspath(limite_raiz)
    norm_raiz = os.path.normcase(raiz)

    while atual and os.path.normcase(atual) != norm_raiz:
        if not os.path.normcase(atual).startswith(norm_raiz + os.sep):
            break
        if os.path.basename(atual).lower() == "backups":
            break
        if os.path.isdir(atual):
            try:
                if not os.listdir(atual):
                    os.rmdir(atual)
                    atual = os.path.dirname(atual)
                    continue
            except OSError:
                break
        break


def gerar_caminho_backup(numero_os: str, pasta_pai: str) -> str:
    """Gera caminho único no padrão `backup-<OS>-<DATA>` dentro de `pasta_pai` (ex.: `CLIENTE/backups/`)."""
    os_seg = sanitizar_segmento(numero_os, "OS")
    data_str = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
    base_nome = f"backup-{os_seg}-{data_str}"
    destino = os.path.join(pasta_pai, base_nome)
    idx = 1
    while os.path.exists(destino):
        destino = os.path.join(pasta_pai, f"{base_nome}_{idx}")
        idx += 1
    return destino


def _coletar_arquivos_fisicos_do_doc(doc) -> list[str]:
    """Coleta arquivos ativos e versões obsoletas vinculadas a um DocumentoItem."""
    arquivos: list[str] = []
    vistos: set[str] = set()

    def _adicionar(path: str | None) -> None:
        if path and os.path.isfile(path):
            key = norm_caminho(path)
            if key not in vistos:
                vistos.add(key)
                arquivos.append(path)

    for campo in ("caminho_editavel", "caminho_pdf", "caminho_adicional"):
        _adicionar(getattr(doc, campo, None))

    if hasattr(doc, "arquivos_adicionais"):
        for ad in doc.arquivos_adicionais.all():
            _adicionar(ad.caminho_arquivo)

    codigo_up = (doc.codigo_completo or "").upper()
    pasta_tipo = doc.caminho_pasta
    if codigo_up and pasta_tipo and os.path.isdir(pasta_tipo):
        for root, dirs, files in os.walk(pasta_tipo):
            dirs[:] = [d for d in dirs if not d.lower().startswith("backup-") and d.lower() != "backups"]
            for fname in files:
                stem = os.path.splitext(fname)[0].upper()
                if (
                    stem == codigo_up
                    or stem.startswith(f"{codigo_up}-R")
                    or stem.startswith(f"{codigo_up}_")
                ):
                    _adicionar(os.path.join(root, fname))

    return arquivos


def backup_e_excluir_arquivos_documentos(os_obj, docs) -> str | None:
    """
    Faz backup dos arquivos de `docs` dentro de `<CLIENTE>/backups/backup-OS-DATA`
    antes de excluí-los do disco e limpar pastas vazias.
    """
    if not os_obj or not docs:
        return None

    arquivos: list[str] = []
    vistos: set[str] = set()
    for doc in docs:
        for arq in _coletar_arquivos_fisicos_do_doc(doc):
            key = norm_caminho(arq)
            if key not in vistos:
                vistos.add(key)
                arquivos.append(arq)

    if not arquivos:
        return None

    pasta_projetos = os_obj.caminho_projetos
    pasta_backups_cliente = os_obj.caminho_backups
    os.makedirs(pasta_backups_cliente, exist_ok=True)
    pasta_backup = gerar_caminho_backup(os_obj.numero_os, pasta_backups_cliente)
    os.makedirs(pasta_backup, exist_ok=True)

    norm_projetos = norm_caminho(pasta_projetos)
    pastas_para_podar: set[str] = set()

    for src in arquivos:
        if not os.path.isfile(src):
            continue
        norm_src = norm_caminho(src)
        if norm_src.startswith(norm_projetos + os.sep):
            rel = os.path.relpath(src, pasta_projetos)
        else:
            rel = os.path.basename(src)

        dest = os.path.join(pasta_backup, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)
        pastas_para_podar.add(os.path.dirname(src))
        os.remove(src)

    for p in sorted(pastas_para_podar, key=len, reverse=True):
        podar_pastas_vazias(p, pasta_projetos)

    return pasta_backup


def backup_e_excluir_pasta_os(os_obj) -> str | None:
    """
    Ao excluir a OS do Organizador, gera `<CLIENTE>/backups/backup-OS-DATA`
    se houver arquivos físicos na pasta da OS, exclui a pasta da OS e poda pastas vazias.
    """
    pasta_os = os_obj.caminho_pasta
    if not pasta_os or not os.path.exists(pasta_os):
        return None

    tem_arquivos = any(files for _, _, files in os.walk(pasta_os))
    caminho_backup = None

    if tem_arquivos:
        pasta_backups_cliente = os_obj.caminho_backups
        os.makedirs(pasta_backups_cliente, exist_ok=True)
        caminho_backup = gerar_caminho_backup(os_obj.numero_os, pasta_backups_cliente)
        shutil.copytree(pasta_os, caminho_backup)

    shutil.rmtree(pasta_os, ignore_errors=True)
    podar_pastas_vazias(os.path.dirname(pasta_os), settings.CAMINHO_BASE_PROJETOS)
    return caminho_backup


def mover_pasta_os(os_obj, pasta_antiga: str) -> None:
    """
    Move/mescla a pasta física da OS quando cliente, usina, número ou nome são alterados.

    Arquivos CAD em rede (`caminho_modelo_3d` e `caminho_detalhamento_2d`) são referências
    externas e não sofrem realocação física.
    """
    pasta_nova = os_obj.caminho_pasta
    if not pasta_antiga or not pasta_nova:
        return
    if norm_caminho(pasta_antiga) == norm_caminho(pasta_nova):
        return
    if not os.path.exists(pasta_antiga):
        os.makedirs(os_obj.caminho_projetos, exist_ok=True)
        return

    os.makedirs(os.path.dirname(pasta_nova), exist_ok=True)
    if not os.path.exists(pasta_nova):
        try:
            shutil.move(pasta_antiga, pasta_nova)
        except OSError:
            # Fallback para compartilhamentos SMB caso o diretório raiz esteja aberto no Explorer
            for root, _, files in os.walk(pasta_antiga):
                rel_dir = os.path.relpath(root, pasta_antiga)
                dest_dir = pasta_nova if rel_dir == "." else os.path.join(pasta_nova, rel_dir)
                os.makedirs(dest_dir, exist_ok=True)
                for fname in files:
                    shutil.move(os.path.join(root, fname), os.path.join(dest_dir, fname))
            shutil.rmtree(pasta_antiga, ignore_errors=True)
    else:
        for root, _, files in os.walk(pasta_antiga):
            rel_dir = os.path.relpath(root, pasta_antiga)
            dest_dir = pasta_nova if rel_dir == "." else os.path.join(pasta_nova, rel_dir)
            os.makedirs(dest_dir, exist_ok=True)
            for fname in files:
                src_file = os.path.join(root, fname)
                dest_file = os.path.join(dest_dir, fname)
                if not os.path.exists(dest_file):
                    shutil.move(src_file, dest_file)
        shutil.rmtree(pasta_antiga, ignore_errors=True)

    podar_pastas_vazias(os.path.dirname(pasta_antiga), settings.CAMINHO_BASE_PROJETOS)
    os.makedirs(os_obj.caminho_projetos, exist_ok=True)
    os.makedirs(os_obj.caminho_backups, exist_ok=True)

    # Atualiza prefixos salvos em DocumentoItem e ArquivoAdicionalDocumento
    from organizador.models import ArquivoAdicionalDocumento, DocumentoItem

    norm_antiga = norm_caminho(pasta_antiga)
    docs = DocumentoItem.objects.filter(item__subconjunto__conjunto__os=os_obj)
    for doc in docs:
        updates = {}
        for campo in ("caminho_editavel", "caminho_pdf", "caminho_adicional"):
            val = getattr(doc, campo)
            if val and norm_caminho(val).startswith(norm_antiga + os.sep):
                rel = os.path.relpath(val, pasta_antiga)
                updates[campo] = os.path.join(pasta_nova, rel)
        if updates:
            DocumentoItem.objects.filter(pk=doc.pk).update(**updates)

    adendos = ArquivoAdicionalDocumento.objects.filter(
        documento__item__subconjunto__conjunto__os=os_obj
    )
    for ad in adendos:
        val = ad.caminho_arquivo
        if val and norm_caminho(val).startswith(norm_antiga + os.sep):
            rel = os.path.relpath(val, pasta_antiga)
            ArquivoAdicionalDocumento.objects.filter(pk=ad.pk).update(
                caminho_arquivo=os.path.join(pasta_nova, rel)
            )


def realocar_arquivos_documento(doc) -> None:
    """
    Renomeia e/ou move os arquivos físicos de `doc` (e seus adendos) para refletir alterações em
    `codigo_completo`, `revisao` ou `tipo_documento`, limpando pastas antigas vazias.

    Arquivos CAD em rede (`caminho_modelo_3d` e `caminho_detalhamento_2d`) são mantidos como
    referências externas e não sofrem realocação física.
    """
    from organizador.models import ArquivoAdicionalDocumento, DocumentoItem

    os_obj = doc.item.subconjunto.conjunto.os
    pasta_projetos = os_obj.caminho_projetos
    updates: dict[str, str] = {}

    specs = (
        ("caminho_editavel", doc.codigo_completo),
        ("caminho_pdf", doc.nome_arquivo_padrao),
        ("caminho_adicional", doc.nome_arquivo_padrao),
    )

    for campo, nome_base in specs:
        caminho_atual = getattr(doc, campo)
        if not caminho_atual or not os.path.isfile(caminho_atual):
            continue

        ext = os.path.splitext(caminho_atual)[1].lower()
        pasta_destino = doc.obter_pasta_destino(criar=True)
        caminho_destino = os.path.join(pasta_destino, f"{nome_base}{ext}")

        if norm_caminho(caminho_atual) != norm_caminho(caminho_destino):
            if os.path.exists(caminho_destino):
                doc.mover_para_obsoleto(caminho_destino, pasta_destino)
            shutil.move(caminho_atual, caminho_destino)
            podar_pastas_vazias(os.path.dirname(caminho_atual), pasta_projetos)
            updates[campo] = caminho_destino

    if updates:
        DocumentoItem.objects.filter(pk=doc.pk).update(**updates)
        for k, v in updates.items():
            setattr(doc, k, v)

    # Realoca adendos se a pasta do tipo de documento mudou
    for ad in doc.arquivos_adicionais.all():
        caminho_atual = ad.caminho_arquivo
        if not caminho_atual or not os.path.isfile(caminho_atual):
            continue
        pasta_fin = ArquivoAdicionalDocumento.obter_pasta_finalidade(
            doc, ad.finalidade, criar=True
        )
        caminho_destino = os.path.join(pasta_fin, os.path.basename(caminho_atual))
        if norm_caminho(caminho_atual) != norm_caminho(caminho_destino):
            if os.path.exists(caminho_destino):
                doc.mover_para_obsoleto(caminho_destino, pasta_fin)
            shutil.move(caminho_atual, caminho_destino)
            podar_pastas_vazias(os.path.dirname(caminho_atual), pasta_projetos)
            ArquivoAdicionalDocumento.objects.filter(pk=ad.pk).update(
                caminho_arquivo=caminho_destino
            )


def realocar_documentos_queryset(docs_qs) -> None:
    for doc in docs_qs.select_related(
        "item__subconjunto__conjunto__os__ordem_cadastros__cliente",
        "item__subconjunto__conjunto__os__usina",
    ):
        realocar_arquivos_documento(doc)
