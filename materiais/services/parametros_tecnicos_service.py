"""Serviço de edição rápida de parâmetros técnicos de materiais.

Centraliza a política de autorização, os campos técnicos permitidos por
subclasse concreta/forma, a elegibilidade atual dos campos e a gravação
parcial com controle de concorrência otimista.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import math
import re
from typing import Any, Iterable

from django.core.exceptions import ValidationError
from django.db import models, transaction

from materiais.models import Condutor, Fita, Isolacao, Material, Termorretratil

USERNAME_EDICAO_RAPIDA_MATERIAIS = "marcelo.neto"

_REGEX_DECIMAL_ENTRADA = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
_REGEX_DECIMAL_ESPERADO = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


@dataclass(frozen=True)
class CampoTecnicoSpec:
    nome: str
    rotulo: str
    unidade: str
    casas_decimais: int


_SUBCLASSES_SUPORTADAS: dict[str, type[Material]] = {
    Material.TipoMaterial.CONDUTOR: Condutor,
    Material.TipoMaterial.ISOLACAO: Isolacao,
    Material.TipoMaterial.FITA: Fita,
    Material.TipoMaterial.TERMORRETRATIL: Termorretratil,
}

_CAMPOS_CONDUTOR_POR_FORMA: dict[str, tuple[CampoTecnicoSpec, ...]] = {
    Condutor.Forma.RETANGULAR: (
        CampoTecnicoSpec("largura_mm", "Largura cobre nu", "mm", 3),
        CampoTecnicoSpec("altura_mm", "Altura cobre nu", "mm", 3),
        CampoTecnicoSpec("largura_isolacao_mm", "Largura com isolação", "mm", 3),
        CampoTecnicoSpec("altura_isolacao_mm", "Altura com isolação", "mm", 3),
    ),
    Condutor.Forma.QUADRADO: (
        CampoTecnicoSpec("lado_mm", "Lado cobre nu", "mm", 3),
        CampoTecnicoSpec("lado_isolacao_mm", "Lado com isolação", "mm", 3),
    ),
    Condutor.Forma.REDONDO: (
        CampoTecnicoSpec("diametro_mm", "Diâmetro cobre nu", "mm", 3),
        CampoTecnicoSpec("diametro_isolacao_mm", "Diâmetro com isolação", "mm", 3),
    ),
}

_CAMPOS_ISOLACAO: tuple[CampoTecnicoSpec, ...] = (
    CampoTecnicoSpec("espessura_mm", "Espessura", "mm", 3),
    CampoTecnicoSpec("largura_mm", "Largura", "mm", 2),
    CampoTecnicoSpec("comprimento_rolo_m", "Comprimento do rolo / chapa", "m", 2),
)

_CAMPOS_FITA: tuple[CampoTecnicoSpec, ...] = (
    CampoTecnicoSpec("espessura_mm", "Espessura", "mm", 3),
    CampoTecnicoSpec("largura_mm", "Largura", "mm", 2),
    CampoTecnicoSpec("comprimento_rolo_m", "Comprimento do rolo", "m", 2),
)

_CAMPOS_TERMORRETRATIL: tuple[CampoTecnicoSpec, ...] = (
    CampoTecnicoSpec("comprimento_rolo_m", "Comprimento do rolo", "m", 2),
)


class ErroParametroTecnico(Exception):
    """Erro estruturado retornado pelo serviço de edição rápida."""

    def __init__(
        self,
        mensagem: str,
        *,
        status_code: int = 400,
        erros_campos: dict[str, str] | None = None,
        valores_atuais: dict[str, str | None] | None = None,
        material: dict[str, Any] | None = None,
    ):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status_code = status_code
        self.erros_campos = erros_campos or {}
        self.valores_atuais = valores_atuais
        self.material = material

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"erro": self.mensagem}
        if self.erros_campos:
            payload["erros_campos"] = self.erros_campos
        if self.valores_atuais is not None:
            payload["valores_atuais"] = self.valores_atuais
        if self.material is not None:
            payload["material"] = self.material
        return payload


def usuario_pode_completar_parametros(user: Any) -> bool:
    """Autoriza exclusivamente a conta ativa marcelo.neto com is_superuser=True."""
    if not user:
        return False
    if not getattr(user, "is_authenticated", False):
        return False
    if not getattr(user, "is_active", False):
        return False
    if not getattr(user, "is_superuser", False):
        return False
    get_username = getattr(user, "get_username", None)
    username = get_username() if callable(get_username) else getattr(user, "username", "")
    return username == USERNAME_EDICAO_RAPIDA_MATERIAIS


def obter_definicoes_campos_autorizados(instancia: Material) -> dict[str, CampoTecnicoSpec]:
    """Retorna o mapa de campos técnicos autorizados para a subclasse concreta e forma."""
    concreta = instancia.instancia_especifica if isinstance(instancia, Material) else None
    if isinstance(concreta, Condutor):
        specs = _CAMPOS_CONDUTOR_POR_FORMA.get(concreta.forma, ())
    elif isinstance(concreta, Isolacao):
        specs = _CAMPOS_ISOLACAO
    elif isinstance(concreta, Fita):
        specs = _CAMPOS_FITA
    elif isinstance(concreta, Termorretratil):
        specs = _CAMPOS_TERMORRETRATIL
    else:
        specs = ()
    return {spec.nome: spec for spec in specs}


def _converter_para_decimal_atual(valor: Any) -> Decimal | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, Decimal):
        return valor if valor.is_finite() else None
    try:
        dec = Decimal(str(valor))
        return dec if dec.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def _formatar_decimal_canonico(valor: Any) -> str | None:
    dec = _converter_para_decimal_atual(valor)
    if dec is None:
        return None
    return format(dec, "f")


def campo_esta_elegivel_para_completar(valor_atual: Any) -> bool:
    """Elegível apenas quando ausente/vazio ou menor/igual a zero."""
    if valor_atual is None or valor_atual == "":
        return True
    dec = _converter_para_decimal_atual(valor_atual)
    if dec is None:
        return True
    return dec <= 0


def _normalizar_lista_campos(campos: Iterable[Any]) -> list[str]:
    limpos: list[str] = []
    vistos: set[str] = set()
    for campo in campos:
        if not isinstance(campo, str):
            continue
        nome = campo.strip()
        if not nome or nome in vistos:
            continue
        vistos.add(nome)
        limpos.append(nome)
    return limpos


def filtrar_campos_elegiveis_edicao_rapida(
    instancia: Material,
    campos_solicitados: Iterable[str],
) -> list[str]:
    """Retorna apenas os campos autorizados e ainda pendentes (nulos ou <= 0)."""
    if not isinstance(instancia, Material) or not instancia.pk:
        return []
    concreta = instancia.instancia_especifica
    definicoes = obter_definicoes_campos_autorizados(concreta)
    if not definicoes:
        return []
    elegiveis: list[str] = []
    for nome in _normalizar_lista_campos(campos_solicitados):
        if nome not in definicoes:
            continue
        valor_atual = getattr(concreta, nome, None)
        if campo_esta_elegivel_para_completar(valor_atual):
            elegiveis.append(nome)
    return elegiveis


def _resumo_material(instancia: Material) -> dict[str, Any]:
    return {
        "id": instancia.pk,
        "nome": instancia.nome,
        "codigo": instancia.codigo_material or "",
    }


def _resolver_instancia_leitura(pk: int) -> Material:
    material = (
        Material.objects.select_related(
            "condutor",
            "isolacao",
            "fita",
            "termorretratil",
        )
        .filter(pk=pk)
        .first()
    )
    if material is None:
        raise ErroParametroTecnico("Material não encontrado.", status_code=404)
    return material.instancia_especifica


def _resolver_instancia_bloqueada(pk: int) -> Material:
    material_base = Material.objects.select_for_update().filter(pk=pk).first()
    if material_base is None:
        raise ErroParametroTecnico("Material não encontrado.", status_code=404)

    model_cls = _SUBCLASSES_SUPORTADAS.get(material_base.tipo_material)
    if model_cls is None:
        raise ErroParametroTecnico(
            "Este tipo de material não suporta edição rápida de parâmetros.",
            status_code=400,
        )

    instancia = model_cls.objects.select_for_update().filter(pk=pk).first()
    if instancia is None:
        raise ErroParametroTecnico(
            "Registro específico do material não encontrado.",
            status_code=404,
        )
    return instancia


def _parsear_decimal_positivo(raw: Any, spec: CampoTecnicoSpec, instancia: Material) -> Decimal:
    if isinstance(raw, bool):
        raise ValueError("Informe um número decimal válido.")
    if raw is None:
        raise ValueError("Informe um valor maior que zero.")

    if isinstance(raw, str):
        texto = raw.strip()
        if not texto:
            raise ValueError("Informe um valor maior que zero.")
        if not _REGEX_DECIMAL_ENTRADA.fullmatch(texto):
            raise ValueError(
                "Informe um número decimal válido (use ponto ou vírgula, sem separador de milhar)."
            )
        texto_canonico = texto.replace(",", ".")
        try:
            dec_val = Decimal(texto_canonico)
        except InvalidOperation as exc:
            raise ValueError("Informe um número decimal válido.") from exc
    elif isinstance(raw, (int, float)):
        if isinstance(raw, float) and not math.isfinite(raw):
            raise ValueError("Informe um número decimal válido.")
        try:
            dec_val = Decimal(str(raw))
        except InvalidOperation as exc:
            raise ValueError("Informe um número decimal válido.") from exc
    elif isinstance(raw, Decimal):
        if not raw.is_finite():
            raise ValueError("Informe um número decimal válido.")
        dec_val = raw
    else:
        raise ValueError("Informe um número decimal válido.")

    if not dec_val.is_finite():
        raise ValueError("Informe um número decimal válido.")
    if dec_val <= 0:
        raise ValueError("Informe um valor maior que zero.")

    model_field = instancia._meta.get_field(spec.nome)
    try:
        valor_limpo = model_field.clean(dec_val, instancia)
    except ValidationError as exc:
        mensagens = [str(m) for m in exc.messages if str(m).strip()]
        raise ValueError(mensagens[0] if mensagens else "Valor inválido para este campo.") from exc

    if not isinstance(valor_limpo, Decimal) or not valor_limpo.is_finite() or valor_limpo <= 0:
        raise ValueError("Informe um valor maior que zero.")

    return valor_limpo


def _parsear_valor_esperado(raw: Any) -> Decimal | None:
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise ValueError("Valor esperado inválido.")
    if isinstance(raw, str):
        texto = raw.strip()
        if not texto:
            return None
        if not _REGEX_DECIMAL_ESPERADO.fullmatch(texto):
            raise ValueError("Valor esperado inválido.")
        try:
            dec = Decimal(texto)
        except InvalidOperation as exc:
            raise ValueError("Valor esperado inválido.") from exc
        if not dec.is_finite():
            raise ValueError("Valor esperado inválido.")
        return dec
    if isinstance(raw, (int, float)):
        if isinstance(raw, float) and not math.isfinite(raw):
            raise ValueError("Valor esperado inválido.")
        try:
            return Decimal(str(raw))
        except InvalidOperation as exc:
            raise ValueError("Valor esperado inválido.") from exc
    if isinstance(raw, Decimal) and raw.is_finite():
        return raw
    raise ValueError("Valor esperado inválido.")


def carregar_parametros_para_edicao(pk: int, campos_solicitados: Iterable[Any]) -> dict[str, Any]:
    """Carrega metadados e valores atuais para o modal de completar cadastro."""
    instancia = _resolver_instancia_leitura(pk)
    definicoes = obter_definicoes_campos_autorizados(instancia)
    if not definicoes:
        raise ErroParametroTecnico(
            "Este tipo de material não suporta edição rápida de parâmetros.",
            status_code=400,
        )

    campos = _normalizar_lista_campos(campos_solicitados)
    if not campos:
        raise ErroParametroTecnico(
            "Informe ao menos um campo técnico para edição.",
            status_code=400,
        )

    nao_autorizados = [c for c in campos if c not in definicoes]
    if nao_autorizados:
        raise ErroParametroTecnico(
            "Há campos não permitidos para este material ou forma cadastrada.",
            status_code=400,
        )

    valores_atuais = {
        c: _formatar_decimal_canonico(getattr(instancia, c, None))
        for c in campos
    }
    campos_ja_preenchidos = [
        c for c in campos if not campo_esta_elegivel_para_completar(getattr(instancia, c, None))
    ]
    if campos_ja_preenchidos:
        raise ErroParametroTecnico(
            "Um ou mais parâmetros já estão preenchidos no cadastro. Atualize a lista de pendências.",
            status_code=409,
            valores_atuais=valores_atuais,
            material=_resumo_material(instancia),
        )

    return {
        "material": _resumo_material(instancia),
        "campos": [
            {
                "nome": definicoes[c].nome,
                "rotulo": definicoes[c].rotulo,
                "unidade": definicoes[c].unidade,
                "valor": valores_atuais[c],
                "casas_decimais": definicoes[c].casas_decimais,
            }
            for c in campos
        ],
    }


def salvar_parametros_tecnicos(
    pk: int,
    valores_raw: Any,
    valores_esperados_raw: Any,
) -> dict[str, Any]:
    """Valida e salva parcialmente apenas os parâmetros técnicos informados."""
    if not isinstance(valores_raw, dict) or not isinstance(valores_esperados_raw, dict):
        raise ErroParametroTecnico(
            "Envie os objetos 'valores' e 'valores_esperados'.",
            status_code=400,
        )
    if not valores_raw or not valores_esperados_raw:
        raise ErroParametroTecnico(
            "Informe ao menos um campo técnico para salvar.",
            status_code=400,
        )

    if any(not isinstance(k, str) or not k.strip() for k in valores_raw.keys()):
        raise ErroParametroTecnico("Chaves de campos inválidas.", status_code=400)
    if any(not isinstance(k, str) or not k.strip() for k in valores_esperados_raw.keys()):
        raise ErroParametroTecnico("Chaves de valores esperados inválidas.", status_code=400)

    if set(valores_raw.keys()) != set(valores_esperados_raw.keys()):
        raise ErroParametroTecnico(
            "Os campos de 'valores' e 'valores_esperados' devem ser idênticos.",
            status_code=400,
        )

    campos = list(valores_raw.keys())

    with transaction.atomic():
        instancia = _resolver_instancia_bloqueada(pk)
        definicoes = obter_definicoes_campos_autorizados(instancia)
        if not definicoes:
            raise ErroParametroTecnico(
                "Este tipo de material não suporta edição rápida de parâmetros.",
                status_code=400,
            )

        nao_autorizados = [c for c in campos if c not in definicoes]
        if nao_autorizados:
            raise ErroParametroTecnico(
                "Há campos não permitidos para este material ou forma cadastrada.",
                status_code=400,
            )

        esperados_dec: dict[str, Decimal | None] = {}
        for c in campos:
            try:
                esperados_dec[c] = _parsear_valor_esperado(valores_esperados_raw[c])
            except ValueError as exc:
                raise ErroParametroTecnico(str(exc), status_code=400) from exc

        erros_campos: dict[str, str] = {}
        valores_validados: dict[str, Decimal] = {}
        for c in campos:
            spec = definicoes[c]
            try:
                valores_validados[c] = _parsear_decimal_positivo(valores_raw[c], spec, instancia)
            except ValueError as exc:
                erros_campos[c] = str(exc)

        if erros_campos:
            raise ErroParametroTecnico(
                "Corrija os campos destacados antes de salvar.",
                status_code=400,
                erros_campos=erros_campos,
            )

        valores_atuais_str: dict[str, str | None] = {}
        conflito = False
        for c in campos:
            atual_bruto = getattr(instancia, c, None)
            atual_dec = _converter_para_decimal_atual(atual_bruto)
            valores_atuais_str[c] = _formatar_decimal_canonico(atual_dec)

            if atual_dec != esperados_dec[c]:
                conflito = True
            elif atual_dec is not None and atual_dec > 0:
                conflito = True

        if conflito:
            raise ErroParametroTecnico(
                "Os parâmetros deste material mudaram no cadastro desde o carregamento. Atualize as pendências para revisar os valores atuais.",
                status_code=409,
                valores_atuais=valores_atuais_str,
                material=_resumo_material(instancia),
            )

        for c, val in valores_validados.items():
            setattr(instancia, c, val)

        models.Model.save(instancia, update_fields=list(valores_validados.keys()))

        return {
            "salvo": True,
            "material": _resumo_material(instancia),
            "valores": {
                c: _formatar_decimal_canonico(val)
                for c, val in valores_validados.items()
            },
        }
