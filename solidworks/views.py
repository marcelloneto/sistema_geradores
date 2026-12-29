from functools import partial

from django.contrib.auth.decorators import login_required, permission_required
from django.db import DatabaseError
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from portal.projetos.contexto import maquina_inicial

from .catalogo import contextos_do_projeto, desenhos_do_projeto, projetos_disponiveis
from .etapas import montar_etapa, validar_pecas
from .forms import ModeloCADForm
from .geracao import GeracaoIncompleta, gerar_modelo
from .historico import registrar_geracao
from .models import GeracaoCAD
from .piloto import NUMERO_OS, SERIE_PILOTO, medidas_do_projeto


@login_required
@permission_required("cadastros.change_maquina", raise_exception=True)
@require_http_methods(["GET", "POST"])
def piloto_roebel(request, ordem_projeto=None):
    projetos = projetos_disponiveis()
    projeto_id = request.GET.get("projeto")
    if ordem_projeto:
        projeto = projetos.filter(ordem_cadastros_id=ordem_projeto.pk).order_by("pk").first()
        tem_acervo = ordem_projeto.documentos_organizador.exists() if projeto is None else True
        projetos = ()
    else:
        projetos = list(projetos)
        if projeto_id is None:
            projeto = next((item for item in projetos if item.numero_os == NUMERO_OS), None)
        else:
            projeto = next((item for item in projetos if str(item.pk) == projeto_id), None)
    maquinas = contextos_do_projeto(projeto)
    maquina_id = request.GET.get("maquina")
    piloto = next((item for pk, item in maquinas.items() if str(pk) == maquina_id), None)
    if piloto is None and maquina_id is None:
        if len(maquinas) == 1:
            piloto = next(iter(maquinas.values()))
        elif ordem_projeto:
            inicial = maquina_inicial(ordem_projeto, [item.maquina for item in maquinas.values()])
            piloto = maquinas.get(inicial.pk) if inicial is not None else None
        elif projeto is not None and projeto.numero_os == NUMERO_OS:
            piloto = next((item for item in maquinas.values() if item.maquina.numero_serie == SERIE_PILOTO), None)

    contexto = {
        "projetos": projetos, "projeto": projeto, "maquinas": maquinas.values(), "piloto": piloto,
    }
    if ordem_projeto:
        contexto["ordem_projeto"] = ordem_projeto
        if projeto is None:
            contexto["mensagem_projeto"] = (
                "Esta OS ainda não possui máquinas vinculadas."
                if tem_acervo else "Esta OS ainda não possui um acervo cadastrado no Organizador."
            )
    if projeto is not None:
        contexto["historico"] = GeracaoCAD.objects.filter(projeto=projeto).prefetch_related("configuracoes")[:15]
    if piloto is None:
        return render(request, "solidworks/piloto.html", contexto)

    dados = request.POST if request.method == "POST" else None
    avisos_medidas = []
    form = ModeloCADForm(
        dados, modelo=piloto.modelo, barras_iguais=piloto.barras_iguais,
        medidas=medidas_do_projeto(piloto.maquina, piloto.modelo, avisos=avisos_medidas),
    )
    contexto.update(
        form=form,
        avisos_medidas=avisos_medidas,
        opcoes_modelos=[form[f"gerar_{item.chave}"] for item in form.opcoes],
    )
    acao = request.POST.get("acao")
    if acao in {"propriedades", "gerar"} and form.is_valid():
        _processar_etapa(request, piloto, form, contexto, acao)
    return render(request, "solidworks/piloto.html", contexto)


def _processar_etapa(request, piloto, form, contexto, acao):
    try:
        desenhos = desenhos_do_projeto(piloto.projeto)
        selecionados = form.modelos_selecionados()
        gerar = acao == "gerar"
        token = request.POST.get("configuracoes")
        if gerar and not token:
            raise GeracaoIncompleta("Revise as medidas antes de gerar os modelos.")
        grupos, token = montar_etapa(
            selecionados, desenhos, piloto, dados=request.POST if gerar else None, token=token if gerar else None,
        )
        contexto.update(grupos_propriedades=grupos, token_configuracoes=token, desenhos=desenhos)
        if gerar and (pecas := validar_pecas(grupos, desenhos)) is not None:
            contexto["modelo"] = gerar_modelo(
                piloto.pasta, piloto.nome_usina, form.valores_equacoes(),
                modelo=piloto.modelo, modelos=selecionados, barras_iguais=piloto.barras_iguais,
                pecas=pecas, numero_os=piloto.ordem.numero,
                ao_gravar=partial(registrar_geracao, piloto, request.user, pecas=pecas),
            )
            contexto.pop("grupos_propriedades", None)
    except FileExistsError:
        form.add_error(None, "Já existe um arquivo com o nome informado.")
    except GeracaoIncompleta as exc:
        form.add_error(None, str(exc))
    except OSError:
        form.add_error(None, "Não foi possível gravar na pasta da OS. Verifique se ela está acessível.")
    except DatabaseError:
        form.add_error(None, "Não foi possível registrar a geração no histórico. Tente novamente.")
