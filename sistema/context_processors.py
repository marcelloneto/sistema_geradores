from django.conf import settings


def react_build_version(request):
    """Return a cache-busting version that changes with any React asset build."""
    try:
        react_dir = settings.BASE_DIR / "static" / "react"
        assets = [
            asset
            for pattern in ("*.js", "*.css")
            for asset in react_dir.rglob(pattern)
        ]
        version = str(max(asset.stat().st_mtime_ns for asset in assets)) if assets else "1"
    except OSError:
        version = "1"
    return {"react_build_version": version}