import json
from decimal import Decimal
from urllib.parse import quote

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from calculos.calculos.compilador import CompiladorCalculos

from cadastros.models import (
    Cliente,
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
    ResIsolamento,
    TipoAcionamento,
    TipoPlanta,
    UnidadeGeradora,
    Usinas,
)
from .forms import (
    DadosBobinaForm,
    DadosEnsaiosForm,
    DadosEstatorForm,
    DadosGeometricosForm,
    DadosMaquinaForm,
    DadosPerifericosForm,
    MateriaisBobinagemRoebelForm,
    NovaMaquinaForm,
)


def _serializar_maquina(m) -> dict:
    total_os = getattr(m, "total_os", None)
    if total_os is None:
        total_os = m.ordens_servico.count()

    local_nome = m.usina.nome if (m.tipo_planta == "usina" and m.usina) else (m.unidade_fabril or "")
    tag_nome = m.tag_equipamento or (m.unidade_geradora.nome if (m.tipo_planta == "usina" and m.unidade_geradora) else "")

    return {
        "id": m.id,
        "numero_serie": m.numero_serie,
        "cliente_id": m.cliente_id,
        "cliente_nome": m.cliente.nome if m.cliente else "",
        "tipo_planta": m.tipo_planta or "usina",
        "tipo_planta_display": m.get_tipo_planta_display() if m.tipo_planta else "Usina de Geração",
        "usina_nome": m.usina.nome if m.usina else "",
        "unidade_geradora": m.unidade_geradora.nome if m.unidade_geradora else "",
        "unidade_fabril": m.unidade_fabril or "",
        "tag_equipamento": tag_nome,
        "local_instalacao": local_nome,
        "tipo_acionamento": m.tipo_acionamento or "",
        "tipo_acionamento_display": m.get_tipo_acionamento_display() if m.tipo_acionamento else "",
        "tipo": m.tipo or "",
        "tipo_display": m.get_tipo_display() if m.tipo else "",
        "potencia_kva": float(m.potencia_kva) if m.potencia_kva is not None else None,
        "tensao_v": float(m.tensao_v) if m.tensao_v is not None else None,
        "numero_polos": m.numero_polos,
        "rotacao_rpm": float(m.rotacao_rpm) if m.rotacao_rpm is not None else None,
        "total_os": total_os,
        "prontuario_url": reverse("maquinas:home", args=[m.id]),
        "os_url": reverse("maquinas:lista_os", args=[m.id]),
        "delete_url": reverse("maquinas:deletar_maquina", args=[m.id]),
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaquinaListView(View):
    def get(self, request):
        maquinas_qs = (
            Maquina.objects.select_related("cliente", "usina", "unidade_geradora")
            .annotate(total_os=Count("ordens_servico", distinct=True))
            .order_by("numero_serie")
        )
        clientes_data = list(Cliente.objects.order_by("nome").values("id", "nome"))
        usinas_data = list(Usinas.objects.order_by("nome").values("id", "nome"))

        initial_data = {
            "maquinas": [_serializar_maquina(m) for m in maquinas_qs],
            "clientes": clientes_data,
            "usinas": usinas_data,
            "tipos_planta": [
                {"value": cod, "label": label} for cod, label in TipoPlanta.choices
            ],
            "tipos_acionamento": [
                {"value": cod, "label": label} for cod, label in TipoAcionamento.choices
            ],
            "tipos_maquina": [
                {"value": cod, "label": label} for cod, label in Maquina.Tipo.choices
            ],
            "urls": {
                "portal_home": reverse("portal:home"),
                "api_criar": reverse("maquinas:api_nova_maquina"),
            },
            "csrf_token": get_token(request),
        }

        return render(request, "maquinas/lista.html", {"initial_data": initial_data})

class ListaOSView(View):
    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        ordens = (
            OrdemServico.objects.filter(Q(maquina=maquina) | Q(maquinas=maquina))
            .select_related('cliente')
            .prefetch_related('usinas', 'maquinas')
            .distinct()
            .order_by('-numero')
        )
        return render(request, 'maquinas/lista_os.html', {
            'maquina': maquina,
            'ordens': ordens
        })

class MaquinaHomeView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form_maquina': form,
            'campos_identificacao': form.obter_identificacao(),
            'campos_caracteristicas': form.obter_caracteristicas(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        form = DadosMaquinaForm(instance=maquina)
        return render(request, 'maquinas/home.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        form = DadosMaquinaForm(request.POST, instance=maquina)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados gerais da máquina atualizados com sucesso.")
            return redirect('maquinas:home', pk=maquina.id)
        return render(request, 'maquinas/home.html', self._context(maquina, form))


class EstatorView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form': form,
            'campos_bobinado': form.obter_bobinado(),
            'campos_nucleo': form.obter_nucleo(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        form = DadosEstatorForm(instance=dados)
        return render(request, 'maquinas/estator.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        form = DadosEstatorForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados do estator atualizados com sucesso.")
            return redirect('maquinas:estator', pk=maquina.id)
        return render(request, 'maquinas/estator.html', self._context(maquina, form))

class GeometricosView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form': form,
            'campos_ranhura': form.obter_ranhura(),
            'campos_bobina': form.obter_bobina(),
            'campos_condutor': form.obter_condutor(),
            'campos_calco': form.obter_calco(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        form = DadosGeometricosForm(instance=dados)
        return render(request, 'maquinas/geometricos.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        form = DadosGeometricosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados geométricos atualizados com sucesso.")
            return redirect('maquinas:geometricos', pk=maquina.id)
        return render(request, 'maquinas/geometricos.html', self._context(maquina, form))

class PerifericosView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form': form,
            'campos_aro': form.obter_aro(),
            'campos_calco': form.obter_n_calco(),
            'campos_obs_calco': form.obter_obs_calco(),
            'campos_inferior': form.obter_inferior(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        form = DadosPerifericosForm(instance=dados)
        return render(request, 'maquinas/perifericos.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        form = DadosPerifericosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados periféricos atualizados com sucesso.")
            return redirect('maquinas:perifericos', pk=maquina.id)
        return render(request, 'maquinas/perifericos.html', self._context(maquina, form))

class EnsaiosView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form': form,
            'campos_parte1': form.obter_parte1(),
            'campos_parte2': form.obter_parte2(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        form = DadosEnsaiosForm(instance=dados)
        return render(request, 'maquinas/ensaios.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        form = DadosEnsaiosForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados de ensaios atualizados com sucesso.")
            return redirect('maquinas:ensaios', pk=maquina.id)
        return render(request, 'maquinas/ensaios.html', self._context(maquina, form))

class ConstrutivosView(View):
    def _montar_secoes(self, maquina, form):
        # Lógica para descobrir o tipo de bobina a partir do Estator
        try:
            estator = DadosEstator.objects.get(maquina=maquina)
            tipo_bobina = estator.tipo_bobina or "barra_roebel"
            tipo_bobinado = estator.tipo_bobinado or "imbricado"
        except DadosEstator.DoesNotExist:
            tipo_bobina = "barra_roebel"
            tipo_bobinado = "imbricado"

        if tipo_bobina == "barra_roebel":
            img_croqui = (
                "operacao/img/croqui_roebel_ondulado.png"
                if tipo_bobinado == "ondulado"
                else "operacao/img/croqui_roebel_imbricado.png"
            )
            img_amarracao = (
                "operacao/img/amarracao_roebel_ondulado.png"
                if tipo_bobinado == "ondulado"
                else "operacao/img/amarracao_roebel_imbricado.png"
            )
            return [
                {"titulo": "Croqui — Barra de Fundo", "campos": form.obter_croqui_roebel_fundo(), "caminho_imagem": img_croqui},
                {"titulo": "Croqui — Barra de Topo", "campos": form.obter_croqui_roebel_topo(), "caminho_imagem": img_croqui},
                {"titulo": "Amarração", "campos": form.obter_amarracao(), "caminho_imagem": img_amarracao},
                {"titulo": "Configuração", "campos": form.obter_configuracao(), "caminho_imagem": "operacao/img/configuracao.png"},
                {"titulo": "Bobina Montada", "campos": form.obter_montada(), "caminho_imagem": "operacao/img/montada.png"},
            ]
        return [
            {"titulo": "Croqui", "campos": form.obter_croqui(), "caminho_imagem": "operacao/img/croqui_multiespiras.png"},
            {"titulo": "Amarração", "campos": form.obter_amarracao(), "caminho_imagem": "operacao/img/amarracao_multiespiras.png"},
            {"titulo": "Configuração", "campos": form.obter_configuracao(), "caminho_imagem": "operacao/img/configuracao.png"},
            {"titulo": "Bobina Montada", "campos": form.obter_montada(), "caminho_imagem": "operacao/img/montada.png"},
        ]

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        form = DadosBobinaForm(instance=dados)
        return render(request, 'maquinas/construtivos.html', {
            'maquina': maquina,
            'form': form,
            'secoes': self._montar_secoes(maquina, form),
        })

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        form = DadosBobinaForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados construtivos da bobina atualizados com sucesso.")
            return redirect('maquinas:construtivos', pk=maquina.id)
        return render(request, 'maquinas/construtivos.html', {
            'maquina': maquina,
            'form': form,
            'secoes': self._montar_secoes(maquina, form),
        })


class BobinagemRoebelView(View):
    def _context(self, maquina, form):
        return {
            'maquina': maquina,
            'form': form,
            'campos_condutor_isolamento': form.obter_condutor_isolamento(),
            'campos_resinas': form.obter_resinas(),
            'campos_condutivo': form.obter_condutivo(),
            'campos_semicondutivo': form.obter_semicondutivo(),
            'campos_acabamento': form.obter_acabamento(),
            'campos_componentes': form.obter_componentes(),
            'campos_parametros': form.obter_parametros(),
        }

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina)
        form = MateriaisBobinagemRoebelForm(instance=dados)
        return render(request, 'maquinas/bobinagem_roebel.html', self._context(maquina, form))

    def post(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        dados, _ = MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina)
        form = MateriaisBobinagemRoebelForm(request.POST, instance=dados)
        if form.is_valid():
            form.save()
            messages.success(request, "Materiais de bobinagem atualizados com sucesso.")
            return redirect('maquinas:bobinagem_roebel', pk=maquina.id)
        return render(request, 'maquinas/bobinagem_roebel.html', self._context(maquina, form))

class NovaMaquinaView(View):
    @transaction.atomic
    def post(self, request):
        form = NovaMaquinaForm(request.POST)
        if form.is_valid():
            # 1. Salva a nova máquina
            maquina = form.save()

            # 2. Inicializa automaticamente os registros de engenharia em branco
            DadosEstator.objects.get_or_create(maquina=maquina)
            DadosPerifericos.objects.get_or_create(maquina=maquina)
            DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
            DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
            ResIsolamento.objects.get_or_create(maquina=maquina)
            MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina)

            # 3. Redireciona DIRETAMENTE para o prontuário da máquina criada!
            return redirect('maquinas:home', pk=maquina.id)

        # Se houver erro de validação, recarrega a lista
        return redirect('maquinas:lista')

class NovaMaquinaApiView(View):
    @transaction.atomic
    def post(self, request):
        if request.content_type and "application/json" in request.content_type:
            try:
                raw = json.loads(request.body.decode("utf-8") or "{}")
                payload = {k: ("" if v is None else v) for k, v in raw.items()}
            except (ValueError, UnicodeDecodeError):
                payload = {}
        else:
            payload = request.POST.dict()

        form = NovaMaquinaForm(payload)
        if form.is_valid():
            maquina = form.save()
            DadosEstator.objects.get_or_create(maquina=maquina)
            DadosPerifericos.objects.get_or_create(maquina=maquina)
            DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
            DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
            ResIsolamento.objects.get_or_create(maquina=maquina)
            MateriaisBobinagemRoebel.objects.get_or_create(maquina=maquina)

            return JsonResponse(
                {
                    "maquina": _serializar_maquina(maquina),
                    "redirect_url": reverse("maquinas:home", args=[maquina.id]),
                    "mensagem": f"Máquina '{maquina.numero_serie}' cadastrada com sucesso.",
                },
                status=201,
            )

        erros = {campo: [str(msg) for msg in msgs] for campo, msgs in form.errors.items()}
        return JsonResponse({"errors": erros}, status=400)


class DeletarMaquinaView(View):
    def post(self, request, pk):
        # TODO: No futuro, validar permissões do usuário aqui (ex: if not request.user.has_perm(...))
        maquina = get_object_or_404(Maquina, pk=pk)
        maquina.delete()
        return redirect('maquinas:lista')

class UnidadesPorUsinaView(View):
    def get(self, request, usina_id):
        maquina_id = request.GET.get("maquina_id")
        qs = UnidadeGeradora.objects.filter(usina_id=usina_id)
        if maquina_id and maquina_id.isdigit():
            qs = qs.filter(Q(maquina__isnull=True) | Q(maquina__pk=int(maquina_id)))
        else:
            qs = qs.filter(maquina__isnull=True)
        unidades = list(qs.order_by("nome").values("id", "nome"))
        return JsonResponse({"unidades": unidades})


class IrParaCalculosView(View):
    """Redireciona para o app `calculos`, já selecionando a OS mais recente vinculada à máquina."""

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        base_url = reverse("calculos:home")
        ordem = maquina.ordens_servico.order_by("-data_registro", "-id").first()
        if ordem:
            return redirect(f"{base_url}?os={quote(ordem.numero)}")
        return redirect(base_url)


class ListagemMateriaisMaquinaApiView(View):
    """
    Compila os cálculos de engenharia da máquina e retorna em JSON somente os materiais
    escolhidos com quantidade calculada/recomendada maior que zero.
    """

    @staticmethod
    def _to_float(val) -> float:
        if val is None or val == "":
            return 0.0
        try:
            return float(val)
        except (TypeError, ValueError):
            return 0.0

    def get(self, request, pk):
        maquina = get_object_or_404(Maquina, pk=pk)
        calculos = CompiladorCalculos(maquina=maquina).executar()

        calculos_url = reverse("maquinas:ir_calculos", args=[maquina.id])

        if not calculos or calculos.get("status") != "ok":
            return JsonResponse({
                "status": calculos.get("status") if calculos else "incompleto",
                "mensagem": (
                    calculos.get("mensagem")
                    if calculos and calculos.get("mensagem")
                    else "Dados insuficientes para calcular a listagem de materiais. Verifique Estator, Geométricos, Construtivos e Bobinagem."
                ),
                "maquina_serie": maquina.numero_serie,
                "calculos_url": calculos_url,
                "itens": [],
            })

        fundo = calculos.get("fundo")
        topo = calculos.get("topo")
        base = fundo or topo
        cons = calculos.get("consolidado") or {}
        is_multiespira = bool(calculos.get("is_multiespira"))
        mat = getattr(maquina, "dados_bobinagem_roebel", None)
        coef_seg = self._to_float(getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.00")))

        itens = []

        def adicionar_item(
            categoria: str,
            aplicacao: str,
            material,
            qtd_calc,
            qtd_rec,
            unidade: str,
            complemento: str = "",
            componentes: list | None = None,
        ):
            calc_val = self._to_float(qtd_calc)
            rec_val = self._to_float(qtd_rec)
            if material is None or (calc_val <= 0 and rec_val <= 0):
                return

            comps_filtrados = []
            for comp in componentes or []:
                c_calc = self._to_float(comp.get("kg_total"))
                c_rec = self._to_float(comp.get("kg_total_margem"))
                if c_calc > 0 or c_rec > 0:
                    comps_filtrados.append({
                        "papel": comp.get("papel") or "",
                        "codigo": comp.get("codigo_material") or "",
                        "nome": comp.get("nome") or "",
                        "proporcao": self._to_float(comp.get("proporcao")),
                        "qtd_calculada": round(c_calc, 2),
                        "qtd_recomendada": round(c_rec, 2),
                        "unidade": "kg",
                    })

            itens.append({
                "categoria": categoria,
                "aplicacao": aplicacao,
                "codigo": getattr(material, "codigo_material", "") or "",
                "material_nome": getattr(material, "nome", str(material)),
                "qtd_calculada": round(calc_val, 2),
                "qtd_recomendada": round(rec_val, 2),
                "unidade": unidade,
                "complemento": complemento,
                "componentes": comps_filtrados,
            })

        def _soma_campo_lados(attr_res: str, chave: str) -> float:
            total = 0.0
            for lado in (fundo, topo):
                if lado is not None:
                    res = getattr(lado, attr_res, None) or {}
                    total += self._to_float(res.get(chave))
            return total

        # 1. CONDUTORES (Cobre)
        cond_fundo = getattr(fundo, "condutor", None) if fundo else None
        cond_topo = getattr(topo, "condutor", None) if topo else None
        if (
            not is_multiespira
            and cond_fundo is not None
            and cond_topo is not None
            and getattr(cond_fundo, "pk", None) != getattr(cond_topo, "pk", None)
        ):
            adicionar_item(
                "Condutores",
                "Condutor — Barra de Fundo",
                cond_fundo,
                getattr(fundo, "peso_cobre_total_kg", 0),
                getattr(fundo, "peso_cobre_total_margem_kg", 0),
                "kg",
                f"{getattr(fundo, 'n_barras', 0)} barras",
            )
            adicionar_item(
                "Condutores",
                "Condutor — Barra de Topo",
                cond_topo,
                getattr(topo, "peso_cobre_total_kg", 0),
                getattr(topo, "peso_cobre_total_margem_kg", 0),
                "kg",
                f"{getattr(topo, 'n_barras', 0)} barras",
            )
        else:
            cond_ref = cond_fundo or cond_topo
            rotulo_qtd = "bobinas" if is_multiespira else "barras"
            adicionar_item(
                "Condutores",
                "Condutor da Bobina" if is_multiespira else "Condutor das Barras",
                cond_ref,
                cons.get("peso_cobre_total_kg"),
                cons.get("peso_cobre_total_margem_kg"),
                "kg",
                f"{calculos.get('quantidade_barras_considerada', 0)} {rotulo_qtd}",
            )

        # 2. ISOLAMENTO E FITAS
        if base:
            res_espiras = getattr(base, "resultado_iso_espiras", None) or {}
            if res_espiras.get("calculavel"):
                rolos = int(cons.get("iso_espiras_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Isolação Entre Espiras / Panqueca",
                    res_espiras.get("material"),
                    cons.get("iso_espiras_metros_total"),
                    cons.get("iso_espiras_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_iso_princ = getattr(base, "resultado_iso_principal", None) or {}
            if res_iso_princ.get("calculavel"):
                rolos = int(cons.get("iso_principal_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Isolação Principal (Prepreg)",
                    res_iso_princ.get("material"),
                    cons.get("iso_principal_metros_total"),
                    cons.get("iso_principal_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_fita_cond = getattr(base, "resultado_fita_condutiva", None) or {}
            if res_fita_cond.get("calculavel"):
                rolos = int(cons.get("fita_condutiva_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita Condutiva (Parte Reta)",
                    res_fita_cond.get("material"),
                    cons.get("fita_condutiva_metros_total"),
                    cons.get("fita_condutiva_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_semi = getattr(base, "resultado_fita_semicondutiva", None) or {}
            if res_semi.get("calculavel"):
                rolos = int(cons.get("semicondutiva_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita Semicondutiva",
                    res_semi.get("material"),
                    cons.get("semicondutiva_metros_total"),
                    cons.get("semicondutiva_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_fibra = getattr(base, "resultado_fita_fibra_vidro", None) or {}
            if res_fibra.get("calculavel"):
                rolos = int(cons.get("fibra_vidro_rolos_total") or 0)
                adicionar_item(
                    "Isolamento & Fitas",
                    "Fita / Cadarço Fibra de Vidro",
                    res_fibra.get("material"),
                    cons.get("fibra_vidro_metros_total"),
                    cons.get("fibra_vidro_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_armalon = getattr(base, "resultado_armalon", None) or {}
            if res_armalon.get("calculavel"):
                rolos = int(_soma_campo_lados("resultado_armalon", "rolos_total_margem"))
                adicionar_item(
                    "Isolamento & Fitas",
                    "Isolação Antiaderente (Armalon)",
                    res_armalon.get("material"),
                    cons.get("armalon_metros_total"),
                    cons.get("armalon_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            res_termo = getattr(base, "resultado_termoretratil", None) or {}
            if res_termo.get("calculavel"):
                rolos = int(_soma_campo_lados("resultado_termoretratil", "rolos_total_margem"))
                adicionar_item(
                    "Isolamento & Fitas",
                    "Tubo Termorretrátil",
                    res_termo.get("material"),
                    cons.get("termoretratil_metros_total"),
                    cons.get("termoretratil_metros_margem"),
                    "m",
                    f"{rolos} rolo(s)" if rolos > 0 else "",
                )

            # 3. RESINAS, VERNIZES, MASSAS E SOLDA
            res_verniz = getattr(base, "resultado_verniz_condutivo", None) or {}
            if res_verniz.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Verniz Condutivo",
                    res_verniz.get("material"),
                    cons.get("verniz_condutivo_kg_total"),
                    cons.get("verniz_condutivo_kg_margem"),
                    "kg",
                )

            res_3004 = getattr(base, "resultado_iso_3004", None) or {}
            if res_3004.get("calculavel"):
                embs = int(cons.get("iso_3004_embalagens_margem") or 0)
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Consolidação de Condutores (Iso 3004)",
                    res_3004.get("material"),
                    cons.get("iso_3004_kg_total"),
                    cons.get("iso_3004_kg_margem"),
                    "kg",
                    f"{embs} emb." if embs > 0 else "",
                    cons.get("iso_3004_componentes"),
                )

            res_cy = getattr(base, "resultado_resina_cy", None) or {}
            if res_cy.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Resina de Impregnação (CY)",
                    res_cy.get("material"),
                    cons.get("resina_cy_kg_total"),
                    cons.get("resina_cy_kg_margem"),
                    "kg",
                    "",
                    cons.get("resina_cy_componentes"),
                )

            res_f = getattr(base, "resultado_resina_f", None) or {}
            if res_f.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Resina / Tinta de Acabamento (F)",
                    res_f.get("material"),
                    cons.get("resina_f_kg_total"),
                    cons.get("resina_f_kg_margem"),
                    "kg",
                    "",
                    cons.get("resina_f_componentes"),
                )

            res_massa = getattr(base, "resultado_massa_condutiva", None) or {}
            if res_massa.get("calculavel"):
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Massa Condutiva (A/B)",
                    res_massa.get("material"),
                    cons.get("massa_condutiva_total_kg"),
                    cons.get("massa_condutiva_total_margem"),
                    "kg",
                    "",
                    cons.get("massa_condutiva_componentes"),
                )

            res_solda = getattr(base, "resultado_silfoscoper", None) or {}
            if res_solda.get("calculavel"):
                v_calc = int(cons.get("silfoscoper_varetas_total") or 0)
                v_rec = int(cons.get("silfoscoper_varetas_margem") or 0)
                adicionar_item(
                    "Resinas, Tintas & Solda",
                    "Vareta de Solda / Brasagem",
                    res_solda.get("material"),
                    cons.get("silfoscoper_kg_total"),
                    cons.get("silfoscoper_kg_margem"),
                    "kg",
                    f"{v_rec} un. (calc.: {v_calc} un.)" if (v_rec > 0 or v_calc > 0) else "",
                )

        return JsonResponse({
            "status": "ok",
            "maquina_serie": maquina.numero_serie,
            "tipo": calculos.get("tipo") or "",
            "quantidade_barras": int(calculos.get("quantidade_barras_considerada") or 0),
            "rotulo_unidade": "bobinas" if is_multiespira else "barras",
            "coeficiente_seguranca": round(coef_seg, 2),
            "calculos_url": calculos_url,
            "total_itens": len(itens),
            "itens": itens,
        })