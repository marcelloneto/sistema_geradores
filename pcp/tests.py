import json

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from cadastros.models import Cliente, OrdemServico as OrdemServicoCadastros
from organizador.models import (
    BaseTempoProcesso,
    Conjunto,
    EtapaRotaItem,
    Item,
    ModoFornecimentoItem,
    OrdemServico,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    Subconjunto,
    TipoExecucaoProcesso,
)
from pcp.models import (
    ApontamentoExecucao,
    Funcionario,
    ProgramacaoEtapaPCP,
    RecursoProdutivo,
    SetorProdutivo,
    SituacaoExecucaoPCP,
    StatusOperacionalRecurso,
)
from pcp.services import (
    alocar_ou_atualizar_programacao,
    alterar_status_recurso,
    atualizar_funcionario,
    concluir_execucao,
    construir_contexto_pcp,
    criar_funcionario,
    iniciar_execucao,
    pausar_execucao,
    reabrir_execucao,
)


class PcpModuleTests(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="pcp_staff",
            password="123",
            is_staff=True,
            first_name="Carlos",
            last_name="PCP",
        )
        self.viewer_user = User.objects.create_user(
            username="consulta_user",
            password="123",
            is_staff=False,
        )

        self.cliente = Cliente.objects.create(nome="Usina Teste PCP")
        self.os_cad = OrdemServicoCadastros.objects.create(
            numero="9901.001",
            nome="Reforma Rotor 9901",
            cliente=self.cliente,
        )
        self.os_org = OrdemServico(ordem_cadastros=self.os_cad)
        self.os_org._skip_fs_sync = True
        self.os_org.save()
        self.conjunto = Conjunto.objects.create(
            os=self.os_org,
            acronimo_vv="01",
            titulo_1="Rotor",
            criado_por="teste",
        )
        self.subconjunto = Subconjunto.objects.create(
            conjunto=self.conjunto,
            acronimo_uu="01",
            titulo_2="Eixo Principal",
            criado_por="teste",
        )
        self.item = Item.objects.create(
            subconjunto=self.subconjunto,
            acronimo_tt="01",
            titulo_3="Bucha de Apoio",
            criado_por="teste",
        )

        self.proc_torneamento = ProcessoFabricacao.objects.get(codigo="torneamento")
        self.proc_fresagem = ProcessoFabricacao.objects.get(codigo="fresagem")
        self.proc_impregnacao = ProcessoFabricacao.objects.get(codigo="impregnacao_verniz")

        self.rota_item = RotaProcessoItem.objects.create(
            item=self.item,
            ordem_servico=self.os_org,
            modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS,
            quantidade_referencia=2,
        )
        self.etapa1 = EtapaRotaItem.objects.create(
            rota=self.rota_item,
            processo_catalogo=self.proc_torneamento,
            ordem=1,
            nome="Torneamento",
            tempo_estimado_min=60,
            base_tempo=BaseTempoProcesso.UNIDADE,
            tipo_execucao=TipoExecucaoProcesso.INTERNA,
        )
        self.etapa2 = EtapaRotaItem.objects.create(
            rota=self.rota_item,
            processo_catalogo=self.proc_fresagem,
            ordem=2,
            nome="Fresagem de Rasgo",
            tempo_estimado_min=45,
            base_tempo=BaseTempoProcesso.LOTE,
            tipo_execucao=TipoExecucaoProcesso.INTERNA,
        )

        # Item comprado pronto não deve aparecer na carteira PCP
        self.item_comprado = Item.objects.create(
            subconjunto=self.subconjunto,
            acronimo_tt="02",
            titulo_3="Rolamento Comprado",
            criado_por="teste",
        )
        self.rota_comprado = RotaProcessoItem.objects.create(
            item=self.item_comprado,
            ordem_servico=self.os_org,
            modo_fornecimento=ModoFornecimentoItem.COMPRADO_PRONTO,
            quantidade_referencia=2,
        )

        self.torno_cnc = RecursoProdutivo.objects.get(codigo="torno_cnc_01")
        self.estufa = RecursoProdutivo.objects.get(codigo="estufa_cura_01")

    def test_carga_inicial_setores_e_recursos(self):
        self.assertGreaterEqual(SetorProdutivo.objects.count(), 9)
        self.assertGreaterEqual(RecursoProdutivo.objects.count(), 20)
        self.assertTrue(
            self.torno_cnc.processos_habilitados.filter(codigo="torneamento").exists()
        )
        self.assertTrue(self.estufa.permite_execucao_simultanea)
        self.assertFalse(self.torno_cnc.permite_execucao_simultanea)

    def test_contexto_pcp_calcula_tempos_e_prerequisito(self):
        ctx = construir_contexto_pcp(user=self.staff_user)
        etapas_map = {e["etapa_id"]: e for e in ctx["etapas"]}

        self.assertIn(self.etapa1.id, etapas_map)
        self.assertIn(self.etapa2.id, etapas_map)
        self.assertEqual(etapas_map[self.etapa1.id]["tempo_previsto_total_min"], 120)  # 60 * 2
        self.assertEqual(etapas_map[self.etapa2.id]["tempo_previsto_total_min"], 45)  # lote
        self.assertFalse(etapas_map[self.etapa1.id]["etapa_anterior_pendente"])
        self.assertTrue(etapas_map[self.etapa2.id]["etapa_anterior_pendente"])
        self.assertIn(self.torno_cnc.id, etapas_map[self.etapa1.id]["recursos_sugeridos_ids"])

    def test_fluxo_completo_alocacao_execucao_pausa_conclusao_e_sincronia(self):
        prog = alocar_ou_atualizar_programacao(
            etapa_id=self.etapa1.id,
            payload={
                "recurso_id": self.torno_cnc.id,
                "prioridade": "alta",
                "ordem_fila": 10,
            },
            user=self.staff_user,
        )
        self.assertEqual(prog.setor_id, self.torno_cnc.setor_id)
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.PROGRAMADA)

        # Iniciar execução -> sincroniza Engenharia para EM_ANDAMENTO
        prog, ap1 = iniciar_execucao(etapa_id=self.etapa1.id, user=self.staff_user)
        self.etapa1.refresh_from_db()
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.EM_EXECUCAO)
        self.assertEqual(self.etapa1.status, StatusEtapaProcesso.EM_ANDAMENTO)
        self.assertIsNone(ap1.fim_em)

        # Não deve permitir outra etapa simultânea no Torno CNC 01
        with self.assertRaises(ValidationError):
            iniciar_execucao(
                etapa_id=self.etapa2.id,
                recurso_id=self.torno_cnc.id,
                user=self.staff_user,
            )

        # Não deve permitir colocar em manutenção enquanto há apontamento ativo
        with self.assertRaises(ValidationError):
            alterar_status_recurso(
                recurso_id=self.torno_cnc.id,
                status_operacional=StatusOperacionalRecurso.MANUTENCAO,
                user=self.staff_user,
            )

        # Pausar com motivo -> encerra apontamento aberto
        prog = pausar_execucao(
            etapa_id=self.etapa1.id,
            motivo="Troca de inserto",
            bloquear=False,
            user=self.staff_user,
        )
        ap1.refresh_from_db()
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.PAUSADA)
        self.assertIsNotNone(ap1.fim_em)

        # Retomar e concluir -> sincroniza Engenharia para CONCLUIDA
        iniciar_execucao(etapa_id=self.etapa1.id, user=self.staff_user)
        prog = concluir_execucao(etapa_id=self.etapa1.id, observacao="OK dimensional", user=self.staff_user)
        self.etapa1.refresh_from_db()
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.CONCLUIDA)
        self.assertEqual(self.etapa1.status, StatusEtapaProcesso.CONCLUIDA)
        self.assertEqual(ApontamentoExecucao.objects.filter(programacao=prog, fim_em__isnull=True).count(), 0)

        # Agora etapa2 não tem mais pré-requisito pendente
        ctx = construir_contexto_pcp(user=self.staff_user)
        et2 = next(e for e in ctx["etapas"] if e["etapa_id"] == self.etapa2.id)
        self.assertFalse(et2["etapa_anterior_pendente"])

        # Reabrir etapa1 -> sincroniza Engenharia para EM_ANDAMENTO
        prog = reabrir_execucao(etapa_id=self.etapa1.id, user=self.staff_user)
        self.etapa1.refresh_from_db()
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.PROGRAMADA)
        self.assertEqual(self.etapa1.status, StatusEtapaProcesso.EM_ANDAMENTO)

    def test_recurso_simultaneo_permite_multiplas_etapas_em_execucao(self):
        iniciar_execucao(etapa_id=self.etapa1.id, recurso_id=self.estufa.id, user=self.staff_user)
        iniciar_execucao(etapa_id=self.etapa2.id, recurso_id=self.estufa.id, user=self.staff_user)
        self.assertEqual(
            ApontamentoExecucao.objects.filter(recurso=self.estufa, fim_em__isnull=True).count(),
            2,
        )

    def test_views_e_permissoes_pcp(self):
        client = Client()
        client.force_login(self.viewer_user)

        resp_html = client.get(reverse("pcp:painel"))
        self.assertEqual(resp_html.status_code, 200)

        resp_api = client.get(reverse("pcp:api_painel"))
        self.assertEqual(resp_api.status_code, 200)
        self.assertTrue(resp_api.json()["success"])

        # Usuário comum sem permissão de PCP recebe 403 ao programar
        resp_forbidden = client.post(
            reverse("pcp:api_programar_etapa", args=[self.etapa1.id]),
            data=json.dumps({"recurso_id": self.torno_cnc.id}),
            content_type="application/json",
        )
        self.assertEqual(resp_forbidden.status_code, 403)

        # Staff consegue programar e iniciar via API
        client.force_login(self.staff_user)
        resp_ok = client.post(
            reverse("pcp:api_programar_etapa", args=[self.etapa1.id]),
            data=json.dumps({"recurso_id": self.torno_cnc.id, "prioridade": "urgente"}),
            content_type="application/json",
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertTrue(resp_ok.json()["success"])
        self.assertEqual(
            ProgramacaoEtapaPCP.objects.get(etapa_rota=self.etapa1).prioridade,
            "urgente",
        )

    def test_cadastro_funcionario_e_vinculo_na_execucao(self):
        setor_usinagem = SetorProdutivo.objects.get(codigo="usinagem")
        func = criar_funcionario(
            {
                "nome": "João da Silva",
                "cargo": "Torneiro CNC",
                "matricula": "0142",
                "setor_padrao_id": setor_usinagem.id,
            },
            user=self.staff_user,
        )
        self.assertEqual(func.nome, "João da Silva")
        self.assertEqual(func.cargo, "Torneiro CNC")

        iniciar_execucao(
            etapa_id=self.etapa1.id,
            recurso_id=self.torno_cnc.id,
            funcionario_id=func.id,
            user=self.staff_user,
        )
        ctx = construir_contexto_pcp(user=self.staff_user)
        func_ctx = next(f for f in ctx["funcionarios"] if f["id"] == func.id)
        self.assertEqual(len(func_ctx["em_execucao_agora"]), 1)
        self.assertEqual(func_ctx["em_execucao_agora"][0]["recurso_id"], self.torno_cnc.id)

        atualizar_funcionario(func.id, {"cargo": "Torneiro CNC Sênior", "ativo": False}, user=self.staff_user)
        func.refresh_from_db()
        self.assertEqual(func.cargo, "Torneiro CNC Sênior")
        self.assertFalse(func.ativo)

        # API endpoints de funcionários
        client = Client()
        client.force_login(self.staff_user)
        resp = client.post(
            reverse("pcp:api_criar_funcionario"),
            data=json.dumps({"nome": "Maria Souza", "cargo": "Bobinadora"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Funcionario.objects.filter(nome="Maria Souza", cargo="Bobinadora").exists())

    def test_controle_quantidade_parcial_recalcula_carga_e_segmentos_visuais(self):
        # Ajusta planejamento para 10 tirantes (60 min/un. = 600 min totais)
        alocar_ou_atualizar_programacao(
            etapa_id=self.etapa1.id,
            payload={
                "recurso_id": self.torno_cnc.id,
                "quantidade_planejada": 10,
            },
            user=self.staff_user,
        )

        # Inicia sequência para fabricar 10
        iniciar_execucao(
            etapa_id=self.etapa1.id,
            quantidade_meta_execucao=10,
            user=self.staff_user,
        )
        # Pausa após produzir 4 peças boas e 1 refugo -> faltam 6 peças (360 min restantes)
        pausar_execucao(
            etapa_id=self.etapa1.id,
            motivo="Fim de turno",
            quantidade_produzida=4,
            quantidade_refugo=1,
            user=self.staff_user,
        )

        ctx = construir_contexto_pcp(user=self.staff_user)
        et1 = next(e for e in ctx["etapas"] if e["etapa_id"] == self.etapa1.id)
        self.assertEqual(et1["quantidade_planejada"], 10)
        self.assertEqual(et1["quantidade_produzida_total"], 4)
        self.assertEqual(et1["quantidade_refugo_total"], 1)
        self.assertEqual(et1["quantidade_restante"], 6)
        self.assertEqual(et1["percentual_quantidade"], 40.0)
        self.assertEqual(et1["tempo_previsto_total_min"], 600)
        self.assertEqual(et1["tempo_previsto_restante_min"], 360)

        # Recurso reflete carga restante proporcional e segmento visual 4/10
        setor_usinagem = next(s for s in ctx["setores"] if s["codigo"] == "usinagem")
        torno_ctx = next(r for r in setor_usinagem["recursos"] if r["id"] == self.torno_cnc.id)
        self.assertEqual(torno_ctx["carga_programada_min"], 360)
        self.assertEqual(len(torno_ctx["segmentos_fila"]), 1)
        self.assertEqual(torno_ctx["segmentos_fila"][0]["quantidade_produzida"], 4)
        self.assertEqual(torno_ctx["segmentos_fila"][0]["quantidade_planejada"], 10)

        # Retoma e conclui as 6 restantes -> 10/10 e concluída na Engenharia
        iniciar_execucao(etapa_id=self.etapa1.id, user=self.staff_user)
        concluir_execucao(etapa_id=self.etapa1.id, quantidade_produzida=6, user=self.staff_user)
        ctx2 = construir_contexto_pcp(user=self.staff_user)
        et1_final = next(e for e in ctx2["etapas"] if e["etapa_id"] == self.etapa1.id)
        self.assertEqual(et1_final["quantidade_produzida_total"], 10)
        self.assertEqual(et1_final["quantidade_restante"], 0)
        self.assertEqual(et1_final["percentual_quantidade"], 100.0)
        self.assertEqual(et1_final["status_engenharia"], StatusEtapaProcesso.CONCLUIDA)

    def test_reabrir_status_no_organizador_volta_a_exibir_etapa_aberta_no_pcp(self):
        from organizador.services.processos_service import atualizar_etapa_rota_entidade

        alocar_ou_atualizar_programacao(
            etapa_id=self.etapa1.id,
            payload={"recurso_id": self.torno_cnc.id},
            user=self.staff_user,
        )
        iniciar_execucao(etapa_id=self.etapa1.id, user=self.staff_user)
        concluir_execucao(etapa_id=self.etapa1.id, user=self.staff_user)

        prog = ProgramacaoEtapaPCP.objects.get(etapa_rota=self.etapa1)
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.CONCLUIDA)

        # Usuário retorna o status da etapa no Organizador de Concluída -> Em andamento
        atualizar_etapa_rota_entidade(
            "item",
            self.item,
            self.etapa1.id,
            {"status": StatusEtapaProcesso.EM_ANDAMENTO},
            user=self.staff_user,
        )

        prog.refresh_from_db()
        self.assertEqual(prog.situacao_execucao, SituacaoExecucaoPCP.PROGRAMADA)

        ctx = construir_contexto_pcp(user=self.staff_user)
        et1 = next(e for e in ctx["etapas"] if e["etapa_id"] == self.etapa1.id)
        self.assertEqual(et1["situacao_execucao"], SituacaoExecucaoPCP.PROGRAMADA)
        self.assertEqual(et1["status_engenharia"], StatusEtapaProcesso.EM_ANDAMENTO)

    def test_etapa_terceiros_usa_prazo_em_dias_uteis_e_sugere_retorno_no_pcp(self):
        from datetime import date

        alivio = ProcessoFabricacao.objects.get(codigo="alivio_tensoes")
        self.assertEqual(alivio.prazo_padrao_dias, 5)
        self.assertIsNone(alivio.tempo_padrao_min)
        self.assertEqual(alivio.base_tempo_padrao, BaseTempoProcesso.LOTE)

        etapa_terc = EtapaRotaItem.objects.create(
            rota=self.rota_item,
            processo_catalogo=alivio,
            ordem=3,
            nome="Alívio de Tensões Externo",
            tipo_execucao=TipoExecucaoProcesso.TERCEIROS,
            prazo_estimado_dias=5,
        )
        self.assertIsNone(etapa_terc.tempo_estimado_min)
        self.assertEqual(etapa_terc.base_tempo, BaseTempoProcesso.LOTE)

        # Quinta-feira 2026-12-10 + 5 dias úteis = Quinta-feira 2026-12-17 (pula sáb/dom)
        prog = alocar_ou_atualizar_programacao(
            etapa_id=etapa_terc.id,
            payload={"data_inicio_prevista": "2026-12-10"},
            user=self.staff_user,
        )
        self.assertEqual(prog.data_inicio_prevista, date(2026, 12, 10))
        self.assertEqual(prog.data_fim_prevista, date(2026, 12, 17))

        ctx = construir_contexto_pcp(user=self.staff_user)
        et_ctx = next(e for e in ctx["etapas"] if e["etapa_id"] == etapa_terc.id)
        self.assertEqual(et_ctx["prazo_estimado_dias"], 5)
        self.assertEqual(et_ctx["tempo_previsto_total_min"], 0)
