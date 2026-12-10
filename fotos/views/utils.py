from __future__ import annotations

import json

from django.core.exceptions import ValidationError


def ler_json(request) -> dict:
    try:
        dados = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValidationError("O corpo da requisição não contém JSON válido.") from exc
    if not isinstance(dados, dict):
        raise ValidationError("Envie um objeto JSON.")
    return dados


def mensagens_validacao(exc: ValidationError) -> list[str]:
    if hasattr(exc, "message_dict"):
        return [str(mensagem) for mensagens in exc.message_dict.values() for mensagem in mensagens]
    return [str(mensagem) for mensagem in exc.messages]