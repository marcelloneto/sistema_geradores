from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import models, transaction

from cadastros.models import Maquina, MateriaisBobinagemRoebel

from .bobinagem import calcular_bobinagem_dinamico
from .cabos_perifericos import _salvar_cabos_perifericos, _validar_cabos_perifericos
from .comuns import (
    MATERIAIS_BOBINAGEM_POR_TIPO,
    _copiar_campos_bobinagem,
    _get_contexto_bobina,
    _get_tab_instance,
    _obter_ou_criar_bobinagem,
)
from .serializacao import _serializar_aba


@transaction.atomic
def salvar_secao_prontuario(
    maquina: Maquina,
    tab_id: str,
    fields_data: dict[str, Any],
    posicao: str | None = None,
    copiar_topo_campos: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any]]:
    if tab_id == "bobinagem":
        fields_data = fields_data.copy()
        errors: dict[str, list[str]] = {}
        for tipo_field, verniz_field, fita_field in MATERIAIS_BOBINAGEM_POR_TIPO:
            if tipo_field not in fields_data:
                if (
                    fields_data.get(verniz_field) not in ("", None)
                    or fields_data.get(fita_field) not in ("", None)
                ):
                    errors[tipo_field] = [
                        "Escolha Verniz ou Fita antes de selecionar o material."
                    ]
                continue

            tipo = fields_data.get(tipo_field) or ""
            if tipo not in ("", "verniz", "fita"):
                errors[tipo_field] = ["Escolha Verniz ou Fita."]
            elif tipo == "verniz":
                fields_data[fita_field] = ""
            elif tipo == "fita":
                fields_data[verniz_field] = ""
            else:
                fields_data[verniz_field] = ""
                fields_data[fita_field] = ""

        if errors:
            return False, {
                "errors": errors,
                "error": next(iter(errors.values()))[0],
            }

    # Modo compartilhado em Bobinagem (barras_topo_fundo_iguais=True): grava em 'topo' e 'fundo'
    if tab_id == "bobinagem" and posicao == "compartilhada":
        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        errors: dict[str, list[str]] = {}
        alterados_topo: list[str] = []
        alterados_fundo: list[str] = []

        for fname, raw_val in fields_data.items():
            if fname in ("maquina", "posicao", "copiar_topo_campos", "condutor_topo"):
                continue
            try:
                model_field = MateriaisBobinagemRoebel._meta.get_field(fname)
            except Exception:
                continue

            # Se topo e fundo já divergiam e o usuário deixou vazio, não sobrescreve silenciosamente
            val_t_atual = getattr(mat_topo, model_field.attname)
            val_f_atual = getattr(mat_fundo, model_field.attname)
            if raw_val in ("", None) and val_t_atual != val_f_atual:
                continue

            if isinstance(model_field, models.ForeignKey):
                if raw_val in ("", None):
                    setattr(mat_topo, f"{fname}_id", None)
                    setattr(mat_fundo, f"{fname}_id", None)
                else:
                    try:
                        pk_int = int(raw_val)
                        if not model_field.related_model.objects.filter(pk=pk_int).exists():
                            errors[fname] = ["Registro selecionado não encontrado."]
                            continue
                        setattr(mat_topo, f"{fname}_id", pk_int)
                        setattr(mat_fundo, f"{fname}_id", pk_int)
                    except (TypeError, ValueError):
                        errors[fname] = ["Valor inválido."]
                        continue
                alterados_topo.append(f"{fname}_id")
                alterados_fundo.append(f"{fname}_id")
            elif isinstance(model_field, models.DecimalField):
                if raw_val in ("", None):
                    continue
                try:
                    dec_val = Decimal(str(raw_val).replace(",", "."))
                except Exception:
                    errors[fname] = ["Informe um número válido."]
                    continue
                setattr(mat_topo, fname, dec_val)
                setattr(mat_fundo, fname, dec_val)
                alterados_topo.append(fname)
                alterados_fundo.append(fname)
            elif isinstance(model_field, models.IntegerField):
                if raw_val in ("", None):
                    continue
                try:
                    int_val = int(raw_val)
                except (TypeError, ValueError):
                    errors[fname] = ["Informe um n?mero inteiro v?lido."]
                    continue
                if isinstance(model_field, models.PositiveIntegerField) and int_val < 0:
                    errors[fname] = ["O valor n?o pode ser negativo."]
                    continue
                setattr(mat_topo, fname, int_val)
                setattr(mat_fundo, fname, int_val)
                alterados_topo.append(fname)
                alterados_fundo.append(fname)

        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

        if alterados_topo:
            mat_topo.save(update_fields=alterados_topo)
        if alterados_fundo:
            mat_fundo.save(update_fields=alterados_fundo)

        tabs_atualizadas = [_serializar_aba(maquina, "bobinagem")]
        return True, {
            "tab": tabs_atualizadas[0],
            "tabs_atualizadas": tabs_atualizadas,
            "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao="compartilhada"),
            "mensagem": "Materiais compartilhados salvos em Barra de Topo e Barra de Fundo.",
        }

    instance = _get_tab_instance(maquina, tab_id, posicao=posicao)
    model_cls = instance.__class__

    errors: dict[str, list[str]] = {}
    if tab_id == "estator":
        tipo_bobina = fields_data.get("tipo_bobina", instance.tipo_bobina)
        tipo_bobinado = fields_data.get("tipo_bobinado", instance.tipo_bobinado)
        if tipo_bobina == "barra_roebel" and tipo_bobinado == "cavalete":
            errors["tipo_bobinado"] = ["Cavalete s\u00f3 est\u00e1 dispon\u00edvel para bobinas multiespiras."]
        tipo_construcao = fields_data.get("tipo_construcao_roebel", instance.tipo_construcao_roebel)
        if tipo_bobina == "barra_roebel" and tipo_construcao not in ("simples", "dupla"):
            errors["tipo_construcao_roebel"] = ["Selecione Roebel simples ou dupla."]
        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

    cabos_preparados = None
    if tab_id == "perifericos" and "cabos" in fields_data:
        cabos_preparados, erros_cabos = _validar_cabos_perifericos(instance, fields_data["cabos"])
        if erros_cabos:
            return False, {"errors": erros_cabos, "error": next(iter(erros_cabos.values()))[0]}

    # Validação e divisão do campo virtual 'numero_barras_total' em Estator
    if tab_id == "estator" and "numero_barras_total" in fields_data:
        raw_total = fields_data.get("numero_barras_total")
        if raw_total in ("", None):
            instance.numero_barras_topo = None
            instance.numero_barras_fundo = None
        else:
            try:
                txt_total = str(raw_total).strip().replace(",", ".")
                if "." in txt_total:
                    f_val = float(txt_total)
                    if not f_val.is_integer():
                        raise ValueError("fracao")
                    total_int = int(f_val)
                else:
                    total_int = int(txt_total)
                if total_int < 0:
                    errors["numero_barras_total"] = ["O número total de barras não pode ser negativo."]
                elif total_int % 2 != 0:
                    errors["numero_barras_total"] = [
                        "O número total de barras deve ser par para dividir igualmente entre topo e fundo."
                    ]
                else:
                    metade = total_int // 2
                    instance.numero_barras_topo = metade
                    instance.numero_barras_fundo = metade
            except (TypeError, ValueError):
                errors["numero_barras_total"] = ["Informe um número inteiro par válido."]

    for fname, raw_val in fields_data.items():
        if fname in ("maquina", "posicao", "copiar_topo_campos", "numero_barras_total"):
            continue
        try:
            model_field = model_cls._meta.get_field(fname)
        except Exception:
            continue

        if isinstance(model_field, models.BooleanField):
            setattr(instance, fname, bool(raw_val))
        elif isinstance(model_field, models.ForeignKey):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, f"{fname}_id", None)
            else:
                try:
                    pk_int = int(raw_val)
                    if not model_field.related_model.objects.filter(pk=pk_int).exists():
                        errors[fname] = ["Registro selecionado não encontrado."]
                    else:
                        setattr(instance, f"{fname}_id", pk_int)
                except (TypeError, ValueError):
                    errors[fname] = ["Valor inválido."]
        elif isinstance(model_field, models.DecimalField):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, fname, None)
            else:
                try:
                    setattr(instance, fname, Decimal(str(raw_val).replace(",", ".")))
                except Exception:
                    errors[fname] = ["Informe um número válido."]
        elif isinstance(model_field, models.IntegerField):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, fname, None)
            else:
                try:
                    valor_decimal = Decimal(str(raw_val).replace(",", "."))
                    if not valor_decimal.is_finite() or valor_decimal != valor_decimal.to_integral_value():
                        raise ValueError("fracao")
                    val_int = int(valor_decimal)
                    if isinstance(model_field, models.PositiveIntegerField) and val_int < 0:
                        errors[fname] = ["O valor não pode ser negativo."]
                    else:
                        setattr(instance, fname, val_int)
                except (TypeError, ValueError):
                    errors[fname] = ["Informe um número inteiro válido."]
        else:
            val_str = "" if raw_val is None else str(raw_val).strip()
            if not val_str and not model_field.blank and not model_field.null:
                errors[fname] = ["Este campo é obrigatório."]
            else:
                setattr(instance, fname, val_str if (val_str or not model_field.null) else None)

    if errors:
        return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

    # Tratamento especial de copiar_topo_campos e espelhamento em Bobinagem
    if tab_id == "bobinagem":
        assert isinstance(instance, MateriaisBobinagemRoebel)
        tipo_bobina, _, barras_iguais = _get_contexto_bobina(maquina)
        if instance.posicao == "fundo" and isinstance(copiar_topo_campos, dict):
            mapa_copia = {str(k): bool(v) for k, v in copiar_topo_campos.items()}
            instance.copiar_topo_campos = mapa_copia
            mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
            for k, copiar in mapa_copia.items():
                if copiar and hasattr(mat_topo, k):
                    try:
                        mf = MateriaisBobinagemRoebel._meta.get_field(k)
                        setattr(instance, mf.attname, getattr(mat_topo, mf.attname))
                    except Exception:
                        pass
            instance.save()
        else:
            instance.save()
            if tipo_bobina != "multiespiras" and instance.posicao == "topo":
                mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
                campos_marcados = {
                    k for k, v in (mat_fundo.copiar_topo_campos or {}).items() if v
                }
                if campos_marcados:
                    _copiar_campos_bobinagem(instance, mat_fundo, apenas_campos=campos_marcados)
    else:
        instance.save()

    if tab_id == "perifericos" and cabos_preparados is not None:
        _salvar_cabos_perifericos(instance, cabos_preparados)

    tabs_atualizadas = [_serializar_aba(maquina, tab_id)]
    if tab_id == "estator":
        for dep in ("geometricos", "construtivos", "bobinagem"):
            tabs_atualizadas.append(_serializar_aba(maquina, dep))

    return True, {
        "tab": tabs_atualizadas[0],
        "tabs_atualizadas": tabs_atualizadas,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao=posicao),
        "mensagem": "Dados atualizados com sucesso.",
    }
