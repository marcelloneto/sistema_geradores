"""
Comando de carga controlada para classificar `tipo_fita_isolante` nos materiais comerciais
revisados individualmente.

- Execução padrão (sem argumentos): prévia somente leitura (não grava nada no banco).
- `--aplicar`: executa em transação com `select_for_update()`, revalidando código exato,
  modelo concreto, nome esperado e ausência de valor anterior antes de gravar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from materiais.models import Isolacao, Material, TipoFitaIsolante


@dataclass(frozen=True)
class RegistroClassificacaoFita:
    codigo_exato: str
    modelo: type[Material]
    nome_esperado: str
    valor_proposto: str
    fonte: str


# Lista revisada individualmente conforme plano técnico
CARGA_CLASSIFICACAO_FITAS_ISOLANTES: tuple[RegistroClassificacaoFita, ...] = (
    RegistroClassificacaoFita(
        codigo_exato="412",
        modelo=Isolacao,
        nome_esperado="DMI 1265 G",
        valor_proposto=TipoFitaIsolante.PREPREG,
        fonte="Confirmação técnica individual para o registro 412 (DMI 1265 G).",
    ),
    RegistroClassificacaoFita(
        codigo_exato="ISO-KR-004",
        modelo=Isolacao,
        nome_esperado="DMI 1265 M",
        valor_proposto=TipoFitaIsolante.PREPREG,
        fonte="Descrição cadastrada indica prepreg (ISO-KR-004 — DMI 1265 M).",
    ),
    RegistroClassificacaoFita(
        codigo_exato="2816",
        modelo=Isolacao,
        nome_esperado="Sisatherm 253.04-12",
        valor_proposto=TipoFitaIsolante.PREPREG,
        fonte="Descrição cadastrada indica prepreg (2816 — Sisatherm 253.04-12).",
    ),
    RegistroClassificacaoFita(
        codigo_exato="ISO-VR-003",
        modelo=Isolacao,
        nome_esperado="Sisatherm 253.03-16",
        valor_proposto=TipoFitaIsolante.PREPREG,
        fonte="Descrição cadastrada indica prepreg (ISO-VR-003 — Sisatherm 253.03-16).",
    ),
)

# Registros explicitamente mantidos sem classificação até confirmação por ficha técnica individual
CODIGOS_PENDENTES_REVISAO_INDIVIDUAL: tuple[str, ...] = (
    "409",
    "410",
    "18551",
    "1126",
    "1231",
)


def _normalizar_nome_comparacao(nome: str | None) -> str:
    return " ".join((nome or "").strip().split()).casefold()


def _avaliar_registro(item: RegistroClassificacaoFita, *, bloquear: bool) -> tuple[dict[str, Any], Material | None]:
    qs_modelo = item.modelo.objects.filter(codigo_material=item.codigo_exato)
    if bloquear:
        qs_modelo = qs_modelo.select_for_update()
    encontrados_modelo = list(qs_modelo)

    base_info = {
        "codigo": item.codigo_exato,
        "tipo_modelo": item.modelo.__name__,
        "nome_esperado": item.nome_esperado,
        "nome_encontrado": "",
        "valor_atual": "",
        "valor_proposto": item.valor_proposto,
        "fonte": item.fonte,
        "resultado": "",
        "detalhe": "",
    }

    if len(encontrados_modelo) > 1:
        base_info["resultado"] = "duplicidade"
        base_info["detalhe"] = f"Encontrados {len(encontrados_modelo)} registros com o mesmo código no modelo {item.modelo.__name__}."
        return base_info, None

    if not encontrados_modelo:
        outros = list(Material.objects.filter(codigo_material=item.codigo_exato))
        if outros:
            inst = outros[0].instancia_especifica
            base_info["nome_encontrado"] = inst.nome
            base_info["resultado"] = "divergencia_modelo"
            base_info["detalhe"] = (
                f"Código encontrado em {inst.__class__.__name__} (esperado {item.modelo.__name__})."
            )
        else:
            base_info["resultado"] = "ausente"
            base_info["detalhe"] = "Código não encontrado no catálogo."
        return base_info, None

    obj = encontrados_modelo[0]
    valor_atual = getattr(obj, "tipo_fita_isolante", "") or ""
    base_info["nome_encontrado"] = obj.nome
    base_info["valor_atual"] = valor_atual

    if _normalizar_nome_comparacao(obj.nome) != _normalizar_nome_comparacao(item.nome_esperado):
        base_info["resultado"] = "divergencia_nome"
        base_info["detalhe"] = (
            f"Nome cadastrado '{obj.nome}' diverge do esperado '{item.nome_esperado}'."
        )
        return base_info, None

    if valor_atual == item.valor_proposto:
        base_info["resultado"] = "ja_classificado_igual"
        base_info["detalhe"] = "Registro já classificado com o mesmo valor."
        return base_info, None

    if valor_atual:
        base_info["resultado"] = "valor_manual_preservado"
        base_info["detalhe"] = f"Valor manual existente ('{valor_atual}') preservado sem sobrescrever."
        return base_info, None

    base_info["resultado"] = "elegivel"
    base_info["detalhe"] = "Conferência exata aprovada; pronto para classificação."
    return base_info, obj


def executar_classificacao_fitas_isolantes(
    *,
    aplicar: bool = False,
    registros: tuple[RegistroClassificacaoFita, ...] | list[RegistroClassificacaoFita] | None = None,
) -> dict[str, Any]:
    lista = tuple(registros) if registros is not None else CARGA_CLASSIFICACAO_FITAS_ISOLANTES
    itens_relatorio: list[dict[str, Any]] = []
    gravados = 0

    if aplicar:
        with transaction.atomic():
            for item in lista:
                info, obj = _avaliar_registro(item, bloquear=True)
                if info["resultado"] == "elegivel" and obj is not None:
                    obj.tipo_fita_isolante = item.valor_proposto
                    obj.save(update_fields=["tipo_fita_isolante"])
                    info["resultado"] = "classificado"
                    info["detalhe"] = "Classificação gravada em transação."
                    gravados += 1
                itens_relatorio.append(info)
    else:
        for item in lista:
            info, _ = _avaliar_registro(item, bloquear=False)
            if info["resultado"] == "elegivel":
                info["resultado"] = "previa_classificar"
                info["detalhe"] = "Prévia somente leitura: seria classificado com --aplicar."
            itens_relatorio.append(info)

    mantidos_pendentes = []
    for cod in CODIGOS_PENDENTES_REVISAO_INDIVIDUAL:
        mat = Material.objects.filter(codigo_material=cod).first()
        if mat is not None:
            inst = mat.instancia_especifica
            mantidos_pendentes.append({
                "codigo": cod,
                "tipo_modelo": inst.__class__.__name__,
                "nome": inst.nome,
                "valor_atual": getattr(inst, "tipo_fita_isolante", "") or "",
            })

    db_cfg = connection.settings_dict
    return {
        "modo": "aplicar" if aplicar else "previa",
        "banco": {
            "alias": connection.alias,
            "engine": db_cfg.get("ENGINE", ""),
            "name": str(db_cfg.get("NAME", "")),
            "host": db_cfg.get("HOST", ""),
        },
        "itens": itens_relatorio,
        "gravados": gravados,
        "mantidos_pendentes": mantidos_pendentes,
    }


class Command(BaseCommand):
    help = (
        "Prévia (padrão) ou carga controlada (--aplicar) da classificação "
        "`tipo_fita_isolante` para fitas isolantes revisadas individualmente."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--aplicar",
            action="store_true",
            default=False,
            help="Aplica a carga em transação após revalidar sob bloqueio (padrão: somente prévia).",
        )

    def handle(self, *args, **options):
        aplicar = bool(options.get("aplicar"))
        relatorio = executar_classificacao_fitas_isolantes(aplicar=aplicar)
        banco = relatorio["banco"]

        cabecalho = "APLICAÇÃO CONTROLADA" if aplicar else "PRÉVIA SOMENTE LEITURA"
        self.stdout.write(f"=== Classificação de fitas isolantes ({cabecalho}) ===")
        self.stdout.write(
            f"Banco de destino: alias={banco['alias']} | engine={banco['engine']} | "
            f"name={banco['name']} | host={banco['host'] or 'local'}"
        )

        for info in relatorio["itens"]:
            atual_txt = info["valor_atual"] or "(vazio)"
            nome_txt = info["nome_encontrado"] or f"(esperado: {info['nome_esperado']})"
            self.stdout.write(
                f"- [{info['codigo']}] {info['tipo_modelo']} | {nome_txt} | "
                f"atual={atual_txt} -> proposto={info['valor_proposto']} | "
                f"resultado={info['resultado']} | fonte={info['fonte']} | {info['detalhe']}"
            )

        if relatorio["mantidos_pendentes"]:
            self.stdout.write("Registros mantidos sem classificação para revisão individual:")
            for pend in relatorio["mantidos_pendentes"]:
                self.stdout.write(
                    f"  * [{pend['codigo']}] {pend['tipo_modelo']} | {pend['nome']} | "
                    f"atual={pend['valor_atual'] or '(vazio)'}"
                )

        if aplicar:
            self.stdout.write(
                self.style.SUCCESS(f"Total gravado nesta execução: {relatorio['gravados']} registro(s).")
            )
        else:
            previstos = sum(1 for i in relatorio["itens"] if i["resultado"] == "previa_classificar")
            self.stdout.write(
                f"Prévia concluída (0 gravações). Registros aptos para --aplicar: {previstos}."
            )
