from urllib.parse import quote

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string


PUBLIC_PREFIXES = (
    "/accounts/login/",
    "/accounts/logout/",
    "/accounts/password_reset/",
    "/accounts/password_reset/done/",
    "/accounts/reset/",
    "/admin/login/",
    "/admin/logout/",
    "/admin/jsi18n/",
    "/favicon.ico",
)

JSON_PATH_HINTS = (
    "/api/",
    "/buscar-materiais-catalogo/",
    "/criar-material-rapido/",
    "/explorar-pasta-cad/",
    "/extrair-lm-pdf/",
    "/salvar-lm-pdf/",
    "/editavel/desanexar/",
    "/pdf/desanexar/",
    "/processos/",
    "/unidades/",
)


def _eh_rota_publica(path: str) -> bool:
    static_url = getattr(settings, "STATIC_URL", "/static/") or "/static/"
    if static_url and path.startswith(static_url):
        return True
    media_url = getattr(settings, "MEDIA_URL", "") or ""
    if media_url and media_url != "/" and path.startswith(media_url):
        return True
    for prefixo in PUBLIC_PREFIXES:
        if path == prefixo.rstrip("/") or path.startswith(prefixo):
            return True
    return False


def _eh_requisicao_json_ou_api(request) -> bool:
    path = request.path or ""
    if request.GET.get("format") == "json":
        return True
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return True
    accept = (request.headers.get("accept") or "").lower()
    if "application/json" in accept and "text/html" not in accept:
        return True
    content_type = (request.content_type or "").lower()
    if "application/json" in content_type:
        return True
    return any(hint in path for hint in JSON_PATH_HINTS)


class AutenticacaoObrigatoriaMiddleware:
    """
    Exige usuário autenticado em todas as páginas e endpoints do sistema,
    liberando apenas rotas de autenticação/recuperação de acesso e estáticos.
    - Requisições HTML anônimas: redireciona para LOGIN_URL?next=...
    - Requisições JSON/API anônimas: retorna 401 JsonResponse.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated or _eh_rota_publica(request.path):
            return self.get_response(request)

        if _eh_requisicao_json_ou_api(request):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Autenticação necessária.",
                    "detail": "Autenticação necessária.",
                },
                status=401,
            )

        login_url = getattr(settings, "LOGIN_URL", "/accounts/login/")
        next_url = quote(request.get_full_path(), safe="/")
        return redirect(f"{login_url}?next={next_url}")


class BarraFlutuanteGlobalMiddleware:
    """
    Injeta uma única vez a barra flutuante global antes de </body> nas páginas HTML
    autenticadas do sistema, evitando duplicação entre templates React e Django.
    """

    PREFIXOS_EXCLUIDOS = ("/admin/", "/accounts/", "/static/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if not getattr(request, "user", None) or not request.user.is_authenticated:
            return response
        if response.status_code != 200 or getattr(response, "streaming", False):
            return response
        if any(request.path.startswith(p) for p in self.PREFIXOS_EXCLUIDOS):
            return response
        if _eh_requisicao_json_ou_api(request):
            return response

        content_type = (response.get("Content-Type") or "").lower()
        if "text/html" not in content_type:
            return response

        try:
            html = response.content.decode(response.charset or "utf-8")
        except (UnicodeDecodeError, AttributeError):
            return response

        if "</body>" not in html.lower() or 'id="sg-floating-dock"' in html:
            return response

        barra_html = ""
        if not getattr(request, "janela_projeto", False):
            barra_html = render_to_string(
                "portal/partials/barra_flutuante.html",
                {"user": request.user},
                request=request,
            )
        # Injeta script anti-flash do modo noturno no <head> antes da pintura inicial
        theme_init_script = (
            "<script>(function(){try{if(localStorage.getItem('sg-theme')==='dark'){"
            "document.documentElement.classList.add('dark');}}catch(e){}})();</script>"
        )
        head_idx = html.lower().find("</head>")
        if head_idx != -1 and "sg-theme" not in html[:head_idx]:
            html = html[:head_idx] + theme_init_script + html[head_idx:]

        idx = html.lower().rfind("</body>")
        novo_html = html[:idx] + barra_html + html[idx:]
        response.content = novo_html.encode(response.charset or "utf-8")
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))
        return response
