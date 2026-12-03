from django.db.models.signals import m2m_changed, post_save, pre_save
from django.dispatch import receiver

from cadastros.models import Cliente, OrdemServico as OrdemServicoCadastros, Usinas
from .models import DocumentoItem, OrdemServico as OrdemServicoOrganizador
from .sync_fs import mover_pasta_os, norm_caminho, realocar_documentos_queryset


def _capturar_estado_orgs(orgs_qs) -> list[dict]:
    estados = []
    for org in orgs_qs.select_related(
        "ordem_cadastros__cliente",
        "ordem_cadastros__maquina__usina",
        "usina",
    ).prefetch_related("ordem_cadastros__usinas", "ordem_cadastros__maquinas__usina"):
        estados.append({
            "id": org.id,
            "pasta_antiga": org.caminho_pasta,
            "numero_doc_antigo": org.numero_doc,
            "nome_antigo": org.nome_os,
        })
    return estados


def _aplicar_pos_alteracao_orgs(estados: list[dict]) -> None:
    vistos: set[int] = set()
    for est in estados:
        org_id = est["id"]
        if org_id in vistos:
            continue
        vistos.add(org_id)

        org = (
            OrdemServicoOrganizador.objects.select_related(
                "ordem_cadastros__cliente",
                "ordem_cadastros__maquina__usina",
                "usina",
            )
            .prefetch_related("ordem_cadastros__usinas", "ordem_cadastros__maquinas__usina")
            .filter(pk=org_id)
            .first()
        )
        if not org:
            continue

        # Mantém descricao alinhada se ela coincidia com o nome antigo da OS
        if org.ordem_cadastros and org.ordem_cadastros.nome:
            if not org.descricao or org.descricao == est.get("nome_antigo"):
                OrdemServicoOrganizador.objects.filter(pk=org.pk).update(
                    descricao=org.ordem_cadastros.nome
                )
                org.descricao = org.ordem_cadastros.nome

        # Se a usina vinculada à organização foi removida do escopo da OS oficial, reajusta antes de mover
        if org.ordem_cadastros and org.usina_id:
            escopo = org.ordem_cadastros.usinas_escopo
            escopo_ids = {u.id for u in escopo}
            if org.usina_id not in escopo_ids:
                org.usina = escopo[0] if len(escopo) == 1 else None
                OrdemServicoOrganizador.objects.filter(pk=org.pk).update(usina=org.usina)

        if norm_caminho(est["pasta_antiga"]) != norm_caminho(org.caminho_pasta):
            mover_pasta_os(org, est["pasta_antiga"])
        if org.numero_doc != est["numero_doc_antigo"]:
            realocar_documentos_queryset(
                DocumentoItem.objects.filter(item__subconjunto__conjunto__os=org)
            )


@receiver(pre_save, sender=OrdemServicoCadastros)
def _os_cadastros_pre_save(sender, instance, **kwargs):
    if instance.pk:
        instance._org_estados_prev = _capturar_estado_orgs(
            OrdemServicoOrganizador.objects.filter(ordem_cadastros_id=instance.pk)
        )


@receiver(post_save, sender=OrdemServicoCadastros)
def _os_cadastros_post_save(sender, instance, **kwargs):
    estados = getattr(instance, "_org_estados_prev", None)
    if estados:
        _aplicar_pos_alteracao_orgs(estados)
        delattr(instance, "_org_estados_prev")


@receiver(m2m_changed, sender=OrdemServicoCadastros.usinas.through)
def _os_cadastros_usinas_m2m(sender, instance, action, **kwargs):
    if action in ("pre_add", "pre_remove", "pre_clear"):
        instance._org_estados_m2m_prev = _capturar_estado_orgs(
            OrdemServicoOrganizador.objects.filter(ordem_cadastros_id=instance.pk)
        )
    elif action in ("post_add", "post_remove", "post_clear"):
        estados = getattr(instance, "_org_estados_m2m_prev", None)
        if estados:
            _aplicar_pos_alteracao_orgs(estados)
            delattr(instance, "_org_estados_m2m_prev")


@receiver(pre_save, sender=Cliente)
def _cliente_pre_save(sender, instance, **kwargs):
    if instance.pk:
        instance._org_estados_prev = _capturar_estado_orgs(
            OrdemServicoOrganizador.objects.filter(ordem_cadastros__cliente_id=instance.pk)
        )


@receiver(post_save, sender=Cliente)
def _cliente_post_save(sender, instance, **kwargs):
    estados = getattr(instance, "_org_estados_prev", None)
    if estados:
        _aplicar_pos_alteracao_orgs(estados)
        delattr(instance, "_org_estados_prev")


@receiver(pre_save, sender=Usinas)
def _usina_pre_save(sender, instance, **kwargs):
    if instance.pk:
        instance._org_estados_prev = _capturar_estado_orgs(
            OrdemServicoOrganizador.objects.filter(usina_id=instance.pk)
            | OrdemServicoOrganizador.objects.filter(ordem_cadastros__usinas__id=instance.pk)
        )


@receiver(post_save, sender=Usinas)
def _usina_post_save(sender, instance, **kwargs):
    estados = getattr(instance, "_org_estados_prev", None)
    if estados:
        _aplicar_pos_alteracao_orgs(estados)
        delattr(instance, "_org_estados_prev")
