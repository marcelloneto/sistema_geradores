"""
Serviços de serialização, persistência e simulação em tempo real
para o Editor Modular de Orçamentos (React + Django).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from cadastros.models import (Cliente, DadosGeometricosMaquina, DadosPerifericos, FerramentasFabricacao, Maquina, MateriaisBobinagemRoebel, TipoAcionamento, TipoPlanta, Usinas)
from cadastros.services.processo_impregnacao import (
    ProcessoImpregnacao,
    obter_tipo_fita_exigido,
    resolver_politica_impregnacao,
    validar_compatibilidade_fita_processo,
    validar_processo_para_tensao,
)
from calculos.calculos.compilador import CompiladorCalculosOrcamento
from calculos.calculos.isolacao_transposicao import (
    formatar_metros_transposicao,
    formatar_rolos_transposicao,
    rotulo_rolo_exibicao,
)
from calculos.calculos.variacoes_bobina import preparar_variacoes_bobina
from materiais.models import (
    Condutor,
    Fita,
    Isolacao,
    Material,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)
from materiais.services.selecao_service import (
    CONTEXTO_POR_CAMPO_TECNICO,
    serializar_opcao_selecao,
    validar_material_para_campo,
)
from .custos import calcular_valores_orcamento, fmt_moeda_br, fmt_num_br
from .escopo import (
    ALIASES_ITENS,
    ITENS_POR_ID,
    SETORES_CATALOGO,
    resolver_escopo_orcamento,
    serializar_catalogo_escopo,
)
from .models import BobinaVariacaoOrcamento, DadosGeometricosRoebel, MateriaisOrcamentoRoebel, Orcamento


class ValidacaoMateriaisError(ValueError):
    """Erro de validação de finalidade de materiais com mapa por campo."""

    def __init__(self, erros_campos: dict[str, str]):
        self.erros_campos = erros_campos
        super().__init__(" ".join(erros_campos.values()))


def _validar_finalidades_materiais(
    mats: dict,
    *,
    mat_atual: MateriaisOrcamentoRoebel | None = None,
    geom: dict | None = None,
    roebel_atual: DadosGeometricosRoebel | None = None,
    processo_efetivo: str | None = None,
    isolacao_principal_no_escopo: bool = True,
    familia_construtiva: str = "",
) -> None:
    """
    Valida no backend os materiais selecionados no orçamento por tipo concreto,
    existência, status ativo (preservando o mesmo registro inativo já vinculado),
    política contextual (aplicação/processo) e requisitos técnicos explícitos
    (ex.: sem adesivo, exclusão de revestimentos em impregnação principal e tipo
    de fita exigido exclusivamente na isolação principal de mica).
    """
    erros_campos: dict[str, str] = {}
    tipo_fita_principal = (
        obter_tipo_fita_exigido(processo_efetivo) or None
        if isolacao_principal_no_escopo and processo_efetivo
        else None
    )

    if isinstance(mats, dict):
        for campo, raw_id in mats.items():
            if campo not in CONTEXTO_POR_CAMPO_TECNICO:
                continue
            mat_id = _to_int(raw_id)
            if not mat_id:
                continue
            atual_id = getattr(mat_atual, f"{campo}_id", None) if mat_atual is not None else None
            _, erro = validar_material_para_campo(
                mat_id,
                campo,
                atual_id=atual_id,
                rotulo_campo=campo,
                tipo_fita_isolante=tipo_fita_principal if campo == "isolacao_principal" else None,
                processo=processo_efetivo or "",
                familia_construtiva=familia_construtiva,
            )
            if erro:
                erros_campos[campo] = erro

    if isinstance(geom, dict):
        for campo_cond in ("fundo_condutor", "topo_condutor"):
            cond_id = _to_int(geom.get(campo_cond))
            if not cond_id:
                continue
            atual_cond_id = (
                getattr(roebel_atual, f"{campo_cond}_id", None)
                if roebel_atual is not None
                else None
            )
            _, erro = validar_material_para_campo(
                cond_id,
                campo_cond,
                atual_id=atual_cond_id,
                rotulo_campo=campo_cond,
            )
            if erro:
                erros_campos[campo_cond] = erro

    if erros_campos:
        raise ValidacaoMateriaisError(erros_campos)


def _extrair_selecoes_legadas(
    mat: MateriaisOrcamentoRoebel | None,
    *,
    politica_impregnacao: dict | None = None,
) -> dict[str, dict]:
    """
    No modo de edição, retorna metadados mínimos apenas para materiais já salvos
    que estejam inativos ou violem requisito técnico explícito (ex.: adesivado em
    proteção sem adesivo, ou fita incompatível com o processo de impregnação ativo).
    Finalidade diferente ou vazia não gera alerta legado.
    """
    if mat is None:
        return {}

    selecoes: dict[str, dict] = {}
    processo_efetivo = (politica_impregnacao or {}).get("processo_efetivo") or ""
    for campo in CONTEXTO_POR_CAMPO_TECNICO:
        if not hasattr(mat, campo):
            continue
        obj = getattr(mat, campo, None)
        if obj is None:
            continue
        if campo == "protecao_forma_sem_adesivo" and getattr(obj, "adesivado", None) is True:
            selecoes[campo] = {
                "id": obj.id,
                "codigo": obj.codigo_material or "",
                "nome": obj.nome,
                "finalidades": [],
                "motivo": "Material salvo atualmente está marcado como adesivado.",
            }
        elif campo == "isolacao_principal" and processo_efetivo:
            compativel, motivo_comp = validar_compatibilidade_fita_processo(obj, processo_efetivo)
            if not compativel:
                selecoes[campo] = {
                    "id": obj.id,
                    "codigo": obj.codigo_material or "",
                    "nome": obj.nome,
                    "finalidades": [],
                    "inativo": not getattr(obj, "ativo", True),
                    "motivo": motivo_comp,
                }
        elif not getattr(obj, "ativo", True):
            selecoes[campo] = {
                "id": obj.id,
                "codigo": obj.codigo_material or "",
                "nome": obj.nome,
                "finalidades": [],
                "inativo": True,
                "motivo": "Inativo — seleção atual",
            }
    return selecoes


def _resolver_tensao_e_validar_impregnacao(
    dg: dict,
    *,
    maquina: Maquina | None,
    escopo_itens: list[str],
    orcamento_atual: Orcamento | None = None,
) -> tuple[Decimal | None, str, dict]:
    """
    Normaliza `tensao_nominal_v` e `processo_impregnacao` do orçamento.
    Não exige tensão nem processo quando `isolacao_principal` não está no escopo.
    """
    tensao_raw = dg.get("tensao_nominal_v")
    tensao_nominal_v: Decimal | None = None
    if tensao_raw not in (None, ""):
        tensao_nominal_v = _to_dec(tensao_raw)
        if tensao_nominal_v is None or tensao_nominal_v <= 0:
            raise ValidacaoMateriaisError(
                {"tensao_nominal_v": "Informe uma tensão nominal em volts maior que zero."}
            )

    tensao_efetiva = (
        tensao_nominal_v
        if tensao_nominal_v is not None
        else getattr(maquina, "tensao_v", None)
    )
    proc_raw = str(dg.get("processo_impregnacao") or "").strip()
    iso_no_escopo = (not escopo_itens) or ("isolacao_principal" in escopo_itens)

    if not iso_no_escopo:
        if proc_raw and proc_raw not in ProcessoImpregnacao.values:
            raise ValidacaoMateriaisError(
                {"processo_impregnacao": "Processo de impregnação inválido."}
            )
        politica = resolver_politica_impregnacao(tensao_efetiva, processo_salvo=proc_raw)
        return tensao_nominal_v, proc_raw, politica

    proc_salvo_anterior = (
        str(getattr(orcamento_atual, "processo_impregnacao", "") or "").strip()
        if orcamento_atual is not None
        else ""
    )
    if proc_raw == "":
        proc_norm, erro_proc = validar_processo_para_tensao(
            "",
            tensao_efetiva,
            permitir_vazio=True,
        )
        if erro_proc:
            raise ValidacaoMateriaisError({"processo_impregnacao": erro_proc})
    else:
        proc_norm, erro_proc = validar_processo_para_tensao(
            proc_raw,
            tensao_efetiva,
            permitir_vazio=False,
        )
        if erro_proc:
            # Permite preservar processo legado salvo se não foi alterado em tensão pendente
            politica_tmp = resolver_politica_impregnacao(tensao_efetiva, processo_salvo=proc_raw)
            if (
                orcamento_atual is not None
                and proc_raw == proc_salvo_anterior
                and politica_tmp.get("faixa") in ("sem_tensao", "fora_faixa")
            ):
                proc_norm = proc_raw
            else:
                raise ValidacaoMateriaisError({"processo_impregnacao": erro_proc})

    politica = resolver_politica_impregnacao(tensao_efetiva, processo_salvo=proc_norm)
    return tensao_nominal_v, proc_norm, politica


def _to_dec(val, default=None) -> Decimal | None:
    if val is None or str(val).strip() == "":
        return default
    try:
        return Decimal(str(val).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _to_int(val, default=None) -> int | None:
    if val is None or str(val).strip() == "":
        return default
    try:
        return int(Decimal(str(val).strip().replace(",", ".")))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _dec_str(val) -> str:
    if val is None:
        return ""
    return str(val)


def _to_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or "").strip().lower() in {"1", "true", "yes", "on", "sim"}


def _variacoes_serializadas(roebel: DadosGeometricosRoebel | None) -> list[dict]:
    if roebel is None:
        return []
    return [
        {
            "id": item.pk,
            "ordem": item.ordem,
            "passo": item.passo or "",
            "quantidade": str(item.quantidade),
            "parte_reta_mm": _dec_str(item.parte_reta_mm),
            "cabeceira_a_mm": _dec_str(item.cabeceira_a_mm),
            "cabeceira_b_mm": _dec_str(item.cabeceira_b_mm),
            "raio_cabeceira_mm": _dec_str(item.raio_cabeceira_mm),
            "ponta_mm": _dec_str(item.ponta_mm),
        }
        for item in roebel.variacoes_bobinas.all()
    ]


def _validar_variacoes_orcamento(raw, quantidade: int, tipo_bobinado: str) -> list[dict]:
    return preparar_variacoes_bobina(
        raw,
        total_bobinas=quantidade,
        sobressalentes=0,
        tipo_bobinado=tipo_bobinado,
        espiras_por_bobina=1,
    )


def _salvar_variacoes_orcamento(roebel: DadosGeometricosRoebel, preparados: list[dict]) -> None:
    existentes = {item.pk: item for item in roebel.variacoes_bobinas.all()}
    ids_enviados = set()
    for dados in preparados:
        pk = _to_int(dados.get("id"))
        if pk and pk not in existentes:
            raise ValueError("Variacao informada nao pertence a este orcamento.")
        if pk and pk in ids_enviados:
            raise ValueError("A mesma variacao foi enviada mais de uma vez.")
        if pk:
            ids_enviados.add(pk)
    roebel.variacoes_bobinas.exclude(pk__in=ids_enviados).delete()
    for existente in existentes.values():
        if existente.pk in ids_enviados:
            existente.ordem += 1000
            existente.save(update_fields=["ordem"])
    for dados in preparados:
        pk = _to_int(dados.get("id"))
        item = existentes.get(pk) if pk else None
        if item is None:
            item = BobinaVariacaoOrcamento(dados_roebel=roebel)
        item.ordem = dados["ordem"]
        item.passo = dados["passo"]
        item.quantidade = dados["quantidade"]
        for campo in ("parte_reta_mm", "cabeceira_a_mm", "cabeceira_b_mm", "raio_cabeceira_mm", "ponta_mm"):
            setattr(item, campo, dados[campo])
        item.save()


def _serializar_opcao_material(obj) -> dict:
    inst = getattr(obj, "instancia_especifica", obj)
    preco = getattr(inst, "preco", None)
    un_obj = getattr(inst, "unidade_preco", None)
    un_simbolo = getattr(un_obj, "simbolo", "") if un_obj else ""
    preco_fmt = ""
    if preco is not None:
        try:
            if Decimal(str(preco)) > 0:
                preco_fmt = f"{fmt_moeda_br(Decimal(str(preco)))}" + (f"/{un_simbolo}" if un_simbolo else "")
        except InvalidOperation:
            pass
    codigo = getattr(inst, "codigo_material", "") or ""
    nome = getattr(inst, "nome", str(inst))
    meta = serializar_opcao_selecao(inst)
    return {
        **meta,
        "id": obj.id,
        "codigo": codigo,
        "nome": nome,
        "label": f"{codigo} — {nome}" if codigo else nome,
        "preco_fmt": preco_fmt,
        "unidade": un_simbolo,
    }


def serializar_materiais_agrupados(
    listas: set[str] | list[str] | None = None,
) -> dict[str, list[dict]]:
    from .views import get_materiais_agrupados

    agrupados = get_materiais_agrupados(listas=listas)
    return {
        chave: [_serializar_opcao_material(item) for item in qs]
        for chave, qs in agrupados.items()
    }


def serializar_orcamento_para_editor(orcamento: Orcamento | None = None) -> dict:
    hoje = timezone.localdate()
    validade_default = (hoje + timezone.timedelta(days=30)).isoformat()

    if orcamento is None:
        return {
            "id": None,
            "codigo": "NOVO",
            "dados_gerais": {
                "cliente": "",
                "tipo_planta": Orcamento.TipoPlanta.USINA,
                "usina": "",
                "unidade_fabril": "",
                "tag_equipamento": "",
                "maquina": "",
                "tensao_nominal_v": "",
                "processo_impregnacao": "",
                "tipo_acionamento": "",
                "quantidade_barras": "1",
                "tipo_bobina": Orcamento.TipoBobina.BARRA_ROEBEL,
                "tipo_bobinado": Orcamento.TipoBobinado.ONDULADO,
                "tipo_construcao_roebel": Orcamento.TipoConstrucaoRoebel.SIMPLES,
                "status": Orcamento.Status.ATIVO,
                "data_validade": validade_default,
                "observacoes": "",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
            },
            "escopo_setores": [],
            "escopo_itens": [],
            "geometria": {
                "fundo_a": "", "fundo_b": "", "fundo_c": "", "fundo_d": "", "fundo_l": "",
                "fundo_num_condutores": "", "fundo_num_espiras": "", "fundo_condutores_por_espira": "",
                "fundo_tipo_construcao_roebel": "simples", "fundo_comprimento_transposicao_mm": "40.00", "fundo_n_transposicao": "",
                "fundo_condutor": "",
                "topo_a": "", "topo_b": "", "topo_c": "", "topo_d": "", "topo_l": "",
                "topo_num_condutores": "", "topo_num_espiras": "", "topo_condutores_por_espira": "",
                "topo_tipo_construcao_roebel": "simples", "topo_comprimento_transposicao_mm": "40.00", "topo_n_transposicao": "",
                "topo_condutor": "",
                "croqui_j": "", "croqui_k": "", "croqui_l": "", "croqui_ponta": "",
                "passo": "", "possui_varios_tamanhos_bobina": False, "variacoes_bobinas": [],
                "tipo_canal": "duplo",
                "numero_espiras": "", "condutores_por_espira": "",
                "ranhura_a": "", "ranhura_b": "", "ranhura_c": "", "ranhura_d": "",
                "tipo_parametro_ranhura": "folga",
                "folga_ranhura": "", "espessura_isolacao": "",
                "feixe_largura_mm": "", "feixe_altura_mm": "",
            },
            "materiais": {},
            "selecoes_legadas": {},
            "parametros": {
                "sobreposicao_iso_principal": "50.00",
                "sobreposicao_iso_panqueca": "50.00",
                "sobreposicao_semicondutiva": "50.00",
                "comprimento_semicondutiva_cabeceira_mm": "200.00",
                "sobreposicao_fibra_vidro": "30.00",
            },
            "itens_manuais": {},
            "ferramentas_fabricacao": {},
        }

    from .views import CAMPOS_MATERIAIS_ROEBEL

    roebel = getattr(orcamento, "dados_roebel", None)
    mat = getattr(orcamento, "materiais_roebel", None)
    escopo = resolver_escopo_orcamento(orcamento)
    tensao_efetiva = (
        orcamento.tensao_nominal_v
        if orcamento.tensao_nominal_v is not None
        else getattr(getattr(orcamento, "maquina", None), "tensao_v", None)
    )
    politica_impregnacao = resolver_politica_impregnacao(
        tensao_efetiva,
        processo_salvo=orcamento.processo_impregnacao or "",
    )

    materiais_dict = {}
    if mat:
        for campo in CAMPOS_MATERIAIS_ROEBEL:
            val_id = getattr(mat, f"{campo}_id", None)
            if val_id:
                materiais_dict[campo] = str(val_id)

    return {
        "id": orcamento.id,
        "codigo": f"ORC-{orcamento.id:04d}",
        "dados_gerais": {
            "cliente": str(orcamento.cliente_id or ""),
            "tipo_planta": orcamento.tipo_planta or Orcamento.TipoPlanta.USINA,
            "usina": str(orcamento.usina_id or ""),
            "unidade_fabril": orcamento.unidade_fabril or "",
            "tag_equipamento": orcamento.tag_equipamento or "",
            "maquina": str(orcamento.maquina_id or ""),
            "tensao_nominal_v": _dec_str(orcamento.tensao_nominal_v),
            "processo_impregnacao": orcamento.processo_impregnacao or "",
            "tipo_acionamento": orcamento.tipo_acionamento or "",
            "quantidade_barras": str(orcamento.quantidade_barras or 1),
            "tipo_bobina": orcamento.tipo_bobina or Orcamento.TipoBobina.BARRA_ROEBEL,
            "tipo_bobinado": orcamento.tipo_bobinado or "",
            "tipo_construcao_roebel": orcamento.tipo_construcao_roebel or Orcamento.TipoConstrucaoRoebel.SIMPLES,
            "status": orcamento.status or Orcamento.Status.ATIVO,
            "data_validade": orcamento.data_validade.isoformat() if orcamento.data_validade else validade_default,
            "observacoes": orcamento.observacoes or "",
            "sobressalente_bobinas": _dec_str(getattr(mat, "sobressalente_bobinas", Decimal("0"))),
            "coeficiente_seguranca_bobinas": _dec_str(getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.00"))),
        },
        "escopo_setores": escopo["setores"],
        "escopo_itens": escopo["itens"],
        "geometria": {
            "fundo_a": _dec_str(getattr(roebel, "fundo_a", None)),
            "fundo_b": _dec_str(getattr(roebel, "fundo_b", None)),
            "fundo_c": _dec_str(getattr(roebel, "fundo_c", None)),
            "fundo_d": _dec_str(getattr(roebel, "fundo_d", None)),
            "fundo_l": _dec_str(getattr(roebel, "fundo_l", None)),
            "fundo_num_condutores": _dec_str(getattr(roebel, "fundo_num_condutores", None)),
            "fundo_tipo_construcao_roebel": getattr(roebel, "fundo_tipo_construcao_roebel", "simples") or "simples",
            "fundo_comprimento_transposicao_mm": _dec_str(getattr(roebel, "fundo_comprimento_transposicao_mm", Decimal("40.00"))),
            "fundo_n_transposicao": _dec_str(getattr(roebel, "fundo_n_transposicao", None) if getattr(roebel, "fundo_n_transposicao", None) is not None else ((getattr(roebel, "fundo_num_condutores", 0) or 0) * 2)),
            "fundo_num_espiras": _dec_str(getattr(roebel, "fundo_num_espiras", None)),
            "fundo_condutores_por_espira": _dec_str(getattr(roebel, "fundo_condutores_por_espira", None)),
            "fundo_condutor": str(getattr(roebel, "fundo_condutor_id", "") or ""),
            "topo_a": _dec_str(getattr(roebel, "topo_a", None)),
            "topo_b": _dec_str(getattr(roebel, "topo_b", None)),
            "topo_c": _dec_str(getattr(roebel, "topo_c", None)),
            "topo_d": _dec_str(getattr(roebel, "topo_d", None)),
            "topo_l": _dec_str(getattr(roebel, "topo_l", None)),
            "topo_num_condutores": _dec_str(getattr(roebel, "topo_num_condutores", None)),
            "topo_tipo_construcao_roebel": getattr(roebel, "topo_tipo_construcao_roebel", "simples") or "simples",
            "topo_comprimento_transposicao_mm": _dec_str(getattr(roebel, "topo_comprimento_transposicao_mm", Decimal("40.00"))),
            "topo_n_transposicao": _dec_str(getattr(roebel, "topo_n_transposicao", None) if getattr(roebel, "topo_n_transposicao", None) is not None else ((getattr(roebel, "topo_num_condutores", 0) or 0) * 2)),
            "topo_num_espiras": _dec_str(getattr(roebel, "topo_num_espiras", None)),
            "topo_condutores_por_espira": _dec_str(getattr(roebel, "topo_condutores_por_espira", None)),
            "topo_condutor": str(getattr(roebel, "topo_condutor_id", "") or ""),
            "croqui_j": _dec_str(getattr(roebel, "croqui_j", None)),
            "croqui_k": _dec_str(getattr(roebel, "croqui_k", None)),
            "croqui_l": _dec_str(getattr(roebel, "croqui_l", None)),
            "croqui_ponta": _dec_str(getattr(roebel, "croqui_ponta", None)),
            "passo": getattr(roebel, "passo", "") or "",
            "possui_varios_tamanhos_bobina": bool(getattr(roebel, "possui_varios_tamanhos_bobina", False)),
            "variacoes_bobinas": _variacoes_serializadas(roebel),
            "tipo_canal": getattr(roebel, "tipo_canal", "duplo") or "duplo",
            "numero_espiras": _dec_str(getattr(roebel, "numero_espiras", None)),
            "condutores_por_espira": _dec_str(getattr(roebel, "condutores_por_espira", None)),
            "ranhura_a": _dec_str(getattr(roebel, "ranhura_a", None)),
            "ranhura_b": _dec_str(getattr(roebel, "ranhura_b", None)),
            "ranhura_c": _dec_str(getattr(roebel, "ranhura_c", None)),
            "ranhura_d": _dec_str(getattr(roebel, "ranhura_d", None)),
            "tipo_parametro_ranhura": getattr(roebel, "tipo_parametro_ranhura", "folga") or "folga",
            "folga_ranhura": _dec_str(getattr(roebel, "folga_ranhura", None)),
            "espessura_isolacao": _dec_str(getattr(roebel, "espessura_isolacao", None)),
            "feixe_largura_mm": _dec_str(getattr(roebel, "feixe_largura_mm", None)),
            "feixe_altura_mm": _dec_str(getattr(roebel, "feixe_altura_mm", None)),
        },
        "materiais": materiais_dict,
        "selecoes_legadas": _extrair_selecoes_legadas(mat, politica_impregnacao=politica_impregnacao),
        "parametros": {
            "sobreposicao_iso_principal": _dec_str(getattr(mat, "sobreposicao_iso_principal", Decimal("50.00"))),
            "sobreposicao_iso_panqueca": _dec_str(getattr(mat, "sobreposicao_iso_panqueca", Decimal("50.00"))),
            "sobreposicao_semicondutiva": _dec_str(getattr(mat, "sobreposicao_semicondutiva", Decimal("50.00"))),
            "comprimento_semicondutiva_cabeceira_mm": _dec_str(getattr(mat, "comprimento_semicondutiva_cabeceira_mm", Decimal("200.00"))),
            "sobreposicao_fibra_vidro": _dec_str(getattr(mat, "sobreposicao_fibra_vidro", Decimal("30.00"))),
        },
        "itens_manuais": getattr(mat, "itens_manuais", None) or {},
        "ferramentas_fabricacao": getattr(mat, "ferramentas_fabricacao", None) or {},
    }



def construir_importacao_maquina(maquina_id: int, cliente_id: int | None = None) -> dict:
    """Retorna materiais e ferramentas compatíveis do prontuário sem gravar no banco."""
    maquina = Maquina.objects.filter(pk=maquina_id).first()
    if not maquina:
        raise ValueError("Máquina não encontrada.")
    if cliente_id and maquina.cliente_id and maquina.cliente_id != cliente_id:
        raise ValueError("A máquina selecionada pertence a outro cliente.")

    estator = getattr(maquina, "dados_estator", None)
    if estator and estator.tipo_bobina == "multiespiras":
        posicoes = ["unica"]
    else:
        posicoes = ["fundo", "topo"]
    fontes = list(MateriaisBobinagemRoebel.objects.filter(maquina=maquina, posicao__in=posicoes))
    materiais = {}
    avisos = []
    campos_fk = [
        field.name for field in MateriaisOrcamentoRoebel._meta.concrete_fields
        if field.is_relation and field.name != "orcamento"
    ]
    campos_origem = {field.name for field in MateriaisBobinagemRoebel._meta.concrete_fields}
    for campo in campos_fk:
        if campo not in campos_origem:
            continue
        valores = [getattr(fonte, f"{campo}_id", None) for fonte in fontes]
        if campo == "cadarco_fibra_vidro":
            valores = [valor or getattr(fonte, "fita_acabamento_id", None) for fonte, valor in zip(fontes, valores)]
        unicos = list(dict.fromkeys(valor for valor in valores if valor))
        if len(unicos) > 1:
            avisos.append(f"{campo}: valores diferentes entre topo e fundo; deixado sem importar.")
        elif unicos:
            materiais[campo] = str(unicos[0])

    parametros = {}
    campos_parametros = (
        "sobreposicao_iso_panqueca", "sobreposicao_iso_principal",
        "sobreposicao_semicondutiva", "comprimento_semicondutiva_cabeceira_mm",
        "sobreposicao_fibra_vidro",
    )
    for campo in campos_parametros:
        valores = [getattr(fonte, campo, None) for fonte in fontes]
        unicos = list(dict.fromkeys(valor for valor in valores if valor is not None))
        if len(unicos) > 1:
            avisos.append(f"{campo}: valores diferentes entre topo e fundo; mantido o valor atual do orçamento.")
        elif unicos:
            parametros[campo] = str(unicos[0])

    ferramentas_modelo = FerramentasFabricacao.objects.filter(maquina=maquina).first()
    ferramentas = {}
    if ferramentas_modelo:
        for field in FerramentasFabricacao._meta.concrete_fields:
            if field.name in {"id", "maquina", "atualizado_em"}:
                continue
            valor = getattr(ferramentas_modelo, field.name)
            if valor not in (None, ""):
                ferramentas[field.name] = valor
        ferramentas["fixacoes_cura_isolacao"] = [
            {
                "tipo": item.tipo,
                "tamanho": item.tamanho,
                "comprimento_mm": str(item.comprimento_mm) if item.comprimento_mm is not None else "",
                "quantidade": str(item.quantidade),
                "ordem": item.ordem,
            }
            for item in ferramentas_modelo.fixacoes_cura_isolacao.all()
        ]
    dados_gerais = {}
    if maquina.tensao_v is not None:
        dados_gerais["tensao_nominal_v"] = str(maquina.tensao_v)
    proc_maquina = getattr(estator, "processo_impregnacao", "") or ""
    politica_importacao = resolver_politica_impregnacao(maquina.tensao_v, processo_salvo=proc_maquina)
    if politica_importacao.get("obrigatorio") and politica_importacao.get("processo_efetivo"):
        dados_gerais["processo_impregnacao"] = politica_importacao["processo_efetivo"]
    elif proc_maquina:
        dados_gerais["processo_impregnacao"] = proc_maquina

    proc_efetivo_imp = politica_importacao.get("processo_efetivo") or ""
    if proc_efetivo_imp and materiais.get("isolacao_principal"):
        iso_obj = Isolacao.objects.filter(pk=_to_int(materiais["isolacao_principal"])).first()
        if iso_obj is not None:
            compativel, motivo_comp = validar_compatibilidade_fita_processo(iso_obj, proc_efetivo_imp)
            if not compativel:
                materiais.pop("isolacao_principal", None)
                avisos.append(f"isolacao_principal: {motivo_comp} Deixada sem importar para seleção compatível.")

    for campo in ("sobressalente_bobinas", "coeficiente_seguranca_bobinas"):
        valores = [getattr(fonte, campo, None) for fonte in fontes]
        unicos = list(dict.fromkeys(valor for valor in valores if valor is not None))
        if len(unicos) > 1:
            avisos.append(f"{campo}: valores diferentes entre topo e fundo; mantido o valor atual do orçamento.")
        elif unicos:
            dados_gerais[campo] = str(unicos[0])
    return {"materiais": materiais, "parametros": parametros, "dados_gerais": dados_gerais,
            "ferramentas_fabricacao": ferramentas, "avisos": avisos}

def construir_bootstrap_editor(orcamento: Orcamento | None = None) -> dict:
    maquinas_raw = (
        Maquina.objects.select_related("cliente")
        .order_by("numero_serie")
        .values("id", "numero_serie", "cliente_id", "cliente__nome", "tensao_v")
    )
    maquinas_list = [
        {
            "id": m["id"],
            "numero_serie": m["numero_serie"],
            "cliente_id": m["cliente_id"],
            "cliente__nome": m["cliente__nome"],
            "tensao_v": str(m["tensao_v"]) if m["tensao_v"] is not None else "",
        }
        for m in maquinas_raw
    ]
    return {
        "modo": "editar" if orcamento is not None else "novo",
        "orcamento": serializar_orcamento_para_editor(orcamento),
        "catalogo": serializar_catalogo_escopo(),
        "clientes": list(Cliente.objects.order_by("nome").values("id", "nome")),
        "maquinas": maquinas_list,
        "usinas": list(Usinas.objects.order_by("nome").values("id", "nome")),
        "tipos_planta": [{"value": v, "label": l} for v, l in TipoPlanta.choices],
        "tipos_acionamento": [{"value": v, "label": l} for v, l in TipoAcionamento.choices],
        "tipos_bobina": [{"value": v, "label": l} for v, l in Orcamento.TipoBobina.choices],
        "tipos_bobinado": [{"value": v, "label": l} for v, l in Orcamento.TipoBobinado.choices],
        "processos_impregnacao": [{"value": v, "label": l} for v, l in ProcessoImpregnacao.choices],
        "status_choices": [{"value": v, "label": l} for v, l in Orcamento.Status.choices],
        "materiais": {},
        "urls": {
            "lista": reverse("orcamento:lista"),
            "materiais": reverse("orcamento:api_materiais"),
            "api_selecao_material": reverse("materiais:api_selecao"),
            "importar_maquina": reverse("orcamento:api_importar_maquina"),
            "simular": reverse("orcamento:api_simular"),
            "salvar": reverse("orcamento:api_salvar", args=[orcamento.id]) if orcamento else reverse("orcamento:api_criar"),
            "img_roebel": "/static/orcamento/img/barra_roebel_ondulada.png",
            "img_ranhura": "/static/orcamento/img/ranhura_medidas.png",
            "img_condutor": "/static/orcamento/img/condutor_medidas.png",
        },
    }


def _limpar_itens_manuais(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    limpo = {}
    for item_id, cfg in raw.items():
        if item_id not in ITENS_POR_ID:
            continue
        if isinstance(cfg, dict):
            qtd_raw = str(cfg.get("quantidade", "") or "").strip()
            obs = str(cfg.get("observacao", "") or "").strip()
            if qtd_raw or obs:
                limpo[item_id] = {"quantidade": qtd_raw, "observacao": obs}
        elif str(cfg or "").strip():
            limpo[item_id] = {"quantidade": str(cfg).strip(), "observacao": ""}
    return limpo


def _aplicar_dados_geometria(roebel_obj: DadosGeometricosRoebel, geom: dict) -> None:
    tipo_param = geom.get("tipo_parametro_ranhura") or "folga"
    roebel_obj.fundo_a = _to_dec(geom.get("fundo_a"))
    roebel_obj.fundo_b = _to_dec(geom.get("fundo_b"))
    roebel_obj.fundo_c = _to_dec(geom.get("fundo_c"))
    roebel_obj.fundo_d = _to_dec(geom.get("fundo_d"))
    roebel_obj.fundo_l = _to_dec(geom.get("fundo_l"))
    roebel_obj.fundo_num_condutores = _to_int(geom.get("fundo_num_condutores"))
    roebel_obj.fundo_tipo_construcao_roebel = geom.get("fundo_tipo_construcao_roebel") or "simples"
    roebel_obj.fundo_comprimento_transposicao_mm = _to_dec(geom.get("fundo_comprimento_transposicao_mm"), Decimal("40.00"))
    roebel_obj.fundo_n_transposicao = _to_int(geom.get("fundo_n_transposicao"))
    if roebel_obj.fundo_n_transposicao is None and roebel_obj.fundo_num_condutores:
        roebel_obj.fundo_n_transposicao = roebel_obj.fundo_num_condutores * 2
    roebel_obj.fundo_num_espiras = _to_int(geom.get("fundo_num_espiras"))
    roebel_obj.fundo_condutores_por_espira = _to_int(geom.get("fundo_condutores_por_espira"))
    roebel_obj.fundo_condutor_id = _to_int(geom.get("fundo_condutor"))

    roebel_obj.topo_a = _to_dec(geom.get("topo_a"))
    roebel_obj.topo_b = _to_dec(geom.get("topo_b"))
    roebel_obj.topo_c = _to_dec(geom.get("topo_c"))
    roebel_obj.topo_d = _to_dec(geom.get("topo_d"))
    roebel_obj.topo_l = _to_dec(geom.get("topo_l"))
    roebel_obj.topo_num_condutores = _to_int(geom.get("topo_num_condutores"))
    roebel_obj.topo_tipo_construcao_roebel = geom.get("topo_tipo_construcao_roebel") or "simples"
    roebel_obj.topo_comprimento_transposicao_mm = _to_dec(geom.get("topo_comprimento_transposicao_mm"), Decimal("40.00"))
    roebel_obj.topo_n_transposicao = _to_int(geom.get("topo_n_transposicao"))
    if roebel_obj.topo_n_transposicao is None and roebel_obj.topo_num_condutores:
        roebel_obj.topo_n_transposicao = roebel_obj.topo_num_condutores * 2
    roebel_obj.topo_num_espiras = _to_int(geom.get("topo_num_espiras"))
    roebel_obj.topo_condutores_por_espira = _to_int(geom.get("topo_condutores_por_espira"))
    roebel_obj.topo_condutor_id = _to_int(geom.get("topo_condutor"))

    roebel_obj.croqui_j = _to_dec(geom.get("croqui_j"))
    roebel_obj.croqui_k = _to_dec(geom.get("croqui_k"))
    roebel_obj.croqui_l = _to_dec(geom.get("croqui_l"))
    roebel_obj.croqui_ponta = _to_dec(geom.get("croqui_ponta"))
    roebel_obj.passo = str(geom.get("passo") or "").strip()[:30]
    roebel_obj.possui_varios_tamanhos_bobina = _to_bool(geom.get("possui_varios_tamanhos_bobina"))
    roebel_obj.tipo_canal = geom.get("tipo_canal") if geom.get("tipo_canal") in {"cheia", "duplo"} else "duplo"
    roebel_obj.numero_espiras = _to_int(geom.get("numero_espiras"))
    roebel_obj.condutores_por_espira = _to_int(geom.get("condutores_por_espira"))

    roebel_obj.ranhura_a = _to_dec(geom.get("ranhura_a"))
    roebel_obj.ranhura_b = _to_dec(geom.get("ranhura_b"))
    roebel_obj.ranhura_c = _to_dec(geom.get("ranhura_c"))
    roebel_obj.ranhura_d = _to_dec(geom.get("ranhura_d"))
    roebel_obj.tipo_parametro_ranhura = tipo_param
    roebel_obj.folga_ranhura = _to_dec(geom.get("folga_ranhura")) if tipo_param == "folga" else None
    roebel_obj.espessura_isolacao = _to_dec(geom.get("espessura_isolacao")) if tipo_param == "isolacao" else None

    roebel_obj.feixe_largura_mm = _to_dec(geom.get("feixe_largura_mm"))
    roebel_obj.feixe_altura_mm = _to_dec(geom.get("feixe_altura_mm"))


CAMPOS_FERRAMENTAS_ORCAMENTO = {
    "etiquetas_qtd_manual", "cura_cond_pote_plastico_qtd", "cura_cond_barra_roscada_qtd",
    "cura_cond_porca_qtd", "cura_cond_formas_qtd", "cura_cond_observacoes",
    "acab_cond_gabarito_qtd", "acab_cond_lixas_qtd_manual", "conf_cura_cond_gabarito_qtd",
    "conf_cura_iso_gabarito_qtd", "acab_iso_lixa_qtd", "fixacoes_cura_isolacao",
}


def _limpar_ferramentas_fabricacao(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    limpo = {}
    for campo in CAMPOS_FERRAMENTAS_ORCAMENTO - {"fixacoes_cura_isolacao"}:
        valor = raw.get(campo)
        if campo == "cura_cond_observacoes":
            texto = str(valor or "").strip()
            if texto:
                limpo[campo] = texto[:250]
            continue
        if valor in (None, ""):
            continue
        try:
            quantidade = int(str(valor).strip())
        except (TypeError, ValueError):
            raise ValueError(f"Quantidade inv\u00e1lida para {campo}.")
        if quantidade < 0:
            raise ValueError(f"A quantidade de {campo} n\u00e3o pode ser negativa.")
        limpo[campo] = quantidade

    fixacoes = raw.get("fixacoes_cura_isolacao") or []
    if not isinstance(fixacoes, list):
        raise ValueError("As fixa\u00e7\u00f5es da cura da isola\u00e7\u00e3o devem ser uma lista.")
    fixacoes_limpas = []
    for indice, item in enumerate(fixacoes):
        if not isinstance(item, dict):
            raise ValueError("Cada fixa\u00e7\u00e3o deve ser um objeto.")
        tipo = str(item.get("tipo") or "").strip()
        tamanho = str(item.get("tamanho") or "").strip()
        quantidade_raw = item.get("quantidade")
        comprimento_raw = item.get("comprimento_mm")
        if not tipo and not tamanho and quantidade_raw in (None, "") and comprimento_raw in (None, ""):
            continue
        if tipo not in {"barra_roscada", "porca"} or not tamanho:
            raise ValueError("Informe tipo e tamanho/bitola de cada fixa\u00e7\u00e3o.")
        try:
            quantidade = int(str(item.get("quantidade") or "").strip())
        except (TypeError, ValueError):
            raise ValueError("Informe uma quantidade inteira para cada fixa\u00e7\u00e3o.")
        if quantidade <= 0:
            raise ValueError("A quantidade de cada fixa\u00e7\u00e3o deve ser maior que zero.")
        comprimento = _to_dec(comprimento_raw)
        if comprimento_raw not in (None, "") and (comprimento is None or comprimento <= 0):
            raise ValueError("O comprimento da barra roscada deve ser maior que zero.")
        fixacoes_limpas.append({
            "tipo": tipo,
            "tamanho": tamanho[:60],
            "comprimento_mm": str(comprimento) if comprimento is not None else "",
            "quantidade": quantidade,
            "ordem": indice,
        })
    if fixacoes_limpas:
        limpo["fixacoes_cura_isolacao"] = fixacoes_limpas
    return limpo


def _aplicar_dados_materiais(mat_obj: MateriaisOrcamentoRoebel, dg: dict, mats: dict, params: dict, itens_manuais: dict) -> None:
    from .views import CAMPOS_MATERIAIS_ROEBEL

    for campo in CAMPOS_MATERIAIS_ROEBEL:
        setattr(mat_obj, f"{campo}_id", _to_int(mats.get(campo)))

    mat_obj.sobreposicao_iso_principal = _to_dec(params.get("sobreposicao_iso_principal"), Decimal("50.00"))
    mat_obj.sobreposicao_iso_panqueca = _to_dec(params.get("sobreposicao_iso_panqueca"), Decimal("50.00"))
    mat_obj.sobreposicao_semicondutiva = _to_dec(params.get("sobreposicao_semicondutiva"), Decimal("50.00"))
    mat_obj.comprimento_semicondutiva_cabeceira_mm = _to_dec(params.get("comprimento_semicondutiva_cabeceira_mm"), Decimal("200.00"))
    mat_obj.sobreposicao_fibra_vidro = _to_dec(params.get("sobreposicao_fibra_vidro"), Decimal("30.00"))

    mat_obj.sobressalente_bobinas = _to_dec(dg.get("sobressalente_bobinas"), Decimal("0"))
    mat_obj.coeficiente_seguranca_bobinas = _to_dec(dg.get("coeficiente_seguranca_bobinas"), Decimal("1.00"))
    mat_obj.itens_manuais = _limpar_itens_manuais(itens_manuais)


def salvar_orcamento_payload(payload: dict, orcamento: Orcamento | None = None) -> Orcamento:
    dg = payload.get("dados_gerais") or {}
    geom = payload.get("geometria") or {}
    mats = payload.get("materiais") or {}
    params = payload.get("parametros") or {}

    if (
        (dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL) == Orcamento.TipoBobina.BARRA_ROEBEL
        and (dg.get("tipo_bobinado") or "") == Orcamento.TipoBobinado.CAVALETE
    ):
        raise ValueError("Cavalete só está disponível para bobinas multiespiras.")

    escopo_setores = [s for s in (payload.get("escopo_setores") or []) if any(x["id"] == s for x in SETORES_CATALOGO)]
    escopo_itens = list(dict.fromkeys(
        ALIASES_ITENS.get(i, i) for i in (payload.get("escopo_itens") or [])
        if ALIASES_ITENS.get(i, i) in ITENS_POR_ID
    ))

    cliente_id = _to_int(dg.get("cliente"))
    if not cliente_id:
        raise ValueError("Selecione o cliente antes de salvar o or\u00e7amento.")

    maquina_id = _to_int(dg.get("maquina"))
    maquina_vinculada = None
    if maquina_id:
        maquina_vinculada = Maquina.objects.filter(pk=maquina_id).only("id", "cliente_id", "tensao_v").first()
        if maquina_vinculada is None:
            raise ValueError("A m\u00e1quina selecionada n\u00e3o existe.")
        if maquina_vinculada.cliente_id and maquina_vinculada.cliente_id != cliente_id:
            raise ValueError("A m\u00e1quina selecionada pertence a outro cliente.")

    tensao_nominal_v, processo_impregnacao_norm, politica_impregnacao = _resolver_tensao_e_validar_impregnacao(
        dg,
        maquina=maquina_vinculada,
        escopo_itens=escopo_itens,
        orcamento_atual=orcamento,
    )
    iso_no_escopo = (not escopo_itens) or ("isolacao_principal" in escopo_itens)

    mat_existente = getattr(orcamento, "materiais_roebel", None) if orcamento is not None else None
    roebel_existente = getattr(orcamento, "dados_roebel", None) if orcamento is not None else None
    _validar_finalidades_materiais(
        mats,
        mat_atual=mat_existente,
        geom=geom,
        roebel_atual=roebel_existente,
        processo_efetivo=politica_impregnacao.get("processo_efetivo") or None,
        isolacao_principal_no_escopo=iso_no_escopo,
        familia_construtiva=dg.get("tipo_bobina") or "",
    )

    tipo_bobina = dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL
    if tipo_bobina not in (Orcamento.TipoBobina.BARRA_ROEBEL, Orcamento.TipoBobina.MULTIESPIRAS):
        raise ValueError("Tipo de bobina inválido.")

    tipo_planta = dg.get("tipo_planta") or Orcamento.TipoPlanta.USINA
    tipo_bobinado = dg.get("tipo_bobinado") or ""
    if tipo_bobina == Orcamento.TipoBobina.BARRA_ROEBEL and tipo_bobinado == Orcamento.TipoBobinado.CAVALETE:
        raise ValueError("Cavalete só está disponível para bobinas multiespiras.")
    tipo_bobinado_valido = (
        tipo_bobinado
        if (tipo_bobina == "multiespiras" or tipo_bobinado in ("imbricado", "ondulado"))
        else ""
    )
    variacoes_preparadas = None
    if tipo_bobina == Orcamento.TipoBobina.MULTIESPIRAS and _to_bool(geom.get("possui_varios_tamanhos_bobina")):
        quantidade = max(1, _to_int(dg.get("quantidade_barras"), 1) or 1)
        variacoes_preparadas = _validar_variacoes_orcamento(
            geom.get("variacoes_bobinas"), quantidade, tipo_bobinado_valido or "imbricado"
        )

    with transaction.atomic():
        if orcamento is None:
            orcamento = Orcamento()

        orcamento.cliente_id = cliente_id
        orcamento.maquina_id = maquina_id
        orcamento.tensao_nominal_v = tensao_nominal_v
        orcamento.processo_impregnacao = processo_impregnacao_norm
        orcamento.tipo_planta = tipo_planta
        orcamento.usina_id = _to_int(dg.get("usina")) if tipo_planta == Orcamento.TipoPlanta.USINA else None
        orcamento.unidade_fabril = (
            None
            if tipo_planta == Orcamento.TipoPlanta.USINA
            else ((dg.get("unidade_fabril") or "").strip() or None)
        )
        orcamento.tag_equipamento = (dg.get("tag_equipamento") or "").strip() or None
        orcamento.tipo_acionamento = (dg.get("tipo_acionamento") or "").strip() or None
        orcamento.quantidade_barras = max(1, _to_int(dg.get("quantidade_barras"), 1) or 1)
        orcamento.tipo_bobina = tipo_bobina
        orcamento.tipo_bobinado = tipo_bobinado_valido
        tipo_construcao = dg.get("tipo_construcao_roebel") or "simples"
        if tipo_construcao not in ("simples", "dupla"):
            raise ValueError("Construção Roebel inválida.")
        orcamento.tipo_construcao_roebel = tipo_construcao
        orcamento.status = dg.get("status") or Orcamento.Status.ATIVO
        if dg.get("data_validade"):
            orcamento.data_validade = dg.get("data_validade")
        orcamento.observacoes = dg.get("observacoes") or ""
        orcamento.escopo_setores = escopo_setores
        orcamento.escopo_itens = escopo_itens
        orcamento.save()

        roebel_obj, _ = DadosGeometricosRoebel.objects.get_or_create(orcamento=orcamento)
        _aplicar_dados_geometria(roebel_obj, geom)
        roebel_obj.save()
        if variacoes_preparadas is not None:
            _salvar_variacoes_orcamento(roebel_obj, variacoes_preparadas)
            primeira = roebel_obj.variacoes_bobinas.order_by("ordem", "id").first()
            if primeira:
                roebel_obj.passo = primeira.passo
                roebel_obj.croqui_j = primeira.cabeceira_a_mm
                roebel_obj.croqui_k = primeira.parte_reta_mm
                roebel_obj.croqui_l = None if tipo_bobinado_valido == "cavalete" else primeira.cabeceira_b_mm
                roebel_obj.croqui_ponta = primeira.ponta_mm
                roebel_obj.save(update_fields=["passo", "croqui_j", "croqui_k", "croqui_l", "croqui_ponta"])

        mat_obj, _ = MateriaisOrcamentoRoebel.objects.get_or_create(orcamento=orcamento)
        _aplicar_dados_materiais(mat_obj, dg, mats, params, payload.get("itens_manuais") or {})
        mat_obj.ferramentas_fabricacao = _limpar_ferramentas_fabricacao(payload.get("ferramentas_fabricacao"))
        mat_obj.save()

    return orcamento


def _resolver_fk_em_memoria(model_cls, pk: int | None):
    if not pk:
        return None
    return (
        model_cls.objects.filter(pk=pk)
        .prefetch_related("precos_fornecedores__fornecedor", "precos_fornecedores__unidade_preco")
        .first()
    )


def _serializar_valores_json(valores: dict) -> dict:
    def _limpar_linha(linha: dict) -> dict:
        return {
            "item_id": linha.get("item_id", ""),
            "setor_id": linha.get("setor_id", ""),
            "setor_nome": linha.get("setor_nome", ""),
            "etapa": linha.get("etapa", ""),
            "codigo": linha.get("codigo", "—"),
            "nome": linha.get("nome", ""),
            "fornecedor": linha.get("fornecedor", "—"),
            "detalhe": linha.get("detalhe", ""),
            "qtd_calc_fmt": linha.get("qtd_calc_fmt", "—"),
            "qtd_rec_fmt": linha.get("qtd_rec_fmt", "—"),
            "preco_unitario_fmt": linha.get("preco_unitario_fmt", "—"),
            "subtotal_calc_fmt": linha.get("subtotal_calc_fmt", "—"),
            "subtotal_rec_fmt": linha.get("subtotal_rec_fmt", "—"),
            "sem_preco": bool(linha.get("sem_preco")),
            "contabilizado": bool(linha.get("contabilizado")),
            "pendente_tecnico": bool(linha.get("pendente_tecnico")),
            "situacao_tecnica": linha.get("situacao_tecnica", ""),
            "grupo_processo": linha.get("grupo_processo", "bobinagem"),
            "etapa_fabricacao": linha.get("etapa_fabricacao"),
            "etapa_nome": linha.get("etapa_nome"),
        }

    return {
        "total_itens": valores.get("total_itens", 0),
        "qtd_precificados": valores.get("qtd_precificados", 0),
        "qtd_sem_preco": valores.get("qtd_sem_preco", 0),
        "qtd_pendentes_tecnicos": valores.get("qtd_pendentes_tecnicos", 0),
        "subtotal_parcial": bool(valores.get("subtotal_parcial")),
        "tem_sem_preco": bool(valores.get("tem_sem_preco")),
        "total_calculado_fmt": valores.get("total_calculado_fmt", "—"),
        "total_recomendado_fmt": valores.get("total_recomendado_fmt", "—"),
        "custo_por_barra_fmt": valores.get("custo_por_barra_fmt", "—"),
        "quantidade_barras": valores.get("quantidade_barras", 0),
        "setores_resumo": [
            {
                "id": s["id"],
                "nome": s["nome"],
                "subtotal_calc_fmt": s["subtotal_calc_fmt"],
                "subtotal_rec_fmt": s["subtotal_rec_fmt"],
                "itens_quantificados": [_limpar_linha(i) for i in s["itens_quantificados"]],
                "itens_complementares": [_limpar_linha(i) for i in s["itens_complementares"]],
            }
            for s in valores.get("setores_resumo", [])
        ],
    }


def _serializar_resumo_tecnico(calculos: dict, escopo_set: set[str], mat=None) -> list[dict]:
    if not calculos or calculos.get("status") != "ok":
        return []
    cons = calculos.get("consolidado") or {}
    base = calculos.get("fundo") or calculos.get("topo")
    cards = []

    def add_card(item_id: str, setor_id: str, titulo: str, valor_principal: str, detalhes: list[str]):
        if escopo_set and item_id not in escopo_set:
            return
        cards.append({
            "item_id": item_id,
            "setor_id": setor_id,
            "titulo": titulo,
            "valor_principal": valor_principal,
            "detalhes": detalhes,
            "grupo_processo": ITENS_POR_ID.get(item_id, {}).get("grupo_processo", "bobinagem"),
            "etapa_fabricacao": ITENS_POR_ID.get(item_id, {}).get("etapa_fabricacao"),
            "etapa_nome": ITENS_POR_ID.get(item_id, {}).get("etapa_nome"),
        })

    if base and getattr(base, "resultado_cobre", {}).get("calculavel"):
        if any(k in escopo_set for k in ("condutor_fundo", "condutor_topo", "condutor_multiespira")) or not escopo_set:
            cards.append({
                "item_id": "condutor",
                "setor_id": "condutor",
                "titulo": "Massa de Cobre (Condutor)",
                "valor_principal": f"{fmt_num_br(cons.get('peso_cobre_total_margem_kg'))} kg",
                "detalhes": [
                    f"Líquido: {fmt_num_br(cons.get('peso_cobre_total_kg'))} kg",
                    f"Com margem: {fmt_num_br(cons.get('peso_cobre_total_margem_kg'))} kg",
                ],
            })

    def _card_isolacao_linear_ou_kg(
        item_id: str,
        setor_id: str,
        titulo: str,
        prefixo: str,
        rolos_key: str,
        detalhes_extras: list[str] | None = None,
    ):
        extras = list(detalhes_extras or [])
        if cons.get(f"{prefixo}_unidade_principal") == "kg" and cons.get(f"{prefixo}_kg_margem") is not None:
            m_kg = cons.get(f"{prefixo}_metros_por_kg")
            base_txt = (
                f"Base linear: {fmt_num_br(cons.get(f'{prefixo}_metros_margem'))} m "
                f"(÷ {fmt_num_br(m_kg)} m/kg)"
                if m_kg
                else f"Base linear: {fmt_num_br(cons.get(f'{prefixo}_metros_margem'))} m"
            )
            add_card(
                item_id,
                setor_id,
                titulo,
                f"{fmt_num_br(cons.get(f'{prefixo}_kg_margem'))} kg",
                [
                    f"Líquido: {fmt_num_br(cons.get(f'{prefixo}_kg_total'))} kg",
                    base_txt,
                    *extras,
                ],
            )
        else:
            add_card(
                item_id,
                setor_id,
                titulo,
                f"{fmt_num_br(cons.get(f'{prefixo}_metros_margem'))} m",
                [
                    f"Líquido: {fmt_num_br(cons.get(f'{prefixo}_metros_total'))} m",
                    f"Rolos est.: {cons.get(rolos_key, 0) or 0} rl",
                    *extras,
                ],
            )

    res_iso_principal = getattr(base, "resultado_iso_principal", {}) if base else {}
    if res_iso_principal.get("calculavel"):
        detalhes_iso_extra = []
        proc_lbl = cons.get("iso_principal_processo_label") or res_iso_principal.get("processo_impregnacao_label")
        comp_txt = cons.get("iso_principal_compactacao_texto") or res_iso_principal.get("compactacao_texto")
        if proc_lbl:
            detalhes_iso_extra.append(
                f"Processo: {proc_lbl}" + (f" • Compactação: {comp_txt}" if comp_txt else "")
            )
        n_camadas_iso = res_iso_principal.get("n_camadas") or res_iso_principal.get("camadas")
        if n_camadas_iso:
            parede_est = res_iso_principal.get("espessura_final_estimada_mm")
            detalhes_iso_extra.append(
                f"Camadas: {n_camadas_iso}"
                + (f" • Parede final est.: {fmt_num_br(parede_est)} mm" if parede_est is not None else "")
            )
        if cons.get("iso_principal_provisorio") or res_iso_principal.get("provisorio"):
            detalhes_iso_extra.append("Cálculo provisório (processo de impregnação pendente).")
        _card_isolacao_linear_ou_kg(
            "isolacao_principal",
            "isolacao",
            "Isolação Principal",
            "iso_principal",
            "iso_principal_rolos_total",
            detalhes_extras=detalhes_iso_extra,
        )
    elif res_iso_principal.get("motivo_indisponivel") and (mat and getattr(mat, "isolacao_principal", None)):
        add_card(
            "isolacao_principal",
            "isolacao",
            "Isolação Principal",
            "Indisponível",
            [str(res_iso_principal["motivo_indisponivel"])],
        )

    if base and getattr(base, "resultado_iso_panqueca", {}).get("calculavel"):
        _card_isolacao_linear_ou_kg(
            "isolacao_panqueca",
            "isolacao",
            "Isolacao da Panqueca (etapa preliminar)",
            "iso_panqueca",
            "iso_panqueca_rolos_total",
        )

    if calculos.get("is_multiespira"):
        if base and getattr(base, "resultado_iso_espiras", {}).get("calculavel"):
            _card_isolacao_linear_ou_kg(
                "isolacao_condutores",
                "isolacao",
                "Isolação entre espiras",
                "iso_espiras",
                "iso_espiras_rolos_total",
            )
    else:
        cons_iso = cons.get("iso_transposicao") or {}
        if cons_iso.get("calculavel"):
            usa_kg_transp = (
                cons_iso.get("unidade_principal") == "kg"
                and cons_iso.get("kg_total_margem") is not None
            )
            if usa_kg_transp:
                detalhes_transp = [
                    f"Calculado: {fmt_num_br(cons_iso.get('kg_total'))} kg",
                ]
                m_kg_t = cons_iso.get("metros_por_kg")
                m_rec_t = formatar_metros_transposicao(cons_iso.get("metros_total_margem"))
                detalhes_transp.append(
                    f"Base linear: {m_rec_t} m (÷ {fmt_num_br(m_kg_t)} m/kg)"
                    if m_kg_t
                    else f"Base linear: {m_rec_t} m"
                )
                materiais_transp = cons_iso.get("materiais") or []
                if len(materiais_transp) > 1:
                    for mat_item in materiais_transp:
                        nome_m = mat_item.get("material_nome") or "Material"
                        detalhes_transp.append(
                            f"{nome_m}: {fmt_num_br(mat_item.get('kg_total_margem'))} kg "
                            f"({formatar_metros_transposicao(mat_item.get('metros_total_margem'))} m)"
                        )
                if cons_iso.get("parcial") and cons_iso.get("lados_pendentes"):
                    lados_txt = ", ".join(p["lado"] for p in cons_iso["lados_pendentes"])
                    detalhes_transp.append(f"Resultado parcial — lado(s) pendente(s): {lados_txt}")
                add_card(
                    "isolacao_condutores",
                    "isolacao",
                    "Isolação da transposição",
                    f"{fmt_num_br(cons_iso.get('kg_total_margem'))} kg",
                    detalhes_transp,
                )
            else:
                detalhes_transp = [
                    f"Calculado: {formatar_metros_transposicao(cons_iso.get('metros_total'))} m",
                ]
                materiais_transp = cons_iso.get("materiais") or []
                if len(materiais_transp) > 1:
                    for mat_item in materiais_transp:
                        nome_m = mat_item.get("material_nome") or "Material"
                        m_m = formatar_metros_transposicao(mat_item.get("metros_total_margem"))
                        if mat_item.get("unidade_principal") == "kg" and mat_item.get("kg_total_margem") is not None:
                            detalhes_transp.append(
                                f"{nome_m}: {fmt_num_br(mat_item.get('kg_total_margem'))} kg ({m_m} m)"
                            )
                        elif mat_item.get("rolos_disponiveis") and mat_item.get("rolos_equivalentes_margem") is not None:
                            r_m = mat_item["rolos_equivalentes_margem"]
                            detalhes_transp.append(
                                f"{nome_m}: {m_m} m ({formatar_rolos_transposicao(r_m)} {rotulo_rolo_exibicao(r_m)} eq.)"
                            )
                        else:
                            detalhes_transp.append(
                                f"{nome_m}: {m_m} m (comprimento do rolo não cadastrado)"
                            )
                elif cons_iso.get("rolos_disponiveis") and cons_iso.get("rolos_equivalentes_margem") is not None:
                    r_calc = cons_iso.get("rolos_equivalentes")
                    r_rec = cons_iso.get("rolos_equivalentes_margem")
                    if r_calc is not None and r_calc != r_rec:
                        detalhes_transp.append(
                            f"Rolos equivalentes: {formatar_rolos_transposicao(r_rec)} {rotulo_rolo_exibicao(r_rec)} "
                            f"(calc.: {formatar_rolos_transposicao(r_calc)})"
                        )
                    else:
                        detalhes_transp.append(
                            f"Rolos equivalentes: {formatar_rolos_transposicao(r_rec)} {rotulo_rolo_exibicao(r_rec)}"
                        )
                else:
                    detalhes_transp.append(
                        cons_iso.get("aviso")
                        or "Cadastre o comprimento do rolo (m) para calcular os rolos equivalentes."
                    )
                if cons_iso.get("parcial") and cons_iso.get("lados_pendentes"):
                    lados_txt = ", ".join(p["lado"] for p in cons_iso["lados_pendentes"])
                    detalhes_transp.append(f"Resultado parcial — lado(s) pendente(s): {lados_txt}")

                add_card(
                    "isolacao_condutores",
                    "isolacao",
                    "Isolação da transposição",
                    f"{formatar_metros_transposicao(cons_iso.get('metros_total_margem'))} m",
                    detalhes_transp,
                )

        cons_col = cons.get("iso_entre_colunas") or {}
        if cons_col.get("materiais") or (mat and getattr(mat, "isolacao_entre_colunas", None)):
            if cons_col.get("calculavel"):
                detalhes_col = [
                    f"Calculado: {formatar_metros_transposicao(cons_col.get('metros_total'))} m",
                ]
                cortes_col = cons_col.get("cortes") or []
                materiais_col = cons_col.get("materiais") or []
                if len(materiais_col) > 1:
                    for mat_item in materiais_col:
                        nome_m = mat_item.get("material_nome") or "Material"
                        if mat_item.get("calculavel"):
                            detalhes_col.append(
                                f"{nome_m}: {formatar_metros_transposicao(mat_item.get('metros_total_margem'))} m"
                            )
                        else:
                            detalhes_col.append(f"{nome_m}: indisponível")
                elif len(cortes_col) == 1:
                    c0 = cortes_col[0]
                    detalhes_col.append(
                        f"Corte: {int(c0.get('tiras_por_comprimento') or 0)} tiras/comp. • "
                        f"{int(cons_col.get('comprimentos_de_corte_margem') or 0)} compr. (+5% transversal)"
                    )
                elif len(cortes_col) > 1:
                    detalhes_col.append(
                        f"{len(cortes_col)} cortes independentes • "
                        f"{int(cons_col.get('comprimentos_de_corte_margem') or 0)} compr. (+5% transversal)"
                    )
                if cons_col.get("parcial") and cons_col.get("lados_pendentes"):
                    lados_txt = ", ".join(p["lado"] for p in cons_col["lados_pendentes"])
                    detalhes_col.append(f"Resultado parcial — lado(s) pendente(s): {lados_txt}")
                detalhes_col.append(
                    "Estimativa técnica em metros; custo comercial segue quantidade manual do orçamento."
                )
                add_card(
                    "isolacao_entre_colunas",
                    "isolacao",
                    "Isolação entre colunas",
                    f"{formatar_metros_transposicao(cons_col.get('metros_total_margem'))} m",
                    detalhes_col,
                )
            else:
                motivo_col = (
                    cons_col.get("motivo_indisponivel")
                    or "Informe altura do feixe (ou condutor), comprimentos da barra e largura útil do rolo para calcular."
                )
                add_card(
                    "isolacao_entre_colunas",
                    "isolacao",
                    "Isolação entre colunas",
                    "Indisponível",
                    [
                        motivo_col,
                        "O custo comercial no orçamento continua usando a quantidade manual informada.",
                    ],
                )

    if base and getattr(base, "resultado_fita_condutiva", {}).get("calculavel"):
        add_card(
            "fita_condutiva",
            "condutivo_semicondutivo",
            "Fita Condutiva",
            f"{fmt_num_br(cons.get('fita_condutiva_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('fita_condutiva_metros_total'))} m",
                f"Rolos est.: {cons.get('fita_condutiva_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_fita_semicondutiva", {}).get("calculavel"):
        add_card(
            "fita_semicondutiva",
            "condutivo_semicondutivo",
            "Fita Semicondutiva",
            f"{fmt_num_br(cons.get('semicondutiva_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('semicondutiva_metros_total'))} m",
                f"Rolos est.: {cons.get('semicondutiva_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_verniz_condutivo", {}).get("calculavel"):
        add_card(
            "verniz_condutivo",
            "condutivo_semicondutivo",
            "Verniz Condutivo",
            f"{fmt_num_br(cons.get('verniz_condutivo_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('verniz_condutivo_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_fita_fibra_vidro", {}).get("calculavel"):
        item_acab = "cadarco_fibra_vidro" if ("cadarco_fibra_vidro" in escopo_set or not escopo_set) else "fita_acabamento"
        add_card(
            item_acab,
            "acabamento_processo",
            "Cadarço / Fita de Acabamento",
            f"{fmt_num_br(cons.get('fibra_vidro_metros_margem'))} m",
            [
                f"Líquido: {fmt_num_br(cons.get('fibra_vidro_metros_total'))} m",
                f"Rolos est.: {cons.get('fibra_vidro_rolos_total', 0)} rl",
            ],
        )

    if base and getattr(base, "resultado_armalon", {}).get("calculavel"):
        unidade_rendimento = "bobinas/rolo" if calculos.get("is_multiespira") else "barras/rolo"
        detalhes_extras_armalon = []
        rendimento = cons.get("armalon_pecas_por_rolo")
        if rendimento:
            detalhes_extras_armalon.append(f"Rendimento: {rendimento} {unidade_rendimento}")

        resultados_armalon = []
        for nome_lado, lado in (("Fundo", calculos.get("fundo")), ("Topo", calculos.get("topo"))):
            resultado_lado = (getattr(lado, "resultado_armalon", None) or {}) if lado else {}
            if resultado_lado.get("calculavel"):
                dimensoes_tira = (
                    resultado_lado.get("largura_tira_mm"),
                    resultado_lado.get("altura_tira_mm"),
                    resultado_lado.get("comprimento_tira_mm"),
                )
                resultados_armalon.append((nome_lado, dimensoes_tira))
        dimensoes_distintas = {valores for _, valores in resultados_armalon}
        if len(dimensoes_distintas) == 1:
            largura_tira, altura_tira, comprimento_tira = next(iter(dimensoes_distintas))
            detalhes_extras_armalon.append(
                "Tira: "
                f"{fmt_num_br(largura_tira)} \u00d7 {fmt_num_br(altura_tira)} \u00d7 "
                f"{fmt_num_br(comprimento_tira)} mm"
            )
        else:
            for nome_lado, (largura_tira, altura_tira, comprimento_tira) in resultados_armalon:
                detalhes_extras_armalon.append(
                    f"{nome_lado}: tira {fmt_num_br(largura_tira)} \u00d7 "
                    f"{fmt_num_br(altura_tira)} \u00d7 {fmt_num_br(comprimento_tira)} mm"
                )

        _card_isolacao_linear_ou_kg(
            "isolacao_antiaderente",
            "acabamento_processo",
            "Isola\u00e7\u00e3o Antiaderente",
            "armalon",
            "armalon_rolos_margem",
            detalhes_extras=detalhes_extras_armalon,
        )

    if base and getattr(base, "resultado_termoretratil", {}).get("calculavel"):
        add_card(
            "termorretratil",
            "acabamento_processo",
            "Tubo Termorretrátil",
            f"{fmt_num_br(cons.get('termoretratil_metros_margem'))} m",
            [f"Líquido: {fmt_num_br(cons.get('termoretratil_metros_total'))} m"],
        )

    if base and getattr(base, "resultado_resina_consolidacao", {}).get("calculavel"):
        add_card(
            "consolidacao_condutores",
            "quimicos",
            "Consolidação de Condutores",
            f"{fmt_num_br(cons.get('resina_consolidacao_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('resina_consolidacao_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_protecao_forma_sem_adesivo", {}).get("calculavel"):
        _card_isolacao_linear_ou_kg(
            "protecao_forma_sem_adesivo",
            "acabamento_processo",
            "Armalon sem adesivo (prote\u00e7\u00e3o de forma)",
            "protecao_forma_sem_adesivo",
            "protecao_forma_sem_adesivo_rolos_margem",
        )

    res_cy = getattr(base, "resultado_resina_cy", {}) if base else {}
    if res_cy.get("calculavel") and not res_cy.get("omitido_por_processo"):
        add_card(
            "resina_impregnacao",
            "quimicos",
            "Resina de Impregnação",
            f"{fmt_num_br(cons.get('resina_cy_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('resina_cy_kg_total'))} kg"],
        )
    elif res_cy.get("quantidade_pendente") and mat and getattr(mat, "resina_impregnacao", None):
        add_card(
            "resina_impregnacao",
            "quimicos",
            "Resina de Impregnação",
            "Quantitativo pendente",
            [str(res_cy.get("motivo_indisponivel") or "Dosagem para VPI / Impregnação manual pendente de definição.")],
        )

    if base and getattr(base, "resultado_resina_f", {}).get("calculavel"):
        add_card(
            "resina_acabamento",
            "quimicos",
            "Resina de acabamento",
            f"{fmt_num_br(cons.get('resina_f_kg_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('resina_f_kg_total'))} kg"],
        )

    if base and getattr(base, "resultado_tinta", {}).get("calculavel"):
        componentes_tinta = cons.get("tinta_componentes") or []
        detalhe_componentes = [
            f"{item.get('nome')}: {fmt_num_br(item.get('kg_total'))} kg"
            for item in componentes_tinta if item.get("nome")
        ]
        add_card(
            "tinta_acabamento", "quimicos", "Tinta",
            f"{fmt_num_br(cons.get('tinta_kg_margem'))} kg",
            [f"L\u00edquido: {fmt_num_br(cons.get('tinta_kg_total'))} kg", *detalhe_componentes],
        )

    if base and getattr(base, "resultado_massa_condutiva", {}).get("calculavel"):
        add_card(
            "massa_condutiva",
            "condutivo_semicondutivo",
            "Massa Condutiva",
            f"{fmt_num_br(cons.get('massa_condutiva_total_margem'))} kg",
            [f"Líquido: {fmt_num_br(cons.get('massa_condutiva_total_kg'))} kg"],
        )

    if base and getattr(base, "resultado_silfoscoper", {}).get("calculavel"):
        add_card(
            "material_solda",
            "solda_acessorios",
            "Vareta de Solda / Brasagem",
            f"{cons.get('silfoscoper_varetas_margem', 0)} varetas",
            [f"Massa est.: {fmt_num_br(cons.get('silfoscoper_kg_margem'))} kg"],
        )

    if mat and getattr(mat, "lamina_solda", None):
        add_card("lamina_solda", "solda_acessorios", "L\u00e2mina Silfoscoper", "Quantidade manual", [getattr(mat.lamina_solda, "nome", str(mat.lamina_solda))])

    insumos_corte = calculos.get("insumos_corte_condutores") or {}
    if isinstance(insumos_corte, dict):
        fita_crepe = insumos_corte.get("fita_crepe")
        if isinstance(fita_crepe, dict) and ("fita_crepe" in escopo_set or not escopo_set):
            if fita_crepe.get("calculavel") and fita_crepe.get("quantidade") is not None:
                qtd_rolos = int(fita_crepe["quantidade"])
                base_plur = "bobinas" if fita_crepe.get("base_tipo") == "bobinas" else "barras"
                add_card(
                    "fita_crepe",
                    "ferramentas_fabricacao",
                    "Fita crepe",
                    f"{qtd_rolos} {'rolo' if qtd_rolos == 1 else 'rolos'}",
                    [
                        f"Base: {int(fita_crepe.get('quantidade_pecas') or 0)} {base_plur} "
                        f"({int(fita_crepe.get('capacidade') or 0)} {base_plur}/rolo)"
                    ],
                )
            elif fita_crepe.get("motivo_indisponivel"):
                add_card("fita_crepe", "ferramentas_fabricacao", "Fita crepe", "Indisponível", [str(fita_crepe["motivo_indisponivel"])])

        escova_rot = insumos_corte.get("escova_rotativa")
        if (
            not calculos.get("is_multiespira")
            and isinstance(escova_rot, dict)
            and ("escova_rotativa" in escopo_set or not escopo_set)
        ):
            if escova_rot.get("calculavel") and escova_rot.get("quantidade") is not None:
                qtd_un = int(escova_rot["quantidade"])
                un_por_par = int(escova_rot.get("unidades_por_par") or 2)
                pares = int(escova_rot.get("pares") if escova_rot.get("pares") is not None else (qtd_un // un_por_par))
                add_card(
                    "escova_rotativa",
                    "ferramentas_fabricacao",
                    "Escova rotativa",
                    f"{qtd_un} un.",
                    [
                        f"Total: {int(escova_rot.get('total_condutores') or 0)} condutores "
                        f"({pares} {'par' if pares == 1 else 'pares'} × {un_por_par} un./par; "
                        f"{int(escova_rot.get('capacidade') or 300)} condutores/par)"
                    ],
                )
            elif escova_rot.get("motivo_indisponivel"):
                add_card("escova_rotativa", "ferramentas_fabricacao", "Escova rotativa", "Indisponível", [str(escova_rot["motivo_indisponivel"])])

    ferramentas = getattr(mat, "ferramentas_fabricacao", None) or {} if mat else {}
    qtd_pecas = int(calculos.get("quantidade_barras_considerada") or getattr(orcamento, "quantidade_barras", 0) or 0)
    if "ferr_etiquetas" in escopo_set or not escopo_set:
        manual_etiq = ferramentas.get("etiquetas_qtd_manual")
        qtd_etiq = int(manual_etiq) if manual_etiq not in (None, "") else qtd_pecas
        add_card(
            "ferr_etiquetas", "ferramentas_fabricacao", "Etiquetas",
            f"{qtd_etiq} un.",
            [f"Autom\u00e1tico: {qtd_pecas} un."],
        )
    if not calculos.get("is_multiespira") and ("ferr_cura_condutores" in escopo_set or not escopo_set):
        from maquinas.prontuario.fabricacao import calcular_fixacoes_cura_condutores_roebel

        fix_roebel = calcular_fixacoes_cura_condutores_roebel(qtd_pecas)
        manual_br = ferramentas.get("cura_cond_barra_roscada_qtd")
        manual_porca = ferramentas.get("cura_cond_porca_qtd")
        qtd_br = int(manual_br) if manual_br not in (None, "") else fix_roebel["barra_roscada_1"]
        qtd_porca = int(manual_porca) if manual_porca not in (None, "") else fix_roebel["porca_1"]
        add_card(
            "ferr_cura_condutores", "ferramentas_fabricacao", 'Barra roscada 1" (cura dos condutores)',
            f"{qtd_br} un.",
            [f'Autom\u00e1tico: {fix_roebel["barra_roscada_1"]} un. ({fix_roebel["lotes"]} lote(s) de 50 barras)'],
        )
        add_card(
            "ferr_cura_condutores", "ferramentas_fabricacao", 'Porca 1" (cura dos condutores)',
            f"{qtd_porca} un.",
            [f'Autom\u00e1tico: {fix_roebel["porca_1"]} un. ({fix_roebel["lotes"]} lote(s) de 50 barras)'],
        )
    if "ferr_acab_condutores" in escopo_set or not escopo_set:
        lixas_auto = qtd_pecas * (2 if calculos.get("is_multiespira") else 1)
        manual_lixas = ferramentas.get("acab_cond_lixas_qtd_manual")
        qtd_lixas = int(manual_lixas) if manual_lixas not in (None, "") else lixas_auto
        add_card(
            "ferr_acab_condutores", "ferramentas_fabricacao", "Lixas p\u00f3s-cura de condutores",
            f"{qtd_lixas} un.",
            [f"Autom\u00e1tico: {lixas_auto} un."],
        )

    return cards


def simular_orcamento_payload(payload: dict) -> dict:
    """
    Executa CompiladorCalculos + calcular_valores_orcamento em memória (sem gravar no banco)
    para atualizar a etapa final de Resultados Técnicos & Valores em tempo real.
    """
    dg = payload.get("dados_gerais") or {}
    geom = payload.get("geometria") or {}
    mats = payload.get("materiais") or {}
    params = payload.get("parametros") or {}

    if (
        (dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL) == Orcamento.TipoBobina.BARRA_ROEBEL
        and (dg.get("tipo_bobinado") or "") == Orcamento.TipoBobinado.CAVALETE
    ):
        raise ValueError("Cavalete só está disponível para bobinas multiespiras.")

    orc_id_sim = _to_int(payload.get("id"))
    orc_existente = (
        Orcamento.objects.select_related("materiais_roebel", "dados_roebel")
        .filter(pk=orc_id_sim)
        .first()
        if orc_id_sim
        else None
    )
    escopo_setores = [s for s in (payload.get("escopo_setores") or []) if any(x["id"] == s for x in SETORES_CATALOGO)]
    escopo_itens = list(dict.fromkeys(
        ALIASES_ITENS.get(i, i) for i in (payload.get("escopo_itens") or [])
        if ALIASES_ITENS.get(i, i) in ITENS_POR_ID
    ))

    maquina_id = _to_int(dg.get("maquina"))
    maquina = None
    if maquina_id:
        maquina = Maquina.objects.select_related("dados_geometricos", "dados_perifericos").filter(pk=maquina_id).first()
        if maquina is None:
            raise ValueError("A m\u00e1quina selecionada n\u00e3o existe.")
        cliente_id = _to_int(dg.get("cliente"))
        if cliente_id and maquina.cliente_id and maquina.cliente_id != cliente_id:
            raise ValueError("A m\u00e1quina selecionada pertence a outro cliente.")

    tensao_nominal_v, processo_impregnacao_norm, politica_impregnacao = _resolver_tensao_e_validar_impregnacao(
        dg,
        maquina=maquina,
        escopo_itens=escopo_itens,
        orcamento_atual=orc_existente,
    )
    iso_no_escopo = (not escopo_itens) or ("isolacao_principal" in escopo_itens)
    _validar_finalidades_materiais(
        mats,
        mat_atual=getattr(orc_existente, "materiais_roebel", None) if orc_existente else None,
        geom=geom,
        roebel_atual=getattr(orc_existente, "dados_roebel", None) if orc_existente else None,
        processo_efetivo=politica_impregnacao.get("processo_efetivo") or None,
        isolacao_principal_no_escopo=iso_no_escopo,
        familia_construtiva=dg.get("tipo_bobina") or "",
    )

    orc = Orcamento(
        maquina=maquina,
        tensao_nominal_v=tensao_nominal_v,
        processo_impregnacao=processo_impregnacao_norm,
        quantidade_barras=max(1, _to_int(dg.get("quantidade_barras"), 1) or 1),
        tipo_bobina=dg.get("tipo_bobina") or Orcamento.TipoBobina.BARRA_ROEBEL,
        tipo_bobinado=dg.get("tipo_bobinado") or "",
        tipo_construcao_roebel=dg.get("tipo_construcao_roebel") or "simples",
        escopo_setores=escopo_setores,
        escopo_itens=escopo_itens,
    )

    roebel = DadosGeometricosRoebel(orcamento=orc)
    _aplicar_dados_geometria(roebel, geom)
    variacoes_simulacao = None
    if roebel.possui_varios_tamanhos_bobina and orc.tipo_bobina == Orcamento.TipoBobina.MULTIESPIRAS:
        variacoes_simulacao = _validar_variacoes_orcamento(
            geom.get("variacoes_bobinas"), orc.quantidade_barras, orc.tipo_bobinado or "imbricado"
        )
    roebel.fundo_condutor = _resolver_fk_em_memoria(Condutor, roebel.fundo_condutor_id)
    roebel.topo_condutor = _resolver_fk_em_memoria(Condutor, roebel.topo_condutor_id)

    mat = MateriaisOrcamentoRoebel(orcamento=orc)
    _aplicar_dados_materiais(mat, dg, mats, params, payload.get("itens_manuais") or {})
    mat.ferramentas_fabricacao = _limpar_ferramentas_fabricacao(payload.get("ferramentas_fabricacao"))

    # Resolve FKs selecionadas em memória para cálculo e custos
    modelo_por_campo = {
        "isolacao_panqueca": Isolacao,
        "isolacao_condutores": Isolacao,
        "isolacao_entre_colunas": Isolacao,
        "isolacao_principal": Isolacao,
        "isolacao_antiaderente": Isolacao,
        "consolidacao_condutores": ResinaVerniz,
        "resina_impregnacao": ResinaVerniz,
        "resina_acabamento": ResinaVerniz,
        "massa_enchimento": ResinaVerniz,
        "massa_condutiva": ResinaVerniz,
        "verniz_condutivo": ResinaVerniz,
        "verniz_semicondutivo": ResinaVerniz,
        "fita_condutiva": Fita,
        "fita_semicondutiva": Fita,
        "fita_sacrificio": Fita,
        "cadarco_fibra_vidro": Fita,
        "fita_acabamento": Fita,
        "termorretratil": Termorretratil,
        "material_solda": MaterialSolda,
        "sensor": SensorTemperatura,
        "pavio_central": Material,
        "aros_amarracao": Material,
        "calcos_radiais": Material,
        "calcos_tangenciais": Material,
        "conexoes": Material,
        "barramentos_ligacao": Material,
        "cunhagem": Material,
        "protecao_forma_sem_adesivo": Isolacao,
        "tinta_acabamento": ResinaVerniz,
        "lamina_solda": MaterialSolda,
    }
    for campo, model_cls in modelo_por_campo.items():
        fk_id = getattr(mat, f"{campo}_id", None)
        if fk_id:
            setattr(mat, campo, _resolver_fk_em_memoria(model_cls, fk_id))

    # Vincula no cache de relação OneToOne em memória (sem tocar o banco)
    orc.dados_roebel = roebel
    orc.materiais_roebel = mat

    overrides_calculo = {"variacoes_bobinas": variacoes_simulacao} if variacoes_simulacao is not None else None
    calculos = CompiladorCalculosOrcamento(
        orc,
        overrides=overrides_calculo,
        escopo_itens=escopo_itens if escopo_itens else None,
    ).executar()
    if maquina is not None:
        from calculos.calculos.visualizacao_bobinagem import anexar_enchimento_ranhura
        geometria_maquina = DadosGeometricosMaquina.objects.filter(maquina=maquina).first()
        perifericos_maquina = DadosPerifericos.objects.filter(maquina=maquina).first()
        calculos["visualizacao"] = anexar_enchimento_ranhura(
            calculos.get("visualizacao"),
            geometria_maquina,
            perifericos_maquina,
        )
    valores = calcular_valores_orcamento(orc, calculos)

    return {
        "status": (calculos or {}).get("status", "incompleto"),
        "tipo": (calculos or {}).get("tipo", ""),
        "mensagem": (calculos or {}).get("mensagem", ""),
        "quantidade_barras_considerada": (calculos or {}).get("quantidade_barras_considerada", orc.quantidade_barras),
        "impregnacao": (calculos or {}).get("impregnacao"),
        "pendencias": (calculos or {}).get("pendencias", []),
        "visualizacao": (calculos or {}).get("visualizacao"),
        "cards_tecnicos": _serializar_resumo_tecnico(calculos, set(escopo_itens), mat),
        "financeiro": _serializar_valores_json(valores),
    }
