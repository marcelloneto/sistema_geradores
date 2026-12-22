from __future__ import annotations

import logging

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods

from fotos.services.edicao_imagem_service import (
    ErroEdicaoImagem,
    RetanguloRecorte,
    editar_e_salvar_foto,
    gerar_previa_edicao,
)
from fotos.services.galeria_service import serializar_foto
from fotos.services.permissoes_service import usuario_pode
from fotos.views.utils import ler_json, mensagens_validacao

logger = logging.getLogger(__name__)


def _erro_json(mensagem: str, status: int = 400, codigo: str = "requisicao_invalida") -> JsonResponse:
    return JsonResponse({"erro": mensagem, "codigo": codigo}, status=status)


def _inteiro_estrito(valor, nome: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErroEdicaoImagem(f"O campo '{nome}' deve ser um número inteiro.", status=400, codigo="campo_invalido")
    return valor


def _validar_payload_post(dados: dict) -> tuple[str, str, str, RetanguloRecorte | None, int | None]:
    operacao = dados.get("operacao")
    destino = dados.get("destino")
    versao = dados.get("versao")

    if not isinstance(operacao, str) or operacao not in {"recortar", "girar"}:
        raise ErroEdicaoImagem("Operação inválida. Use 'recortar' ou 'girar'.", status=400, codigo="operacao_invalida")
    if not isinstance(destino, str) or destino not in {"arquivo", "nova"}:
        raise ErroEdicaoImagem("Destino inválido. Use 'arquivo' ou 'nova'.", status=400, codigo="destino_invalido")
    if not isinstance(versao, str) or not versao.strip():
        raise ErroEdicaoImagem("O token de versão da prévia é obrigatório.", status=400, codigo="versao_invalida")

    if operacao == "recortar":
        if destino != "nova":
            raise ErroEdicaoImagem(
                "O recorte deve ser salvo sempre como uma nova foto.",
                status=400,
                codigo="destino_invalido",
            )
        if "graus" in dados and dados.get("graus") is not None:
            raise ErroEdicaoImagem(
                "Não combine rotação e recorte na mesma operação.",
                status=400,
                codigo="campo_invalido",
            )
        ret = dados.get("retangulo")
        if not isinstance(ret, dict):
            raise ErroEdicaoImagem("Informe o retângulo de recorte.", status=400, codigo="retangulo_invalido")
        chaves_extras = set(ret.keys()) - {"x", "y", "largura", "altura"}
        if chaves_extras:
            raise ErroEdicaoImagem("O retângulo de recorte contém campos desconhecidos.", status=400, codigo="retangulo_invalido")
        x = _inteiro_estrito(ret.get("x"), "retangulo.x")
        y = _inteiro_estrito(ret.get("y"), "retangulo.y")
        largura = _inteiro_estrito(ret.get("largura"), "retangulo.largura")
        altura = _inteiro_estrito(ret.get("altura"), "retangulo.altura")
        if x < 0 or y < 0 or largura <= 0 or altura <= 0:
            raise ErroEdicaoImagem(
                "Coordenadas do recorte devem ser inteiros não negativos com largura e altura positivas.",
                status=400,
                codigo="retangulo_invalido",
            )
        return operacao, destino, versao.strip(), RetanguloRecorte(x=x, y=y, largura=largura, altura=altura), None

    # operacao == "girar"
    if "retangulo" in dados and dados.get("retangulo") is not None:
        raise ErroEdicaoImagem(
            "Não combine recorte e rotação na mesma operação.",
            status=400,
            codigo="campo_invalido",
        )
    graus = _inteiro_estrito(dados.get("graus"), "graus")
    if graus not in (90, 180, 270):
        raise ErroEdicaoImagem("O ângulo de rotação deve ser 90, 180 ou 270 graus.", status=400, codigo="graus_invalidos")
    return operacao, destino, versao.strip(), None, graus


@login_required
@require_http_methods(["GET", "POST"])
def api_edicao_imagem(request, foto_id: int):
    if request.method == "GET":
        if not (usuario_pode(request.user, "editar_midia") or usuario_pode(request.user, "enviar_midia")):
            return _erro_json("Você não tem permissão para editar imagens.", status=403, codigo="permissao_negada")
        try:
            previa = gerar_previa_edicao(foto_id)
        except ErroEdicaoImagem as exc:
            return _erro_json(exc.mensagem, status=exc.status, codigo=exc.codigo)
        except Exception:
            logger.exception("Erro inesperado ao gerar prévia de edição para foto %s.", foto_id)
            return _erro_json("Não foi possível preparar a prévia de edição da imagem.", status=500, codigo="erro_interno")

        resposta = HttpResponse(previa.conteudo_png, content_type="image/png")
        resposta["Cache-Control"] = "private, no-store"
        resposta["X-Foto-Largura"] = str(previa.largura_original)
        resposta["X-Foto-Altura"] = str(previa.altura_original)
        resposta["X-Foto-Versao"] = previa.versao
        return resposta

    try:
        dados = ler_json(request)
        operacao, destino, versao, retangulo, graus = _validar_payload_post(dados)
    except ValidationError as exc:
        return _erro_json(" ".join(mensagens_validacao(exc)), status=400, codigo="requisicao_invalida")
    except ErroEdicaoImagem as exc:
        return _erro_json(exc.mensagem, status=exc.status, codigo=exc.codigo)

    permissao_exigida = "editar_midia" if destino == "arquivo" else "enviar_midia"
    if not usuario_pode(request.user, permissao_exigida):
        mensagem_perm = (
            "Você não tem permissão para substituir o arquivo da foto."
            if destino == "arquivo"
            else "Você não tem permissão para salvar uma nova foto neste serviço."
        )
        return _erro_json(mensagem_perm, status=403, codigo="permissao_negada")

    try:
        foto_salva = editar_e_salvar_foto(
            foto_id=foto_id,
            operacao=operacao,
            destino=destino,
            versao_esperada=versao,
            usuario=request.user,
            retangulo=retangulo,
            graus=graus,
        )
    except ErroEdicaoImagem as exc:
        return _erro_json(exc.mensagem, status=exc.status, codigo=exc.codigo)
    except Exception:
        logger.exception("Erro inesperado ao salvar edição da foto %s.", foto_id)
        return _erro_json("Não foi possível concluir a edição da imagem.", status=500, codigo="erro_interno")

    status_http = 200 if destino == "arquivo" else 201
    return JsonResponse({"destino": destino, "foto": serializar_foto(foto_salva)}, status=status_http)
