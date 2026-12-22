import re

from django.core.exceptions import ValidationError


def limpar_decimal_nominal(modelo, campo, valor, *, nome=None):
    if isinstance(valor, str):
        valor = valor.strip().replace(",", ".") or None
    try:
        return modelo._meta.get_field(campo).clean(valor, None)
    except ValidationError as exc:
        raise ValidationError({nome or campo: exc.messages}) from exc


def normalizar_numero_elementos(valor):
    if valor is None or valor == "":
        return ""
    texto = str(valor).strip()
    if not texto:
        return ""
    partes = re.split(r"\s*[,;]\s*", texto)
    if len(texto) > 120 or any(not re.fullmatch(r"[0-9]{1,10}", parte) for parte in partes):
        raise ValidationError("Informe números inteiros separados por vírgula, como 4, 5.")
    numeros = [int(parte) for parte in partes]
    if any(numero > 2147483647 for numero in numeros):
        raise ValidationError("Informe números inteiros de até 2.147.483.647.")
    resultado = ", ".join(str(numero) for numero in numeros)
    if len(resultado) > 120:
        raise ValidationError("A lista deve ter até 120 caracteres.")
    return resultado


def validar_numero_elementos(valor):
    normalizar_numero_elementos(valor)
