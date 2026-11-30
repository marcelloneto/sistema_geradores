from django.views import View
from django.views.generic import DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import Maquina, OrdemServico
from .models import RegistroEnsaio, DadosTensaoAplicada, DadosSurgeTest, DadosBumpTest, TipoEnsaio
from .forms import RegistroEnsaioForm, DadosTensaoAplicadaForm, DadosSurgeTestForm, DadosBumpTestForm, DadosLoopTestForm


@method_decorator(ensure_csrf_cookie, name="dispatch")
class EnsaioListView(View):
    def get(self, request):
        ensaios_qs = (
            RegistroEnsaio.objects.select_related(
                "maquina",
                "ordem_servico",
                "tipo_ensaio",
                "responsavel",
            )
            .order_by("-data_realizacao")
        )

        ensaios_data = []
        for e in ensaios_qs:
            dt_local = timezone.localtime(e.data_realizacao) if e.data_realizacao else None
            resp_nome = ""
            if e.responsavel:
                resp_nome = e.responsavel.get_full_name() or e.responsavel.username

            ensaios_data.append(
                {
                    "id": e.id,
                    "data_iso": dt_local.date().isoformat() if dt_local else "",
                    "data_sort": dt_local.isoformat() if dt_local else "",
                    "data_br": dt_local.strftime("%d/%m/%Y %H:%M") if dt_local else "",
                    "os_numero": e.ordem_servico.numero if e.ordem_servico else "",
                    "maquina_id": e.maquina_id,
                    "maquina_serie": e.maquina.numero_serie if e.maquina else "",
                    "maquina_url": reverse("maquinas:home", args=[e.maquina_id]) if e.maquina_id else None,
                    "tipo_id": e.tipo_ensaio_id,
                    "tipo_nome": e.tipo_ensaio.nome if e.tipo_ensaio else "",
                    "norma_referencia": e.tipo_ensaio.norma_referencia if e.tipo_ensaio else "",
                    "responsavel_id": e.responsavel_id,
                    "responsavel_nome": resp_nome,
                    "resultado": e.resultado_geral,
                    "resultado_display": e.get_resultado_geral_display(),
                    "observacoes": e.observacoes or "",
                    "laudo_url": e.laudo_anexo.url if e.laudo_anexo else None,
                    "detalhe_url": reverse("ensaios:detalhe", args=[e.id]),
                    "editar_url": reverse("ensaios:editar", args=[e.id]),
                    "excluir_url": reverse("ensaios:excluir", args=[e.id]),
                }
            )

        mensagens_flash = [
            {"tags": m.tags or "info", "text": str(m)}
            for m in messages.get_messages(request)
        ]

        initial_data = {
            "ensaios": ensaios_data,
            "resultados_choices": [
                {"value": cod, "label": label}
                for cod, label in RegistroEnsaio.RESULTADO_CHOICES
            ],
            "filtros_iniciais": {
                "os": request.GET.get("os", "").strip(),
                "maquina": request.GET.get("maquina", "").strip(),
                "tipo": request.GET.get("tipo", "").strip(),
                "responsavel": request.GET.get("responsavel", "").strip(),
                "data_inicio": request.GET.get("data_inicio", "").strip(),
                "data_fim": request.GET.get("data_fim", "").strip(),
            },
            "urls": {
                "portal_home": reverse("portal:home"),
                "novo_ensaio": reverse("ensaios:novo"),
            },
            "mensagens": mensagens_flash,
            "csrf_token": get_token(request),
        }

        return render(request, "ensaios/lista.html", {"initial_data": initial_data})


class EnsaioDetailView(DetailView):
    model = RegistroEnsaio
    template_name = 'ensaios/detalhe.html'
    context_object_name = 'ensaio'

class EnsaioFormMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['form_tensao'] = DadosTensaoAplicadaForm(self.request.POST, instance=getattr(self.object, 'dados_tensao_aplicada', None))
            context['form_surge'] = DadosSurgeTestForm(self.request.POST, instance=getattr(self.object, 'dados_surge_test', None))
            context['form_bump'] = DadosBumpTestForm(self.request.POST, instance=getattr(self.object, 'dados_bump_test', None))
            # Novo form do Loop Test
            context['form_loop'] = DadosLoopTestForm(self.request.POST, instance=getattr(self.object, 'dados_loop_test', None))
        else:
            context['form_tensao'] = DadosTensaoAplicadaForm(instance=getattr(self.object, 'dados_tensao_aplicada', None))
            context['form_surge'] = DadosSurgeTestForm(instance=getattr(self.object, 'dados_surge_test', None))
            context['form_bump'] = DadosBumpTestForm(instance=getattr(self.object, 'dados_bump_test', None))
            # Novo form do Loop Test
            context['form_loop'] = DadosLoopTestForm(instance=getattr(self.object, 'dados_loop_test', None))
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        ensaio = form.save()
        tipo_nome = ensaio.tipo_ensaio.nome.lower()

        # Roteador de salvamento
        if 'tensão' in tipo_nome or 'hipot' in tipo_nome:
            form_esp = context['form_tensao']
        elif 'surge' in tipo_nome:
            form_esp = context['form_surge']
        elif 'bump' in tipo_nome:
            form_esp = context['form_bump']
        elif 'loop' in tipo_nome:
            form_esp = context['form_loop']
        else:
            form_esp = None

        if form_esp and form_esp.is_valid():
            dado_especifico = form_esp.save(commit=False)
            dado_especifico.registro = ensaio
            dado_especifico.save()

        messages.success(self.request, "Ensaio salvo com sucesso!")
        return super().form_valid(form)


class EnsaioCreateView(EnsaioFormMixin, CreateView):
    model = RegistroEnsaio
    form_class = RegistroEnsaioForm
    template_name = 'ensaios/form.html'
    success_url = reverse_lazy('ensaios:lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = "Novo Registro de Ensaio"
        return context


class EnsaioUpdateView(EnsaioFormMixin, UpdateView):
    model = RegistroEnsaio
    form_class = RegistroEnsaioForm
    template_name = 'ensaios/form.html'
    success_url = reverse_lazy('ensaios:lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f"Editando Ensaio: {self.object.tipo_ensaio.nome}"
        return context

    # --- ADICIONE ESTE MÉTODO ---
    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Desabilita os campos base na página de edição para evitar inconsistências
        form.fields['maquina'].disabled = True
        form.fields['ordem_servico'].disabled = True
        form.fields['tipo_ensaio'].disabled = True
        return form


class EnsaioDeleteView(DeleteView):
    model = RegistroEnsaio
    template_name = 'ensaios/confirmar_exclusao.html'
    success_url = reverse_lazy('ensaios:lista')
    
    def form_valid(self, form):
        messages.success(self.request, "Ensaio excluído com sucesso.")
        return super().form_valid(form)

def carregar_dados_maquina_api(request):
    """
    Endpoint para alimentar o JavaScript com as OSs da Máquina 
    e os dados fixos para o Loop Test.
    """
    maquina_id = request.GET.get('maquina_id')
    
    if not maquina_id:
        return JsonResponse({'ordens': [], 'dados': {}})

    try:
        maquina = Maquina.objects.get(pk=maquina_id)
    except Maquina.DoesNotExist:
        return JsonResponse({'ordens': [], 'dados': {}})

    # Puxar as Ordens de Serviço vinculadas a essa máquina
    ordens_qs = OrdemServico.objects.filter(maquina=maquina).values('id', 'numero')
    
    # Prevenir erro caso a máquina ainda não tenha esses dados preenchidos
    dados_estator = getattr(maquina, 'dados_estator', None)
    dados_geometricos = getattr(maquina, 'dados_geometricos', None)

    # Dicionário com os dados geométricos
    dados_maquina = {
        'diam_ext': dados_estator.diametro_externo_nucleo if dados_estator else '-',
        'diam_int': dados_estator.diametro_interno_nucleo if dados_estator else '-',
        'alt_nuc': dados_estator.comprimento_nucleo_magnetico if dados_estator else '-',
        'canais': dados_estator.numero_canais_ventilacao if dados_estator else '-',
        'ranhura_a': dados_geometricos.ranhura_a if dados_geometricos else '-',
        'ranhura_d': dados_geometricos.ranhura_d if dados_geometricos else '-',
        'frequencia': getattr(maquina, 'frequencia_hz', '-'),
        'fator_potencia': getattr(maquina, 'fator_potencia', '-'),
    }

    return JsonResponse({
        'ordens': list(ordens_qs),
        'dados': dados_maquina
    })