from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from cadastros.models import PerfilUsuario
from pcp.models.funcionarios import Funcionario


@dataclass(frozen=True)
class FotografoResolvido:
    usuario: object | None
    funcionario: Funcionario | None
    nome: str


def _nome_usuario(usuario) -> tuple[str, str]:
    try:
        perfil = usuario.perfil
        nome = perfil.nome_exibicao.strip()
        funcao = (perfil.funcao or "").strip()
    except PerfilUsuario.DoesNotExist:
        nome = ""
        funcao = ""
    nome = nome or usuario.get_full_name().strip() or usuario.get_username()
    return nome, funcao


def listar_fotografos() -> list[dict]:
    User = get_user_model()
    usuarios = {user.pk: user for user in User.objects.filter(is_active=True).select_related("perfil")}
    funcionarios = list(
        Funcionario.objects.filter(ativo=True)
        .select_related("usuario_sistema", "setor_padrao")
        .order_by("nome", "id")
    )
    ids_usuario_vinculados: set[int] = set()
    resultado: list[dict] = []

    for funcionario in funcionarios:
        usuario = usuarios.get(funcionario.usuario_sistema_id)
        nome_usuario = ""
        funcao_usuario = ""
        if usuario:
            ids_usuario_vinculados.add(usuario.pk)
            nome_usuario, funcao_usuario = _nome_usuario(usuario)
            nome = nome_usuario
            label = f"{nome} — {funcionario.cargo} (Usuário)"
            key = f"pessoa:{usuario.pk}:{funcionario.pk}"
        else:
            nome = funcionario.nome.strip()
            label = f"{nome} — {funcionario.cargo}"
            key = f"funcionario:{funcionario.pk}"
        resultado.append(
            {
                "key": key,
                "usuario_id": usuario.pk if usuario else None,
                "funcionario_id": funcionario.pk,
                "nome": nome,
                "label": label,
                "funcao": funcionario.cargo or funcao_usuario,
            }
        )

    for user_id, usuario in usuarios.items():
        if user_id in ids_usuario_vinculados:
            continue
        nome, funcao = _nome_usuario(usuario)
        label = f"{nome} — {funcao}" if funcao else nome
        resultado.append(
            {
                "key": f"usuario:{user_id}",
                "usuario_id": user_id,
                "funcionario_id": None,
                "nome": nome,
                "label": label,
                "funcao": funcao,
            }
        )

    return sorted(resultado, key=lambda item: (item["nome"].casefold(), item["key"]))


def resolver_fotografo_key(key: str | None) -> FotografoResolvido:
    token = str(key or "").strip()
    if not token:
        return FotografoResolvido(None, None, "")

    try:
        partes = token.split(":")
        if len(partes) == 3 and partes[0] == "pessoa":
            usuario_id, funcionario_id = int(partes[1]), int(partes[2])
            usuario = get_user_model().objects.get(pk=usuario_id, is_active=True)
            funcionario = Funcionario.objects.get(pk=funcionario_id, ativo=True, usuario_sistema_id=usuario_id)
            nome, _ = _nome_usuario(usuario)
            return FotografoResolvido(usuario, funcionario, nome)
        if len(partes) == 2 and partes[0] == "usuario":
            usuario = get_user_model().objects.get(pk=int(partes[1]), is_active=True)
            nome, _ = _nome_usuario(usuario)
            return FotografoResolvido(usuario, None, nome)
        if len(partes) == 2 and partes[0] == "funcionario":
            funcionario = Funcionario.objects.get(pk=int(partes[1]), ativo=True)
            return FotografoResolvido(None, funcionario, funcionario.nome.strip())
    except (ValueError, get_user_model().DoesNotExist, Funcionario.DoesNotExist) as exc:
        raise ValidationError("O fotógrafo selecionado não está mais ativo ou não existe.") from exc
    raise ValidationError("Selecione um fotógrafo válido.")


def aplicar_fotografo(foto, key: str | None) -> None:
    resolvido = resolver_fotografo_key(key)
    foto.fotografo_usuario = resolvido.usuario
    foto.fotografo_funcionario = resolvido.funcionario
    foto.fotografo_nome = resolvido.nome