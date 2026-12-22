from __future__ import annotations

from datetime import date

from django.conf import settings

from django.core.exceptions import ValidationError
from django.db.models import Count, Max, Min, Q
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone

from cadastros.models import OrdemServico
from fotos.constants import SUGESTOES_SERVICOS, normalizar_nome_servico
from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.fotografos_service import listar_fotografos, resolver_fotografo_key
from fotos.services.permissoes_service import serializar_permissoes


def serializar_foto(foto: FotoOS) -> dict:
    eh_video = foto.tipo_midia == "video"
    sufixo_versao = f"?v={foto.hash_sha256}" if (not eh_video and foto.hash_sha256) else ""
    return {
        "id": foto.pk,
        "nome_arquivo": foto.nome_arquivo,
        "nome_original": foto.nome_original,
        "tipo_midia": foto.tipo_midia,
        "thumb_url": (reverse("fotos:foto_thumb", args=[foto.pk]) + sufixo_versao) if not eh_video else "",
        "original_url": reverse("fotos:foto_original", args=[foto.pk]) + sufixo_versao,
        "data_referencia": foto.data_referencia.isoformat(),
        "sequencial_dia": foto.sequencial_dia,
        "origem_data": foto.origem_data,
        "data_captura_exif": foto.data_captura_exif.isoformat() if foto.data_captura_exif else None,
        "largura_px": foto.largura_px,
        "altura_px": foto.altura_px,
        "tamanho_bytes": foto.tamanho_bytes,
        "fotografo_nome": foto.fotografo_nome,
        "enviado_por_nome": foto.enviado_por.get_full_name() or foto.enviado_por.get_username() if foto.enviado_por else "",
        "legenda": foto.legenda,
        "etapa": foto.etapa,
        "destaque_relatorio": foto.destaque_relatorio,
        "criado_em": foto.criado_em.isoformat(),
        "atualizado_em": foto.atualizado_em.isoformat(),
    }


def serializar_os(ordem: OrdemServico, com_capa: bool = True) -> dict:
    total_servicos = getattr(ordem, "total_servicos_fotos", None)
    total_fotos = getattr(ordem, "total_fotos_os", None)
    if total_servicos is None:
        total_servicos = ordem.servicos_fotos.count()
    if total_fotos is None:
        total_fotos = FotoOS.objects.filter(servico__ordem_servico=ordem).count()
    ultima = FotoOS.objects.filter(servico__ordem_servico=ordem).order_by("-data_referencia", "-sequencial_dia").first()
    capa = []
    if com_capa:
        capas = (
            FotoOS.objects.filter(servico__ordem_servico=ordem)
            .select_related("servico")
            .order_by("-data_referencia", "-sequencial_dia", "-id")[:3]
        )
        capa = [serializar_foto(foto) for foto in capas]
    return {
        "id": ordem.pk,
        "numero": ordem.numero,
        "nome": ordem.nome,
        "cliente": ordem.cliente.nome if ordem.cliente_id else "",
        "unidade": ordem.unidade_fabril or "",
        "usinas": [usina.nome for usina in ordem.usinas_escopo],
        "tipos_servico": ordem.tipos_servico_labels,
        "componentes": ordem.componentes_labels,
        "total_servicos": total_servicos,
        "total_fotos": total_fotos,
        "ultima_foto_em": ultima.data_referencia.isoformat() if ultima else None,
        "capas": capa,
        "url_galeria": reverse("fotos:galeria_os", args=[ordem.pk]),
    }


def listar_ordens(q: str = "", apenas_com_fotos: bool = False):
    ordens = OrdemServico.objects.select_related("cliente").annotate(
        total_servicos_fotos=Count("servicos_fotos", distinct=True),
        total_fotos_os=Count("servicos_fotos__fotos", distinct=True),
    )
    termo = str(q or "").strip()
    if termo:
        ordens = ordens.filter(
            Q(numero__icontains=termo)
            | Q(nome__icontains=termo)
            | Q(cliente__nome__icontains=termo)
            | Q(unidade_fabril__icontains=termo)
            | Q(usinas__nome__icontains=termo)
            | Q(maquinas__usina__nome__icontains=termo)
        ).distinct()
    if apenas_com_fotos:
        ordens = ordens.filter(total_fotos_os__gt=0)
    return ordens.order_by("-data_registro", "-pk")


def sugestoes_servicos(ordem: OrdemServico) -> list[str]:
    vistos = set()
    resultado = []
    for nome in [*SUGESTOES_SERVICOS, *ordem.tipos_servico_labels, *ordem.componentes_labels]:
        nome = str(nome or "").strip()
        normalizado = normalizar_nome_servico(nome)
        if nome and normalizado not in vistos:
            vistos.add(normalizado)
            resultado.append(nome)
    return resultado


def serializar_galeria_os(ordem: OrdemServico, usuario=None) -> dict:
    servicos = (
        ServicoFotosOS.objects.filter(ordem_servico=ordem)
        .annotate(
            total_fotos=Count("fotos", distinct=True),
            primeira_foto_em=Min("fotos__criado_em"),
            ultima_foto_em=Max("fotos__atualizado_em"),
        )
        .order_by("nome_normalizado", "pk")
    )
    dados_servicos = []
    for servico in servicos:
        fotos = list(servico.fotos.order_by("-data_referencia", "-sequencial_dia", "-id")[:5])
        primeira = min(
            (valor for valor in (servico.criado_em, servico.primeira_foto_em) if valor is not None),
            default=servico.criado_em,
        )
        ultima = max(
            (valor for valor in (servico.atualizado_em, servico.ultima_foto_em) if valor is not None),
            default=servico.atualizado_em,
        )
        dados_servicos.append(
            {
                "id": servico.pk,
                "nome": servico.nome,
                "nome_pasta": servico.nome_pasta,
                "descricao": servico.descricao,
                "total_fotos": servico.total_fotos,
                "primeira_alteracao_em": primeira.isoformat(),
                "ultima_alteracao_em": ultima.isoformat(),
                "fotos_preview": [serializar_foto(foto) for foto in fotos],
                "url_zip": reverse("fotos:zip_servico", args=[servico.pk]),
            }
        )
    return {
        "os": serializar_os(ordem, com_capa=False),
        "servicos": dados_servicos,
        "fotografos": listar_fotografos(),
        "sugestoes_servicos": sugestoes_servicos(ordem),
        "etapas": [{"value": valor, "label": nome} for valor, nome in FotoOS._meta.get_field("etapa").choices],
        "url_zip": reverse("fotos:zip_os", args=[ordem.pk]),
        "url_relatorio_pdf": reverse("fotos:relatorio_pdf_os", args=[ordem.pk]),
        "permissoes": serializar_permissoes(usuario) if usuario is not None else {},
        "hoje": timezone.localdate().isoformat(),
        "limite_video_bytes": int(getattr(settings, "FOTOS_LIMITE_VIDEO_BYTES", 500 * 1024 * 1024)),
    }


def obter_queryset_fotos(servico: ServicoFotosOS, filtros: dict | None = None):
    filtros = filtros or {}
    fotos = servico.fotos.select_related("fotografo_usuario", "fotografo_funcionario", "enviado_por")
    etapa = str(filtros.get("etapa") or "").strip()
    if etapa:
        fotos = fotos.filter(etapa=etapa)
    if str(filtros.get("apenas_destaque") or "").lower() in {"1", "true", "sim"}:
        fotos = fotos.filter(destaque_relatorio=True)
    inicio = filtros.get("data_inicio")
    fim = filtros.get("data_fim")
    try:
        if inicio:
            fotos = fotos.filter(data_referencia__gte=date.fromisoformat(str(inicio)))
        if fim:
            fotos = fotos.filter(data_referencia__lte=date.fromisoformat(str(fim)))
    except ValueError as exc:
        raise ValidationError("Use datas no formato AAAA-MM-DD.") from exc
    fotografo_key = str(filtros.get("fotografo") or "").strip()
    if fotografo_key:
        pessoa = resolver_fotografo_key(fotografo_key)
        q_fotografo = Q(fotografo_usuario_id=pessoa.usuario.pk) if pessoa.usuario else Q(pk__in=[])
        if pessoa.funcionario:
            q_fotografo |= Q(fotografo_funcionario_id=pessoa.funcionario.pk)
        fotos = fotos.filter(q_fotografo)
    busca = str(filtros.get("busca") or "").strip()
    if busca:
        fotos = fotos.filter(
            Q(legenda__icontains=busca)
            | Q(nome_arquivo__icontains=busca)
            | Q(nome_original__icontains=busca)
            | Q(fotografo_nome__icontains=busca)
        )
    ordem = str(filtros.get("ordem") or "recentes")
    if ordem == "antigas":
        return fotos.order_by("data_referencia", "sequencial_dia", "id")
    if ordem == "arquivo":
        return fotos.order_by("nome_arquivo", "id")
    return fotos.order_by("-data_referencia", "-sequencial_dia", "-id")


def obter_servico(servico_id: int) -> ServicoFotosOS:
    return get_object_or_404(ServicoFotosOS.objects.select_related("ordem_servico", "ordem_servico__cliente"), pk=servico_id)


def obter_foto(foto_id: int) -> FotoOS:
    return get_object_or_404(FotoOS.objects.select_related("servico", "servico__ordem_servico"), pk=foto_id)