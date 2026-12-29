from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from import_export import fields, resources
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import CharWidget, ForeignKeyWidget

from maquinas.forms_modules.maquina import PotenciaMaquinaForm
from materiais.models import (
    Condutor,
    Fita,
    Isolacao,
    Material,
    ResinaVerniz,
    SensorTemperatura,
)
from .models import (
    Cliente,
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Fornecedor,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
    PerfilUsuario,
    ResIsolamento,
    UnidadeGeradora,
    UnidadeMedida,
    Usinas,
)
from .services.dados_nominais import normalizar_numero_elementos


class FornecedorResource(resources.ModelResource):
    class Meta:
        model = Fornecedor
        import_id_fields = ("nome",)
        fields = (
            "nome",
            "identificador",
            "razao_social",
            "cnpj",
            "email",
            "telefone",
            "site",
            "observacoes",
            "ativo",
        )


@admin.register(Fornecedor)
class FornecedorAdmin(ImportExportModelAdmin):
    resource_class = FornecedorResource

    list_display = (
        "id",
        "nome",
        "identificador",
        "razao_social",
        "cnpj",
        "email",
        "telefone",
        "ativo",
        "data_registro",
    )

    list_filter = (
        "ativo",
        "data_registro",
    )

    search_fields = (
        "nome",
        "razao_social",
        "cnpj",
        "email",
        "telefone",
    )

    readonly_fields = (
        "data_registro",
        "data_atualizacao",
    )

    fieldsets = (
        ("Identificação", {
            "fields": (
                "nome",
                "identificador",
                "razao_social",
                "cnpj",
                "ativo",
            )
        }),
        ("Contato", {
            "fields": (
                "email",
                "telefone",
                "site",
            )
        }),
        ("Observações", {
            "fields": (
                "observacoes",
            )
        }),
        ("Controle", {
            "fields": (
                "data_registro",
                "data_atualizacao",
            )
        }),
    )


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nome", "localizacao", "contato_1", "data_registro")
    search_fields = ("nome", "localizacao")


class UnidadeGeradoraInline(admin.TabularInline):
    model = UnidadeGeradora
    extra = 1
    fields = (
        "nome",
        "potencia_kva",
        "tensao_kv",
        "fabricante",
        "tipo_turbina",
        "ano_operacao",
        "status",
    )


@admin.register(Usinas)
class UsinasAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nome",
        "tipo",
        "estado",
        "localizacao",
        "operadora",
        "n_maquinas",
        "potencia_total",
        "data_registro",
    )
    list_filter = ("tipo", "estado", "operadora")
    search_fields = ("nome", "codigo_ceg", "localizacao", "estado", "operadora__nome")
    readonly_fields = ("data_registro",)
    inlines = [UnidadeGeradoraInline]

    fieldsets = (
        ("Identificação", {
            "fields": (
                ("nome", "tipo"),
                ("codigo_ceg", "operadora"),
                ("localizacao", "estado"),
            )
        }),
        ("Dados Técnicos Gerais", {
            "fields": (
                ("n_maquinas", "potencia_total"),
                "capacidade_ponte_rolante_t",
            )
        }),
        ("Observações e Controle", {
            "fields": (
                "observacoes",
                "data_registro",
            )
        }),
    )


@admin.register(UnidadeGeradora)
class UnidadeGeradoraAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "usina",
        "nome",
        "potencia_kva",
        "tensao_kv",
        "fabricante",
        "tipo_turbina",
        "ano_operacao",
        "status",
    )
    list_filter = ("status", "tipo_turbina", "fabricante", "usina")
    search_fields = ("nome", "usina__nome", "fabricante")
    ordering = ("usina__nome", "nome")


@admin.register(OrdemServico)
class OrdemServicoAdmin(admin.ModelAdmin):
    list_display = ("numero", "nome", "cliente", "maquina", "tipo_servico", "localizacao", "data_registro")
    list_filter = ("cliente", "usinas", "maquina", "tipo_servico")
    search_fields = ("numero", "nome", "cliente__nome", "maquina__numero_serie", "usinas__nome", "maquinas__numero_serie")
    filter_horizontal = ("usinas", "maquinas")


@admin.register(Maquina)
class MaquinaAdmin(admin.ModelAdmin):
    form = PotenciaMaquinaForm
    list_display = (
        "id",
        "numero_serie",
        "usina",
        "unidade_geradora",
        "cliente",
        "tipo",
        "potencia_kva",
        "tensao_v",
        "corrente_a",
        "numero_polos",
        "frequencia_hz",
    )

    list_filter = (
        "tipo",
        "usina",
        "cliente",
        "frequencia_hz",
        "numero_polos",
    )

    search_fields = (
        "numero_serie",
        "unidade_geradora__nome",
        "usina__nome",
        "cliente__nome",
        "excitatriz",
    )

    fieldsets = (
        ("Identificação", {
            "fields": (
                "numero_serie",
                "usina",
                "unidade_geradora",
                "cliente",
                "tipo",
            )
        }),
        ("Dados elétricos principais", {
            "fields": (
                "potencia_valor",
                "potencia_unidade",
                "tensao_v",
                "corrente_a",
                "fator_potencia",
            )
        }),
        ("Dados mecânicos", {
            "fields": (
                "rotacao_rpm",
                "numero_polos",
                "frequencia_hz",
            )
        }),
        ("Excitatriz", {
            "fields": (
                "excitatriz",
                "tensao_excitatriz_v",
                "corrente_excitatriz_a",
            )
        }),
    )


@admin.register(UnidadeMedida)
class UnidadeMedidaAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "nome",
        "simbolo",
        "fator_base",
        "ativa",
    )

    list_filter = (
        "ativa",
    )

    search_fields = (
        "nome",
        "simbolo",
    )

    ordering = (
        "simbolo",
    )


class NumeroElementosWidget(CharWidget):
    def clean(self, value, row=None, **kwargs):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return normalizar_numero_elementos(value)


class DadosEstatorResource(resources.ModelResource):
    numero_elementos = fields.Field(
        column_name="numero_elementos", attribute="numero_elementos", widget=NumeroElementosWidget(),
    )
    maquina = fields.Field(
        column_name="maquina",
        attribute="maquina",
        widget=ForeignKeyWidget(Maquina, "numero_serie")
    )

    class Meta:
        model = DadosEstator
        import_id_fields = ("maquina",)
        fields = (
            "maquina",
            "numero_bobinas",
            "numero_condutores_por_espira",
            "cor_estator",
            "numero_espiras_por_bobina",
            "numero_series",
            "tipo_condutor",
            "numero_elementos",
            "numero_saidas",
            "numero_paralelos",
            "tipo_ligacao",
            "numero_sensores",
            "tipo_cunha",
            "passo",
            "tipo_sensor",
            "local_sensor",
            "peso_cobre_total",
            "peso_bobina",
            "area_espira",
            "comprimento_nucleo_magnetico",
            "numero_canais_ventilacao",
            "diametro_interno_nucleo",
            "diametro_externo_nucleo",
            "diametro_rotor",
            "entreferro_gerador",
        )


@admin.register(DadosEstator)
class DadosEstatorAdmin(ImportExportModelAdmin):
    resource_class = DadosEstatorResource
    list_display = (
        "id",
        "maquina",
        "tipo_bobina",
        "tipo_bobinado",
        "numero_bobinas",
        "tipo_ligacao",
        "tipo_condutor",
    )

    fieldsets = (
        ("Bobinagem / Enrolamento", {
            "fields": (
                "tipo_bobina",
                "tipo_bobinado",
                "numero_bobinas",
                "numero_condutores_por_espira",
                "numero_espiras_por_bobina",
                "numero_elementos",
                "passo",
                "tipo_condutor",
            )
        }),
        ("Configuração elétrica", {
            "fields": (
                "tipo_ligacao",
                "numero_series",
                "numero_saidas",
                "numero_paralelos",
            )
        }),
        ("Sensores", {
            "fields": (
                "numero_sensores",
                "tipo_sensor",
                "local_sensor",
            )
        }),
        ("Núcleo magnético", {
            "fields": (
                "comprimento_nucleo_magnetico",
                "numero_canais_ventilacao",
                "diametro_interno_nucleo",
                "diametro_externo_nucleo",
                "diametro_rotor",
                "entreferro_gerador",
            )
        }),
        ("Pesos, áreas e acabamento", {
            "fields": (
                "peso_cobre_total",
                "peso_bobina",
                "area_espira",
                "cor_estator",
                "tipo_cunha",
            )
        }),
    )


class DadosPerifericosResource(resources.ModelResource):
    maquina = fields.Field(
        column_name="maquina",
        attribute="maquina",
        widget=ForeignKeyWidget(Maquina, "numero_serie")
    )

    class Meta:
        model = DadosPerifericos
        import_id_fields = ("maquina",)
        fields = (
            "maquina",
            "aro_amarracao_ll",
            "aro_amarracao_lol",
            "material_aro_ll",
            "material_aro_lol",
            "calco_amarracao_inferior_ll",
            "obs_calco_amarracao_inferior_ll",
            "calco_amarracao_inferior_lol",
            "obs_calco_amarracao_inferior_lol",
            "calco_amarracao_superior_ll",
            "obs_calco_amarracao_superior_ll",
            "calco_amarracao_superior_lol",
            "obs_calco_amarracao_superior_lol",
            "material_calcos",
            "campo_eletrico",
            "densidade_corrente",
            "classe_termica_cabo",
            "tensao_cabo",
            "comprimento_cabo_interno",
            "comprimento_cabo_externo",
            "descricao_terminal",
        )


@admin.register(DadosPerifericos)
class DadosPerifericosAdmin(ImportExportModelAdmin):
    resource_class = DadosPerifericosResource

    list_display = (
        "id",
        "maquina",
        "material_aro_ll",
        "material_aro_lol",
        "material_calcos",
        "tensao_cabo",
    )

    search_fields = (
        "maquina__numero_serie",
        "material_aro_ll",
        "material_aro_lol",
        "material_calcos",
        "descricao_terminal",
    )

    fieldsets = (
        ("Máquina", {
            "fields": ("maquina",)
        }),
        ("Aro de amarração", {
            "fields": (
                ("aro_amarracao_ll", "aro_amarracao_lol"),
                ("material_aro_ll", "material_aro_lol"),
            )
        }),
        ("Calços de amarração por bobina", {
            "fields": (
                ("calco_amarracao_inferior_ll", "obs_calco_amarracao_inferior_ll", "calco_amarracao_inferior_lol", "obs_calco_amarracao_inferior_lol"),
                ("calco_amarracao_superior_ll", "obs_calco_amarracao_superior_ll", "calco_amarracao_superior_lol", "obs_calco_amarracao_superior_lol"),
                "material_calcos",
            )
        }),
        ("Cabo", {
            "fields": (
                "campo_eletrico",
                "densidade_corrente",
                "classe_termica_cabo",
                "tensao_cabo",
                "comprimento_cabo_interno",
                "comprimento_cabo_externo",
            )
        }),
        ("Terminal", {
            "fields": (
                "descricao_terminal",
            )
        }),
    )


class DadosGeometricosMaquinaResource(resources.ModelResource):
    maquina = fields.Field(
        column_name="maquina",
        attribute="maquina",
        widget=ForeignKeyWidget(Maquina, "numero_serie")
    )

    class Meta:
        model = DadosGeometricosMaquina
        import_id_fields = ("maquina",)
        fields = (
            "maquina",
            "tipo_ranhura",
            "tipo_canal",
            "ranhura_a",
            "ranhura_b",
            "ranhura_c",
            "ranhura_d",
            "ranhura_e",
            "ranhura_f",
            "folga_ranhura",
            "bobina_e",
            "bobina_f",
            "bobina_g",
            "bobina_h",
            "sobreposicao_isolante",
            "condutor_e",
            "condutor_f",
            "condutor_E_iso",
            "condutor_F_iso",
            "tipo_calco",
            "calco_a",
            "calco_b",
            "calco_c",
            "calco_d",
        )


@admin.register(DadosGeometricosMaquina)
class DadosGeometricosMaquinaAdmin(ImportExportModelAdmin):
    resource_class = DadosGeometricosMaquinaResource

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        tipo = request.POST.get("tipo_calco") if request.method == "POST" else None
        tipo = tipo or getattr(obj, "tipo_calco", "")
        tipo = {"calco1": "trapezoidal", "calco2": "hexagonal", "calco3": "retangular", "calco4": "oblongo"}.get(tipo, tipo)
        rotulos = {
            "trapezoidal": {"calco_a": "Largura da base", "calco_b": "Largura do topo", "calco_c": "Altura"},
            "hexagonal": {"calco_a": "Largura m\u00e1xima", "calco_b": "Largura das faces planas", "calco_c": "Altura"},
            "retangular": {"calco_a": "Largura", "calco_b": "Altura", "calco_c": "N\u00e3o utilizado"},
            "oblongo": {"calco_a": "Largura total", "calco_b": "Altura", "calco_c": "Raio dos extremos"},
        }
        for campo, label in rotulos.get(tipo, {}).items():
            if campo in form.base_fields:
                form.base_fields[campo].label = label
        if "calco_d" in form.base_fields:
            form.base_fields["calco_d"].label = "L (comprimento da cunha)"
        return form

    list_display = (
        "id",
        "maquina",
        "tipo_ranhura",
        "tipo_canal",
        "tipo_calco",
    )

    search_fields = (
        "maquina__numero_serie",
        "tipo_ranhura",
        "tipo_canal",
        "tipo_calco",
    )

    fieldsets = (
        ("Máquina", {
            "fields": ("maquina",)
        }),
        ("Ranhura", {
            "fields": (
                "tipo_ranhura",
                "tipo_canal",
                ("ranhura_a", "ranhura_b", "ranhura_c"),
                ("ranhura_d", "ranhura_e", "ranhura_f"),
                "folga_ranhura",
            )
        }),
        ("Seção da Bobina", {
            "fields": (
                ("bobina_e", "bobina_f"),
                ("bobina_g", "bobina_h"),
                "sobreposicao_isolante",
            )
        }),
        ("Seção do Condutor", {
            "fields": (
                ("condutor_e", "condutor_f"),
                ("condutor_E_iso", "condutor_F_iso"),
            )
        }),
        ("Seção do Calço", {
            "fields": (
                "tipo_calco",
                ("calco_a", "calco_b"),
                ("calco_c", "calco_d"),
            )
        }),
    )


class DadosConstrutivosBobinaResource(resources.ModelResource):
    maquina = fields.Field(
        column_name="maquina",
        attribute="maquina",
        widget=ForeignKeyWidget(Maquina, "numero_serie")
    )

    class Meta:
        model = DadosConstrutivosBobina
        import_id_fields = ("maquina",)
        fields = (
            "maquina",
            "croqui_g",
            "croqui_h",
            "croqui_i",
            "croqui_j",
            "croqui_k",
            "croqui_l",
            "amarracao_a1",
            "amarracao_a2",
            "amarracao_b1",
            "amarracao_b2",
            "amarracao_c1",
            "amarracao_c2",
            "amarracao_d1",
            "amarracao_d2",
            "configuracao_a1",
            "configuracao_a2",
            "configuracao_b1",
            "configuracao_b2",
            "configuracao_c1",
            "configuracao_c2",
            "configuracao_d1",
            "configuracao_d2",
            "montada_a",
            "montada_b",
            "montada_c",
            "montada_d",
            "montada_e1",
            "montada_e2",
            "montada_f",
            "montada_f_sem_isolacao",
        )


@admin.register(DadosConstrutivosBobina)
class DadosConstrutivosBobinaAdmin(ImportExportModelAdmin):
    resource_class = DadosConstrutivosBobinaResource

    list_display = (
        "id",
        "maquina",
        "croqui_g",
        "croqui_h",
        "montada_f",
    )

    search_fields = (
        "maquina__numero_serie",
    )

    fieldsets = (
        ("Máquina", {
            "fields": ("maquina",)
        }),
        ("Croqui das Bobinas", {
            "fields": (
                ("croqui_g", "croqui_h"),
                ("croqui_i", "croqui_j"),
                ("croqui_k", "croqui_l"),
            )
        }),
        ("Amarração das Bobinas", {
            "fields": (
                ("amarracao_a1", "amarracao_a2"),
                ("amarracao_b1", "amarracao_b2"),
                ("amarracao_c1", "amarracao_c2"),
                ("amarracao_d1", "amarracao_d2"),
            )
        }),
        ("Configuração das Bobinas", {
            "fields": (
                ("configuracao_a1", "configuracao_a2"),
                ("configuracao_b1", "configuracao_b2"),
                ("configuracao_c1", "configuracao_c2"),
                ("configuracao_d1", "configuracao_d2"),
            )
        }),
        ("Bobina Montada", {
            "fields": (
                ("montada_a", "montada_b"),
                ("montada_c", "montada_d"),
                ("montada_e1", "montada_e2"),
                ("montada_f", "montada_f_sem_isolacao"),
            )
        }),
    )


from django.core.exceptions import ValidationError
from materiais.services.selecao_service import (
    obter_contexto_por_campo,
    queryset_elegivel_contexto,
    validar_material_para_campo,
)


class MateriaisBobinagemRoebelResource(resources.ModelResource):
    maquina = fields.Field(
        column_name="maquina",
        attribute="maquina",
        widget=ForeignKeyWidget(Maquina, "numero_serie")
    )

    MODELS_POR_CAMPO = {
        "condutor": Condutor,
        "isolacao_panqueca": Isolacao,
        "consolidacao_condutores": ResinaVerniz,
        "massa_enchimento": ResinaVerniz,
        "isolacao_condutores": Isolacao,
        "isolacao_principal": Isolacao,
        "fita_sacrificio": Fita,
        "verniz_condutivo": ResinaVerniz,
        "fita_condutiva": Fita,
        "verniz_semicondutivo": ResinaVerniz,
        "fita_semicondutiva": Fita,
        "cadarco_fibra_vidro": Fita,
        "fita_acabamento": Fita,
        "calcos_radiais": Material,
        "calcos_tangenciais": Material,
        "conexoes": Material,
        "barramentos_ligacao": Material,
        "pavio_central": Material,
        "cunhagem": Material,
        "sensor": SensorTemperatura,
        "aros_amarracao": Material,
    }

    for campo, model_cls in MODELS_POR_CAMPO.items():
        locals()[campo] = fields.Field(
            column_name=campo,
            attribute=campo,
            widget=ForeignKeyWidget(model_cls, "codigo_material")
        )

    class Meta:
        model = MateriaisBobinagemRoebel
        import_id_fields = ("maquina",)
        fields = (
            "maquina",
            "condutor",
            "isolacao_panqueca",
            "consolidacao_condutores",
            "massa_enchimento",
            "isolacao_condutores",
            "isolacao_principal",
            "fita_sacrificio",
            "verniz_condutivo",
            "fita_condutiva",
            "verniz_semicondutivo",
            "fita_semicondutiva",
            "cadarco_fibra_vidro",
            "fita_acabamento",
            "calcos_radiais",
            "calcos_tangenciais",
            "conexoes",
            "barramentos_ligacao",
            "pavio_central",
            "cunhagem",
            "sensor",
            "aros_amarracao",
            "sobressalente_bobinas",
            "coeficiente_seguranca_bobinas",
        )

    def before_save_instance(self, instance, *args, **kwargs):
        erros = {}
        existente = (
            MateriaisBobinagemRoebel.objects.filter(pk=instance.pk).first()
            if getattr(instance, "pk", None)
            else None
        )
        campos_material = [
            (field.name, field.related_model)
            for field in MateriaisBobinagemRoebel._meta.concrete_fields
            if field.is_relation and issubclass(field.related_model, Material)
        ]
        for campo, model_cls in campos_material:
            obj_id = getattr(instance, f"{campo}_id", None)
            if not obj_id:
                continue
            atual_id = getattr(existente, f"{campo}_id", None) if existente is not None else None
            _, erro = validar_material_para_campo(
                obj_id,
                campo,
                atual_id=atual_id,
                rotulo_campo=campo,
                model_cls=model_cls if model_cls is not Material else None,
            )
            if erro:
                erros[campo] = erro
            elif model_cls is Material:
                obj = getattr(instance, campo, None)
                if obj is not None and not obj.ativo and obj_id != atual_id:
                    erros[campo] = f"{campo}: o material '{obj.nome}' está inativo e não pode ser usado como nova seleção."
        if erros:
            raise ValidationError(erros)


@admin.register(MateriaisBobinagemRoebel)
class MateriaisBobinagemRoebelAdmin(ImportExportModelAdmin):
    resource_class = MateriaisBobinagemRoebelResource

    list_display = (
        "id",
        "maquina",
        "condutor",
        "isolacao_principal",
        "verniz_condutivo",
        "fita_condutiva",
    )

    search_fields = (
        "maquina__numero_serie",
    )

    autocomplete_fields = (
        "maquina",
        "condutor",
        "isolacao_panqueca",
        "isolacao_condutores",
        "isolacao_entre_colunas",
        "isolacao_principal",
        "protecao_forma_sem_adesivo",
        "isolacao_antiaderente",
        "consolidacao_condutores",
        "massa_enchimento",
        "verniz_condutivo",
        "fita_condutiva",
        "verniz_semicondutivo",
        "fita_semicondutiva",
        "fita_sacrificio",
        "cadarco_fibra_vidro",
        "fita_acabamento",
        "pavio_central",
        "aros_amarracao",
        "calcos_radiais",
        "calcos_tangenciais",
        "conexoes",
        "barramentos_ligacao",
        "cunhagem",
        "sensor",
    )

    def get_form(self, request, obj=None, **kwargs):
        request._materiais_bobinagem_obj = obj
        try:
            return super().get_form(request, obj=obj, **kwargs)
        finally:
            if hasattr(request, "_materiais_bobinagem_obj"):
                delattr(request, "_materiais_bobinagem_obj")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        obj_atual = getattr(request, "_materiais_bobinagem_obj", None)
        atual_id = (
            getattr(obj_atual, f"{db_field.name}_id", None)
            if obj_atual is not None and obj_atual.pk
            else None
        )

        if issubclass(db_field.related_model, Material):
            contexto = obter_contexto_por_campo(db_field.name, model_cls=db_field.related_model)
            if contexto:
                kwargs["queryset"] = queryset_elegivel_contexto(
                    contexto,
                    incluir_atual_id=atual_id,
                )
            else:
                from django.db.models import Q

                filtro = Q(ativo=True) | Q(pk=atual_id) if atual_id else Q(ativo=True)
                kwargs["queryset"] = db_field.related_model.objects.filter(filtro).order_by(
                    "codigo_material", "nome"
                )

        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    fieldsets = (
        ("Máquina", {
            "fields": ("maquina",)
        }),
        ("Condutor e isolamento", {
            "fields": (
                "condutor",
                "isolacao_panqueca",
                "isolacao_condutores",
                "isolacao_entre_colunas",
                "isolacao_principal",
                "protecao_forma_sem_adesivo",
                "isolacao_antiaderente",
            )
        }),
        ("Consolidação e enchimento", {
            "fields": (
                "consolidacao_condutores",
                "massa_enchimento",
            )
        }),
        ("Sistema condutivo", {
            "fields": (
                "verniz_condutivo",
                "fita_condutiva",
            )
        }),
        ("Sistema semicondutivo", {
            "fields": (
                "verniz_semicondutivo",
                "fita_semicondutiva",
            )
        }),
        ("Acabamento e amarração", {
            "fields": (
                "fita_sacrificio",
                "cadarco_fibra_vidro",
                "fita_acabamento",
                "pavio_central",
                "aros_amarracao",
            )
        }),
        ("Componentes mecânicos/elétricos", {
            "fields": (
                "calcos_radiais",
                "calcos_tangenciais",
                "conexoes",
                "barramentos_ligacao",
                "cunhagem",
                "sensor",
            )
        }),
        ("Parâmetros de cálculo", {
            "fields": (
                "sobressalente_bobinas",
                "coeficiente_seguranca_bobinas",
            )
        }),
    )


@admin.register(ResIsolamento)
class ResIsolamentoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "maquina",
        "tensao",
        "temperatura",
        "umidade",
        "tempo",
        "res_ohmica_t",
    )

    search_fields = (
        "maquina__numero_serie",
    )

    fieldsets = (
        ("Máquina", {
            "fields": (
                "maquina",
            )
        }),
        ("Condições do ensaio", {
            "fields": (
                "tensao",
                "temperatura",
                "umidade",
                "tempo",
            )
        }),
        ("Medições fase x massa", {
            "fields": (
                "Ø01xm",
                "Ø02xm",
                "Ø03xm",
                "Ø04xm",
            )
        }),
        ("Resistência ôhmica", {
            "fields": (
                "res_ohmica_t",
                "Ø01",
                "Ø02",
                "Ø03",
            )
        }),
    )


class PerfilUsuarioInline(admin.StackedInline):
    model = PerfilUsuario
    can_delete = False
    extra = 0
    verbose_name = "Perfil, Função e Nível de Acesso"
    verbose_name_plural = "Perfil, Função e Nível de Acesso"
    fields = ("funcao", "nivel_acesso", "ativo_responsavel")


class CustomUserAdmin(BaseUserAdmin):
    inlines = (PerfilUsuarioInline,)
    list_display = (
        "username",
        "nome_completo_col",
        "funcao_col",
        "nivel_acesso_col",
        "email",
        "is_active",
        "is_staff",
        "is_superuser",
    )
    list_filter = BaseUserAdmin.list_filter + ("perfil__nivel_acesso",)
    search_fields = BaseUserAdmin.search_fields + ("perfil__funcao",)

    @admin.display(description="Nome Completo", ordering="first_name")
    def nome_completo_col(self, obj):
        return obj.get_full_name().strip() or "—"

    @admin.display(description="Função / Cargo", ordering="perfil__funcao")
    def funcao_col(self, obj):
        perfil = getattr(obj, "perfil", None)
        return perfil.funcao if (perfil and perfil.funcao) else "—"

    @admin.display(description="Nível de Acesso", ordering="perfil__nivel_acesso")
    def nivel_acesso_col(self, obj):
        perfil = getattr(obj, "perfil", None)
        return perfil.get_nivel_acesso_display() if perfil else "—"

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        perfil = PerfilUsuario.objects.filter(usuario=form.instance).first()
        if perfil:
            perfil.sincronizar_permissoes()


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, CustomUserAdmin)


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "nome_exibicao",
        "funcao",
        "nivel_acesso",
        "ativo_responsavel",
        "atualizado_em",
    )
    list_filter = ("nivel_acesso", "ativo_responsavel")
    search_fields = (
        "usuario__username",
        "usuario__first_name",
        "usuario__last_name",
        "funcao",
    )
    autocomplete_fields = ("usuario",)
