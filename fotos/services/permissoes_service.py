from __future__ import annotations

from cadastros.models import PerfilUsuario


PERMISSOES_POR_ACAO: dict[str, str] = {
    "ver": "fotos.view_fotoos",
    "criar_servico": "fotos.add_servicofotosos",
    "editar_servico": "fotos.change_servicofotosos",
    "excluir_servico": "fotos.delete_servicofotosos",
    "enviar_midia": "fotos.add_fotoos",
    "editar_midia": "fotos.change_fotoos",
    "excluir_midia": "fotos.delete_fotoos",
}

_ACOES_OPERACAO = {"ver", "criar_servico", "editar_servico", "enviar_midia", "editar_midia"}


def _nivel_acesso_usuario(usuario) -> str | None:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return None
    try:
        perfil = usuario.perfil
    except PerfilUsuario.DoesNotExist:
        return None
    return getattr(perfil, "nivel_acesso", None)


def usuario_pode(usuario, acao: str) -> bool:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return False
    if acao == "ver":
        return True
    if getattr(usuario, "is_superuser", False):
        return True

    codename = PERMISSOES_POR_ACAO.get(acao)
    if codename and usuario.has_perm(codename):
        return True

    nivel = _nivel_acesso_usuario(usuario)
    if nivel in (PerfilUsuario.NivelAcesso.TOTAL, PerfilUsuario.NivelAcesso.GESTAO):
        return True
    if nivel == PerfilUsuario.NivelAcesso.OPERACAO:
        return acao in _ACOES_OPERACAO
    if nivel == PerfilUsuario.NivelAcesso.LEITURA:
        return False

    return bool(getattr(usuario, "is_staff", False))


def serializar_permissoes(usuario) -> dict[str, bool]:
    return {
        acao: usuario_pode(usuario, acao)
        for acao in (
            "criar_servico",
            "editar_servico",
            "excluir_servico",
            "enviar_midia",
            "editar_midia",
            "excluir_midia",
        )
    }
