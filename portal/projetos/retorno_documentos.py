from urllib.parse import urlsplit

from django.urls import reverse


def url_documento_global(documento, retorno):
    acervo = documento.item.subconjunto.conjunto.os
    parametros = {"retorno_documentos": retorno}
    if acervo.ordem_cadastros_id:
        parametros["projeto_os"] = acervo.ordem_cadastros_id
    return reverse("organizador:gerenciar_documento_arquivos", args=[documento.pk], query=parametros)


def retorno_documentos_global(request):
    destino = request.GET.get("retorno_documentos", "")
    if not destino or len(destino) > 1800 or any(ord(char) < 32 for char in destino):
        return ""
    try:
        url = urlsplit(destino)
    except ValueError:
        return ""
    if url.scheme or url.netloc or url.path != reverse("portal:projetos:global", args=["documentos"]):
        return ""
    # Reconstrói o caminho local validado para evitar variações interpretadas como URL externa.
    return url.path + (f"?{url.query}" if url.query else "")
