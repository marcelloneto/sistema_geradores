"""
Execução transacional da importação de planilha Excel para uma Ordem de Serviço.
"""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import (
    CRIADOR_CHOICES,
    Conjunto,
    DocumentoItem,
    HistoricoDocumento,
    Item,
    OrdemServico,
    Subconjunto,
)
from .analise import ResultadoAnaliseExcel


@transaction.atomic
def executar_importacao_excel(
    os_obj: OrdemServico,
    resultado: ResultadoAnaliseExcel,
    criado_por: str,
    user=None,
) -> dict:
    criador = criado_por or CRIADOR_CHOICES[0][0]
    usuario_log = user if (user and getattr(user, "is_authenticated", False)) else None

    criados = 0
    atualizados = 0
    pulados = 0
    erros: list[str] = []

    conj_cache: dict[str, Conjunto] = {
        c.acronimo_vv.strip(): c for c in os_obj.conjuntos.all()
    }
    sub_cache: dict[tuple[int, str], Subconjunto] = {}
    item_cache: dict[tuple[int, str], Item] = {}

    for row in resultado.linhas:
        if row.acao == "erro":
            erros.append(f"Linha {row.linha_excel}: {row.motivo}")
            continue
        if row.acao == "pular":
            pulados += 1
            continue

        sid = transaction.savepoint()
        conj_keys_antes = set(conj_cache.keys())
        sub_keys_antes = set(sub_cache.keys())
        item_keys_antes = set(item_cache.keys())
        try:
            with transaction.atomic():
                if row.modelo_codigo and os_obj.modelo_codigo != row.modelo_codigo and not os_obj.possui_itens:
                    os_obj.modelo_codigo = row.modelo_codigo
                    os_obj.save()

                conj = conj_cache.get(row.acronimo_vv)
                if conj is None:
                    titulo_conj_safe = row.titulo_conj
                    if titulo_conj_safe:
                        conflito = any(
                            c.titulo_1 and c.titulo_1.strip().lower() == titulo_conj_safe.strip().lower()
                            for c in conj_cache.values()
                        )
                        if conflito:
                            titulo_conj_safe = f"{titulo_conj_safe} ({row.acronimo_vv})"

                    conj = Conjunto.objects.create(
                        os=os_obj,
                        acronimo_vv=row.acronimo_vv,
                        titulo_1=titulo_conj_safe,
                        disciplina=row.disciplina,
                        criado_por=criador,
                    )
                    conj_cache[row.acronimo_vv] = conj
                else:
                    alterado_c = False
                    if row.titulo_conj and not conj.titulo_1:
                        conj.titulo_1 = row.titulo_conj
                        alterado_c = True
                    if row.disciplina and conj.disciplina != row.disciplina:
                        conj.disciplina = row.disciplina
                        alterado_c = True
                    if alterado_c:
                        conj.save()

                uu_key = (conj.id, row.acronimo_uu)
                sub = sub_cache.get(uu_key)
                if sub is None:
                    sub = Subconjunto.objects.filter(conjunto=conj, acronimo_uu=row.acronimo_uu).first()
                    if sub is None:
                        sub = Subconjunto.objects.create(
                            conjunto=conj,
                            acronimo_uu=row.acronimo_uu,
                            titulo_2=row.titulo_sub,
                            criado_por=criador,
                        )
                    elif row.titulo_sub and not sub.titulo_2:
                        sub.titulo_2 = row.titulo_sub
                        sub.save()
                    sub_cache[uu_key] = sub

                it_key = (sub.id, row.acronimo_tt)
                item = item_cache.get(it_key)
                if item is None:
                    item = Item.objects.filter(subconjunto=sub, acronimo_tt=row.acronimo_tt).first()
                    if item is None:
                        titulo_item_safe = row.titulo_item
                        if titulo_item_safe and Item.objects.filter(
                            subconjunto=sub, titulo_3__iexact=titulo_item_safe
                        ).exists():
                            titulo_item_safe = f"{titulo_item_safe} ({row.acronimo_tt})"
                        item = Item.objects.create(
                            subconjunto=sub,
                            acronimo_tt=row.acronimo_tt,
                            titulo_3=titulo_item_safe,
                            criado_por=criador,
                        )
                    elif row.titulo_item and not item.titulo_3:
                        if not Item.objects.filter(
                            subconjunto=sub, titulo_3__iexact=row.titulo_item
                        ).exclude(pk=item.pk).exists():
                            item.titulo_3 = row.titulo_item
                            item.save()
                    item_cache[it_key] = item

                doc = DocumentoItem.objects.filter(
                    item=item, tipo_documento=row.tipo_documento
                ).first()

                if doc is None:
                    doc = DocumentoItem.objects.create(
                        item=item,
                        tipo_documento=row.tipo_documento,
                        criado_por=criador,
                        esconder_titulo_2=row.esconder_t2,
                        esconder_titulo_3=row.esconder_t3,
                        titulo_3_custom=row.titulo_3_custom,
                        status=row.status,
                        revisao=row.revisao,
                        responsavel=row.responsavel,
                        data_emissao_inicial=row.data_emissao_inicial,
                        data_emissao_final=row.data_emissao_final,
                    )
                    HistoricoDocumento.objects.create(
                        documento=doc,
                        usuario=usuario_log,
                        acao=f"Cadastrado via importação de planilha Excel ({resultado.aba_utilizada})",
                    )
                    criados += 1
                else:
                    doc.status = row.status
                    doc.revisao = row.revisao
                    if row.responsavel:
                        doc.responsavel = row.responsavel
                    if row.data_emissao_inicial:
                        doc.data_emissao_inicial = row.data_emissao_inicial
                    if row.data_emissao_final:
                        doc.data_emissao_final = row.data_emissao_final
                    doc.esconder_titulo_2 = row.esconder_t2
                    doc.esconder_titulo_3 = row.esconder_t3
                    if row.titulo_3_custom:
                        doc.titulo_3_custom = row.titulo_3_custom
                    doc.save()
                    HistoricoDocumento.objects.create(
                        documento=doc,
                        usuario=usuario_log,
                        acao=f"Atualizado via importação de planilha Excel ({resultado.aba_utilizada})",
                    )
                    atualizados += 1
            transaction.savepoint_commit(sid)
        except (ValidationError, Exception) as exc:
            transaction.savepoint_rollback(sid)
            for k in set(conj_cache.keys()) - conj_keys_antes:
                conj_cache.pop(k, None)
            for k in set(sub_cache.keys()) - sub_keys_antes:
                sub_cache.pop(k, None)
            for k in set(item_cache.keys()) - item_keys_antes:
                item_cache.pop(k, None)
            erros.append(f"Linha {row.linha_excel} ({row.codigo_gerado}): {exc}")

    return {
        "criados": criados,
        "atualizados": atualizados,
        "pulados": pulados,
        "erros": erros,
    }
