from sistema.settings import *  # noqa: F403

INSTALLED_APPS = list(INSTALLED_APPS)  # noqa: F405
if "fotos" not in INSTALLED_APPS:
    INSTALLED_APPS.append("fotos")
ROOT_URLCONF = "fotos.test_urls"
