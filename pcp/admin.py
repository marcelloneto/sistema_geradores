from django.contrib import admin

from pcp.models import (
    ApontamentoExecucao,
    Funcionario,
    ProgramacaoEtapaPCP,
    RecursoProdutivo,
    SetorProdutivo,
)


@admin.register(SetorProdutivo)
class SetorProdutivoAdmin(admin.ModelAdmin):
    list_display = ("nome", "codigo", "cor_badge", "ordem", "ativo")
    list_filter = ("ativo", "cor_badge")
    search_fields = ("nome", "codigo")
    filter_horizontal = ("processos_padrao",)
    ordering = ("ordem", "nome")


@admin.register(RecursoProdutivo)
class RecursoProdutivoAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "setor",
        "tipo_recurso",
        "capacidade_diaria_min",
        "permite_execucao_simultanea",
        "status_operacional",
        "ativo",
    )
    list_filter = ("setor", "tipo_recurso", "status_operacional", "permite_execucao_simultanea", "ativo")
    search_fields = ("nome", "codigo", "setor__nome")
    filter_horizontal = ("processos_habilitados",)
    ordering = ("setor__ordem", "ordem", "nome")


@admin.register(Funcionario)
class FuncionarioAdmin(admin.ModelAdmin):
    list_display = ("nome", "cargo", "setor_padrao", "matricula", "usuario_sistema", "ativo")
    list_filter = ("ativo", "setor_padrao", "cargo")
    search_fields = ("nome", "cargo", "matricula")
    ordering = ("nome",)


@admin.register(ProgramacaoEtapaPCP)
class ProgramacaoEtapaPCPAdmin(admin.ModelAdmin):
    list_display = (
        "etapa_rota",
        "setor",
        "recurso",
        "funcionario_responsavel",
        "quantidade_planejada",
        "prioridade",
        "ordem_fila",
        "situacao_execucao",
        "atualizado_em",
    )
    list_filter = ("situacao_execucao", "prioridade", "setor", "recurso", "funcionario_responsavel")
    search_fields = ("etapa_rota__nome", "observacoes", "motivo_bloqueio_ou_pausa")
    raw_id_fields = ("etapa_rota",)


@admin.register(ApontamentoExecucao)
class ApontamentoExecucaoAdmin(admin.ModelAdmin):
    list_display = (
        "programacao",
        "recurso",
        "funcionario",
        "tipo_evento",
        "quantidade_meta_execucao",
        "quantidade_produzida",
        "quantidade_refugo",
        "inicio_em",
        "fim_em",
        "duracao_real_min",
    )
    list_filter = ("tipo_evento", "recurso", "funcionario")
    search_fields = ("programacao__etapa_rota__nome", "observacao", "funcionario__nome", "operador__username")
    raw_id_fields = ("programacao",)
