from __future__ import annotations

from collections import defaultdict
from datetime import date

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from fotos.constants import ETAPAS
from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.fotografos_service import aplicar_fotografo, resolver_fotografo_key
from fotos.services.galeria_service import obter_foto, obter_servico, serializar_foto
from fotos.services.midia_service import processar_midia
from fotos.services.storage_service import (
    adicionar_foto,
    excluir_foto_com_backup,
    fazer_backup_fotos,
    mover_foto_para_servico,
    sincronizar_pasta_servico,
)
from fotos.views.utils import ler_json, mensagens_validacao


def _erro(mensagem: str, status: int = 400):
    return JsonResponse({"erro": mensagem}, status=status)


def _bool(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    return str(valor or "").strip().lower() in {"1", "true", "sim", "on"}


def _data_manual(valor: str | None):
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor))
    except ValueError as exc:
        raise ValidationError("A data manual deve estar no formato AAAA-MM-DD.") from exc


def _data_para_foto(imagem, manual):
    if manual:
        return manual, FotoOS.OrigemData.MANUAL
    if imagem.data_captura_exif:
        return timezone.localtime(imagem.data_captura_exif).date(), FotoOS.OrigemData.EXIF
    return timezone.localdate(), FotoOS.OrigemData.UPLOAD


@login_required
@require_POST
def api_upload_fotos(request, servico_id: int):
    servico = get_object_or_404(ServicoFotosOS.objects.select_related("ordem_servico"), pk=servico_id)
    arquivos = request.FILES.getlist("arquivos[]") or request.FILES.getlist("arquivos")
    if not arquivos:
        return _erro("Selecione pelo menos uma imagem ou vídeo MP4.")
    if len(arquivos) > 200:
        return _erro("Envie no máximo 200 arquivos por lote.")
    try:
        data_manual = _data_manual(request.POST.get("data_manual"))
        etapa = str(request.POST.get("etapa") or "")
        if etapa not in dict(ETAPAS):
            raise ValidationError("A etapa selecionada não é válida.")
        fotografo = resolver_fotografo_key(request.POST.get("fotografo_key"))
    except ValidationError as exc:
        return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)

    adicionadas = []
    duplicadas = 0
    erros = []
    for arquivo in arquivos:
        try:
            midia = processar_midia(arquivo, arquivo.name)
            data_ref, origem_data = _data_para_foto(midia, data_manual)
            foto, duplicada = adicionar_foto(
                servico,
                midia,
                data_ref,
                origem_data,
                usuario=request.user,
                fotografo=fotografo,
                legenda=request.POST.get("legenda", ""),
                etapa=etapa,
                destaque=_bool(request.POST.get("destaque_relatorio")),
            )
            if duplicada or foto is None:
                duplicadas += 1
            else:
                adicionadas.append(serializar_foto(foto))
        except ValidationError as exc:
            erros.append({"arquivo": arquivo.name, "mensagem": " ".join(mensagens_validacao(exc))})
        except OSError as exc:
            erros.append({"arquivo": arquivo.name, "mensagem": str(exc) or "Falha ao gravar o arquivo."})
    resultado = {"adicionadas": len(adicionadas), "duplicadas": duplicadas, "erros": erros, "fotos": adicionadas}
    status = 400 if not adicionadas and erros and not duplicadas else 200
    return JsonResponse(resultado, status=status)


@login_required
@require_http_methods(["PATCH"])
def api_foto(request, foto_id: int):
    foto = obter_foto(foto_id)
    try:
        dados = ler_json(request)
        if "legenda" in dados:
            foto.legenda = str(dados["legenda"] or "").strip()[:300]
        if "etapa" in dados:
            etapa = str(dados["etapa"] or "")
            if etapa not in dict(ETAPAS):
                raise ValidationError("A etapa selecionada não é válida.")
            foto.etapa = etapa
        if "destaque_relatorio" in dados:
            foto.destaque_relatorio = _bool(dados["destaque_relatorio"])
        if "fotografo_key" in dados:
            aplicar_fotografo(foto, dados.get("fotografo_key"))
        foto.save()
    except ValidationError as exc:
        return JsonResponse({"erro": " ".join(mensagens_validacao(exc))}, status=400)
    return JsonResponse({"foto": serializar_foto(foto)})


@login_required
@require_POST
def api_sincronizar_servico(request, servico_id: int):
    servico = obter_servico(servico_id)
    try:
        resumo = sincronizar_pasta_servico(servico, request.user)
    except (OSError, ValidationError) as exc:
        mensagem = " ".join(mensagens_validacao(exc)) if isinstance(exc, ValidationError) else str(exc)
        return _erro(mensagem or "Falha ao sincronizar a pasta.")
    return JsonResponse(resumo)


@login_required
@require_POST
def api_acao_lote_fotos(request):
    try:
        dados = ler_json(request)
        ids = list(dict.fromkeys(int(valor) for valor in dados.get("foto_ids", [])))
        if not ids or len(ids) > 500:
            raise ValidationError("Selecione de 1 a 500 fotos.")
        fotos = list(
            FotoOS.objects.filter(pk__in=ids)
            .select_related("servico", "servico__ordem_servico")
            .order_by("pk")
        )
        if len(fotos) != len(ids):
            raise ValidationError("Uma ou mais fotos não existem mais.")
        ordem_ids = {foto.servico.ordem_servico_id for foto in fotos}
        if len(ordem_ids) != 1:
            raise ValidationError("A seleção precisa pertencer a uma única OS.")
        ordem_id = next(iter(ordem_ids))
        if dados.get("os_id") and int(dados["os_id"]) != ordem_id:
            raise ValidationError("A seleção não pertence a esta OS.")
        acao = str(dados.get("acao") or "")

        if acao == "definir_fotografo":
            pessoa = resolver_fotografo_key(dados.get("fotografo_key"))
            for foto in fotos:
                foto.fotografo_usuario = pessoa.usuario
                foto.fotografo_funcionario = pessoa.funcionario
                foto.fotografo_nome = pessoa.nome
            FotoOS.objects.bulk_update(
                fotos,
                ["fotografo_usuario", "fotografo_funcionario", "fotografo_nome", "atualizado_em"],
            )
        elif acao == "definir_etapa":
            etapa = str(dados.get("etapa") or "")
            if etapa not in dict(ETAPAS):
                raise ValidationError("A etapa selecionada não é válida.")
            for foto in fotos:
                foto.etapa = etapa
                foto.atualizado_em = timezone.now()
            FotoOS.objects.bulk_update(fotos, ["etapa", "atualizado_em"])
        elif acao == "marcar_destaque":
            valor = _bool(dados.get("destaque_relatorio"))
            for foto in fotos:
                foto.destaque_relatorio = valor
                foto.atualizado_em = timezone.now()
            FotoOS.objects.bulk_update(fotos, ["destaque_relatorio", "atualizado_em"])
        elif acao == "mover_servico":
            destino = get_object_or_404(ServicoFotosOS, pk=int(dados.get("servico_destino_id")))
            if destino.ordem_servico_id != ordem_id:
                raise ValidationError("O serviço de destino deve pertencer à mesma OS.")
            movidas = 0
            for foto in fotos:
                mover_foto_para_servico(foto, destino)
                movidas += 1
            return JsonResponse({"ok": True, "movidas": movidas})
        elif acao == "excluir":
            por_servico = defaultdict(list)
            for foto in fotos:
                por_servico[foto.servico].append(foto)
            for servico, grupo in por_servico.items():
                fazer_backup_fotos(servico, grupo)
            FotoOS.objects.filter(pk__in=ids).delete()
        else:
            raise ValidationError("A ação em lote não é válida.")
    except (ValueError, TypeError, ValidationError) as exc:
        if isinstance(exc, ValidationError):
            mensagem = " ".join(mensagens_validacao(exc))
        else:
            mensagem = "Identificador ou parâmetro inválido."
        return _erro(mensagem)
    return JsonResponse({"ok": True, "atualizadas": len(fotos)})
