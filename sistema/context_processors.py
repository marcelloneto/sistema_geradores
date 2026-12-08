import os

from django.conf import settings


def react_build_version(request):
    """
    Retorna o timestamp (mtime) do último build do Vite em `static/react/styles.css`
    como versão automática de cache-busting para todos os bundles React.

    Evita 404 em chunks compartilhados com hash (ex.: `vendor-icons-<hash>.js`)
    quando o navegador mantém em cache um entrypoint JS antigo após um rebuild.
    """
    try:
        styles_path = settings.BASE_DIR / "static" / "react" / "styles.css"
        versao = str(int(os.path.getmtime(styles_path)))
    except OSError:
        versao = "1"
    return {"react_build_version": versao}
