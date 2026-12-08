import json

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from cadastros.models import Cliente, OrdemServico as OrdemServicoCadastros
from organizador.models import (
    BaseTempoProcesso,
    Conjunto,
    DocumentoItem,
    EtapaModeloRota,
    EtapaRotaItem,
    Item,
    ModeloRotaProcesso,
    ModoFornecimentoItem,
    OrdemServico,
    ProcessoFabricacao,
    RotaProcessoItem,
    StatusEtapaProcesso,
    Subconjunto,
    TipoAplicacaoModeloRota,
    TipoExecucaoProcesso,
    TipoItemProjetoProcesso,
)

User = get_user_model()


class ProcessosFabricacaoItemTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="eng_proc", password="Teste@2026")
        self.staff_user = User.objects.create_user(
            username="coord_proc",
            password="Teste@2026",
            is_staff=True,
        )

        self.cliente = Cliente.objects.create(nome="Cliente Processos")
        self.os_cad = OrdemServicoCadastros.objects.create(
            numero="9997.01-2026",
            nome="OS Gerador Rotor",
            cliente=self.cliente,
        )
        self.os_obj = OrdemServico.objects.create(
            ordem_cadastros=self.os_cad,
            descricao="OS Gerador Rotor",
            criado_por="eng_proc",
        )
        self.os_cad_outra = OrdemServicoCadastros.objects.create(
            numero="9997.02-2026",
            nome="Outra OS",
            cliente=self.cliente,
        )
        self.os_outra = OrdemServico.objects.create(
            ordem_cadastros=self.os_cad_outra,
            descricao="Outra OS",
            criado_por="eng_proc",
        )

        self.conj = Conjunto.objects.create(
            os=self.os_obj, acronimo_vv="01", titulo_1="Rotor", criado_por="eng_proc"
        )
        self.sub = Subconjunto.objects.create(
            conjunto=self.conj, acronimo_uu="01", titulo_2="Conjunto Rotativo", criado_por="eng_proc"
        )
        self.item_rotor = Item.objects.create(
            subconjunto=self.sub, acronimo_tt="01", titulo_3="Rotor Completo", criado_por="eng_proc"
        )
        self.item_eixo = Item.objects.create(
            subconjunto=self.sub, acronimo_tt="02", titulo_3="Eixo Principal", criado_por="eng_proc"
        )
        self.doc_dt = DocumentoItem.objects.create(
            item=self.item_rotor, tipo_documento="DT", criado_por="eng_proc"
        )
        self.doc_mc = DocumentoItem.objects.create(
            item=self.item_rotor, tipo_documento="MC", criado_por="eng_proc"
        )

    def test_catalogo_inicial_processos_carregado_por_migracao(self):
        codigos_esperados = {
            "corte",
            "torneamento",
            "fresagem",
            "furacao",
            "retifica",
            "dobra_conformacao",
            "solda_brasagem",
            "solda_mig_mag",
            "solda_tig",
            "solda_eletrodo",
            "montagem_mecanica",
            "usinagem_pos_montagem",
            "bobinagem",
            "isolamento_eletrico",
            "impregnacao_verniz",
            "balanceamento_rotor",
            "pintura_acabamento",
            "tratamento_superficial",
            "inspecao_dimensional",
            "testes_eletricos",
        }
        codigos_banco = set(ProcessoFabricacao.objects.filter(ativo=True).values_list("codigo", flat=True))
        self.assertTrue(codigos_esperados.issubset(codigos_banco))
        self.assertGreaterEqual(len(codigos_banco), 20)

    def test_vinculo_pertence_a_estrutura_nao_ao_documento_e_valida_projeto(self):
        from organizador.views.os import _serializar_conjuntos_os

        self.client.force_login(self.user)

        # 1) Janela de documento (Status & Arquivos) NÃO expõe mais aba/URLs de Processos
        resp_dt = self.client.get(
            reverse("organizador:gerenciar_documento_arquivos", args=[self.doc_dt.id]) + "?format=json",
            HTTP_ACCEPT="application/json",
        )
        resp_mc = self.client.get(
            reverse("organizador:gerenciar_documento_arquivos", args=[self.doc_mc.id]) + "?format=json",
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resp_dt.status_code, 200)
        self.assertEqual(resp_mc.status_code, 200)
        self.assertNotIn("processos_resumo", resp_dt.json()["data"])
        self.assertNotIn("processos_obter", resp_dt.json()["data"]["urls"])
        self.assertNotIn("processos_obter", resp_mc.json()["data"]["urls"])

        # 2) Árvore do projeto expõe processos_url em Conjunto, Subconjunto e Item, sem criar rotas fictícias
        arvore = _serializar_conjuntos_os(self.os_obj)
        conj_node = arvore[0]
        sub_node = conj_node["subconjuntos"][0]
        item_node = next(i for i in sub_node["itens"] if i["id"] == self.item_rotor.id)

        self.assertEqual(
            conj_node["processos_url"],
            reverse("organizador:obter_processos_entidade", args=["conjunto", self.conj.id]),
        )
        self.assertEqual(
            sub_node["processos_url"],
            reverse("organizador:obter_processos_entidade", args=["subconjunto", self.sub.id]),
        )
        self.assertEqual(
            item_node["processos_url"],
            reverse("organizador:obter_processos_entidade", args=["item", self.item_rotor.id]),
        )
        # Itens sem rota continuam sem rota fictícia no banco nem na serialização
        self.assertIsNone(conj_node["processos_resumo"])
        self.assertIsNone(sub_node["processos_resumo"])
        self.assertIsNone(item_node["processos_resumo"])
        self.assertEqual(RotaProcessoItem.objects.count(), 0)

        # 3) Tentar vincular OS divergente deve falhar com 400
        resp_os_errada = self.client.post(
            reverse("organizador:salvar_config_rota_entidade", args=["item", self.item_rotor.id]),
            data=json.dumps(
                {
                    "modo_fornecimento": ModoFornecimentoItem.COM_PROCESSOS,
                    "ordem_servico_id": self.os_outra.id,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_os_errada.status_code, 400)
        self.assertFalse(resp_os_errada.json()["success"])

    def test_rotas_independentes_entre_montagem_pai_e_itens_filhos(self):
        self.client.force_login(self.user)
        proc_bal = ProcessoFabricacao.objects.get(codigo="balanceamento_rotor")
        proc_torno = ProcessoFabricacao.objects.get(codigo="torneamento")

        # Cria etapa no Conjunto (montagem pai)
        r_conj = self.client.post(
            reverse("organizador:criar_etapa_rota_entidade", args=["conjunto", self.conj.id]),
            data=json.dumps(
                {
                    "processo_catalogo_id": proc_bal.id,
                    "nome": "Balanceamento do Conjunto Rotor",
                    "tempo_estimado_min": 180,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_conj.status_code, 201)

        # Cria etapa independente no Item filho (peça)
        r_item = self.client.post(
            reverse("organizador:criar_etapa_rota_entidade", args=["item", self.item_eixo.id]),
            data=json.dumps(
                {
                    "processo_catalogo_id": proc_torno.id,
                    "nome": "Torneamento do Eixo",
                    "tempo_estimado_min": 60,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_item.status_code, 201)

        # Verifica independência total entre Conjunto, Subconjunto (sem rota) e Item filho
        g_conj = self.client.get(reverse("organizador:obter_processos_entidade", args=["conjunto", self.conj.id]))
        g_sub = self.client.get(reverse("organizador:obter_processos_entidade", args=["subconjunto", self.sub.id]))
        g_item = self.client.get(reverse("organizador:obter_processos_entidade", args=["item", self.item_eixo.id]))

        self.assertEqual(len(g_conj.json()["data"]["rota"]["etapas"]), 1)
        self.assertEqual(g_conj.json()["data"]["rota"]["etapas"][0]["nome"], "Balanceamento do Conjunto Rotor")
        self.assertFalse(g_sub.json()["data"]["rota"]["tem_rota_salva"])
        self.assertEqual(len(g_sub.json()["data"]["rota"]["etapas"]), 0)
        self.assertEqual(len(g_item.json()["data"]["rota"]["etapas"]), 1)
        self.assertEqual(g_item.json()["data"]["rota"]["etapas"][0]["nome"], "Torneamento do Eixo")

    def test_consolidacao_conflitos_e_migracao_dados_sem_perda_silenciosa(self):
        from importlib import import_module
        from django.apps import apps
        from organizador.services.processos_service import consolidar_rotas_conflitantes

        # Cenário 1: consolidação explícita de duas rotas conflitantes sem descarte silencioso
        rota_a = RotaProcessoItem.objects.create(
            item=self.item_rotor,
            ordem_servico=self.os_obj,
            modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS,
            quantidade_referencia=1,
            observacoes="Obs A",
        )
        EtapaRotaItem.objects.create(
            rota=rota_a,
            ordem=1,
            nome="Torneamento",
            descricao="Desc A",
            tempo_estimado_min=60,
            base_tempo=BaseTempoProcesso.UNIDADE,
            tipo_execucao=TipoExecucaoProcesso.INTERNA,
            status=StatusEtapaProcesso.PREVISTA,
        )

        # Rota secundária (ex.: vinda de outro contexto) com uma etapa igual mais avançada e uma etapa nova
        rota_b = RotaProcessoItem.objects.create(
            item=self.item_eixo,
            ordem_servico=self.os_obj,
            modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS,
            quantidade_referencia=3,
            observacoes="Obs B",
            modelo_origem_nome="Modelo Consolidado",
        )
        et_b1 = EtapaRotaItem.objects.create(
            rota=rota_b,
            ordem=1,
            nome="Torneamento",
            descricao="Desc B complementar",
            tempo_estimado_min=60,
            base_tempo=BaseTempoProcesso.UNIDADE,
            tipo_execucao=TipoExecucaoProcesso.INTERNA,
            status=StatusEtapaProcesso.PREVISTA,
        )
        EtapaRotaItem.objects.filter(pk=et_b1.pk).update(status=StatusEtapaProcesso.CONCLUIDA)
        EtapaRotaItem.objects.create(
            rota=rota_b,
            ordem=2,
            nome="Balanceamento",
            descricao="Grau G2.5",
            prazo_estimado_dias=3,
            base_tempo=BaseTempoProcesso.LOTE,
            tipo_execucao=TipoExecucaoProcesso.TERCEIROS,
            status=StatusEtapaProcesso.PREVISTA,
        )

        consolidada = consolidar_rotas_conflitantes(rota_a, [rota_b])
        consolidada.refresh_from_db()
        self.assertEqual(consolidada.quantidade_referencia, 3)
        self.assertEqual(consolidada.modelo_origem_nome, "Modelo Consolidado")
        self.assertIn("Obs A", consolidada.observacoes)
        self.assertIn("Obs B", consolidada.observacoes)

        etapas_finais = list(consolidada.etapas.order_by("ordem"))
        self.assertEqual(len(etapas_finais), 2)
        self.assertEqual([e.ordem for e in etapas_finais], [1, 2])
        self.assertEqual(etapas_finais[0].nome, "Torneamento")
        self.assertEqual(etapas_finais[0].status, StatusEtapaProcesso.CONCLUIDA)
        self.assertIn("Desc A", etapas_finais[0].descricao)
        self.assertIn("Desc B complementar", etapas_finais[0].descricao)
        self.assertEqual(etapas_finais[1].nome, "Balanceamento")
        self.assertFalse(RotaProcessoItem.objects.filter(pk=rota_b.pk).exists())

        # Cenário 2: função da migração 0026 corrige OS divergente e ordens não contíguas sem criar rotas fictícias
        RotaProcessoItem.objects.filter(pk=consolidada.pk).update(ordem_servico_id=self.os_outra.id)
        EtapaRotaItem.objects.filter(pk=etapas_finais[1].pk).update(ordem=9)
        mig_0026 = import_module("organizador.migrations.0026_migrar_consolidar_rotas_processos_estrutura")
        mig_0026.consolidar_rotas_estrutura(apps, None)

        consolidada.refresh_from_db()
        self.assertEqual(consolidada.ordem_servico_id, self.os_obj.id)
        self.assertEqual(
            list(consolidada.etapas.order_by("ordem").values_list("ordem", flat=True)),
            [1, 2],
        )
        # Item sem rota continua sem rota fictícia
        self.assertFalse(RotaProcessoItem.objects.filter(item=self.item_eixo).exists())

    def test_estado_comprado_pronto_nao_pendente_e_bloqueia_etapas(self):
        self.client.force_login(self.user)
        url_cfg = reverse("organizador:salvar_config_rota_item", args=[self.item_eixo.id])
        resp = self.client.post(
            url_cfg,
            data=json.dumps(
                {
                    "modo_fornecimento": ModoFornecimentoItem.COMPRADO_PRONTO,
                    "tipo_item_projeto": TipoItemProjetoProcesso.PECA,
                    "quantidade_referencia": 2,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        resumo = resp.json()["data"]["rota"]["resumo"]
        self.assertEqual(resumo["modo_fornecimento"], ModoFornecimentoItem.COMPRADO_PRONTO)
        self.assertEqual(resumo["estado_rota"], "comprado_pronto")
        self.assertFalse(resumo["pendente"])
        self.assertEqual(resumo["total_etapas"], 0)

        # Não deve permitir criar etapa enquanto estiver 'comprado_pronto'
        resp_et = self.client.post(
            reverse("organizador:criar_etapa_rota", args=[self.item_eixo.id]),
            data=json.dumps({"nome": "Torneamento", "tempo_estimado_min": 45}),
            content_type="application/json",
        )
        self.assertEqual(resp_et.status_code, 400)
        self.assertFalse(resp_et.json()["success"])

    def test_edicao_rota_manual_estimativas_tempo_reordenacao_e_transicoes_status(self):
        self.client.force_login(self.user)
        proc_torno = ProcessoFabricacao.objects.get(codigo="torneamento")
        proc_trat = ProcessoFabricacao.objects.get(codigo="tratamento_superficial")
        proc_insp = ProcessoFabricacao.objects.get(codigo="inspecao_dimensional")

        # Configura quantidade de referência = 4 unidades
        resp_cfg = self.client.post(
            reverse("organizador:salvar_config_rota_item", args=[self.item_eixo.id]),
            data=json.dumps(
                {
                    "modo_fornecimento": ModoFornecimentoItem.COM_PROCESSOS,
                    "tipo_item_projeto": TipoItemProjetoProcesso.PECA,
                    "quantidade_referencia": 4,
                    "observacoes": "Eixo usinado internamente com tratamento em terceiro.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_cfg.status_code, 200)

        url_nova = reverse("organizador:criar_etapa_rota", args=[self.item_eixo.id])
        # Etapa 1: 30 min por unidade, interna (4 * 30 = 120 min)
        r1 = self.client.post(
            url_nova,
            data=json.dumps(
                {
                    "processo_catalogo_id": proc_torno.id,
                    "nome": "Torneamento de desbaste e acabamento",
                    "descricao": "Seguir tolerância H7 nos mancais.",
                    "tempo_estimado_min": 30,
                    "base_tempo": BaseTempoProcesso.UNIDADE,
                    "tipo_execucao": TipoExecucaoProcesso.INTERNA,
                    "opcional": False,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r1.status_code, 201)
        et1_id = r1.json()["etapa_id"]

        # Etapa 2: terceiros -> prazo estimado em 5 dias úteis (não entra nos minutos internos)
        r2 = self.client.post(
            url_nova,
            data=json.dumps(
                {
                    "processo_catalogo_id": proc_trat.id,
                    "nome": "Tratamento térmico / banho",
                    "prazo_estimado_dias": 5,
                    "tipo_execucao": TipoExecucaoProcesso.TERCEIROS,
                    "opcional": False,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r2.status_code, 201)
        et2_id = r2.json()["etapa_id"]

        # Etapa 3: opcional, 20 min por unidade (4 * 20 = 80 min enquanto ativa)
        r3 = self.client.post(
            url_nova,
            data=json.dumps(
                {
                    "processo_catalogo_id": proc_insp.id,
                    "nome": "Inspeção dimensional extra",
                    "tempo_estimado_min": 20,
                    "base_tempo": BaseTempoProcesso.UNIDADE,
                    "tipo_execucao": TipoExecucaoProcesso.INTERNA,
                    "opcional": True,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r3.status_code, 201)
        et3_id = r3.json()["etapa_id"]

        resumo_ativo = r3.json()["data"]["rota"]["resumo"]
        self.assertEqual(resumo_ativo["tempo_total_estimado_min"], 200)  # 120 + 80 internos
        self.assertEqual(resumo_ativo["tempo_interno_min"], 200)
        self.assertEqual(resumo_ativo["prazo_terceiros_dias"], 5)

        # Dispensar etapa obrigatória (et1) deve ser rejeitado
        resp_disp_obrig = self.client.post(
            reverse("organizador:atualizar_etapa_rota", args=[self.item_eixo.id, et1_id]),
            data=json.dumps({"status": StatusEtapaProcesso.DISPENSADA}),
            content_type="application/json",
        )
        self.assertEqual(resp_disp_obrig.status_code, 400)

        # Dispensar etapa opcional (et3) deve ser aceito e zerar sua contribuição no total
        resp_disp_opc = self.client.post(
            reverse("organizador:atualizar_etapa_rota", args=[self.item_eixo.id, et3_id]),
            data=json.dumps({"status": StatusEtapaProcesso.DISPENSADA}),
            content_type="application/json",
        )
        self.assertEqual(resp_disp_opc.status_code, 200)
        resumo_pos_disp = resp_disp_opc.json()["data"]["rota"]["resumo"]
        self.assertEqual(resumo_pos_disp["tempo_total_estimado_min"], 120)  # 120 + 0 internos
        self.assertEqual(resumo_pos_disp["tempo_interno_min"], 120)
        self.assertEqual(resumo_pos_disp["prazo_terceiros_dias"], 5)

        # Transição inválida: dispensada -> concluida deve falhar com 400
        resp_trans_inv = self.client.post(
            reverse("organizador:atualizar_etapa_rota", args=[self.item_eixo.id, et3_id]),
            data=json.dumps({"status": StatusEtapaProcesso.CONCLUIDA}),
            content_type="application/json",
        )
        self.assertEqual(resp_trans_inv.status_code, 400)

        # Transição válida em et1: prevista -> em_andamento -> concluida
        for st in (StatusEtapaProcesso.EM_ANDAMENTO, StatusEtapaProcesso.CONCLUIDA):
            r_st = self.client.post(
                reverse("organizador:atualizar_etapa_rota", args=[self.item_eixo.id, et1_id]),
                data=json.dumps({"status": st}),
                content_type="application/json",
            )
            self.assertEqual(r_st.status_code, 200)

        # Reordenação das etapas: [et2, et1, et3]
        resp_reord = self.client.post(
            reverse("organizador:reordenar_etapas_rota", args=[self.item_eixo.id]),
            data=json.dumps({"etapa_ids": [et2_id, et1_id, et3_id]}),
            content_type="application/json",
        )
        self.assertEqual(resp_reord.status_code, 200)
        ids_retorno = [e["id"] for e in resp_reord.json()["data"]["rota"]["etapas"]]
        self.assertEqual(ids_retorno, [et2_id, et1_id, et3_id])

        # Remoção renumera ordens para 1..2
        resp_rem = self.client.post(
            reverse("organizador:remover_etapa_rota", args=[self.item_eixo.id, et3_id]),
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(resp_rem.status_code, 200)
        ordens_restantes = [e["ordem"] for e in resp_rem.json()["data"]["rota"]["etapas"]]
        self.assertEqual(ordens_restantes, [1, 2])

    def test_modelo_reutilizavel_copia_independente_e_preserva_rota_quando_modelo_alterado(self):
        self.client.force_login(self.user)
        proc_bras = ProcessoFabricacao.objects.get(codigo="solda_brasagem")
        proc_pos = ProcessoFabricacao.objects.get(codigo="usinagem_pos_montagem")
        proc_bal = ProcessoFabricacao.objects.get(codigo="balanceamento_rotor")

        # 1) Cria modelo reutilizável para montagem de rotor
        resp_mod = self.client.post(
            reverse("organizador:criar_modelo_rota"),
            data=json.dumps(
                {
                    "nome": "Rota Rotor Padrão",
                    "descricao": "Sequência base para montagem de rotores de geradores.",
                    "tipo_aplicacao": TipoAplicacaoModeloRota.MONTAGEM,
                    "etapas": [
                        {
                            "processo_catalogo_id": proc_bras.id,
                            "nome": "Soldagem por Brasagem das Barras",
                            "descricao": "Brasagem com liga de prata.",
                            "tempo_estimado_min": 90,
                            "base_tempo": BaseTempoProcesso.UNIDADE,
                            "tipo_execucao": TipoExecucaoProcesso.INTERNA,
                            "opcional": False,
                        },
                        {
                            "processo_catalogo_id": proc_pos.id,
                            "nome": "Usinagem Pós-Montagem do Rotor",
                            "descricao": "Acerto de concentricidade.",
                            "tempo_estimado_min": 120,
                            "base_tempo": BaseTempoProcesso.UNIDADE,
                            "tipo_execucao": TipoExecucaoProcesso.INTERNA,
                            "opcional": False,
                        },
                        {
                            "processo_catalogo_id": proc_bal.id,
                            "nome": "Balanceamento Dinâmico",
                            "descricao": "Grau G2.5 ISO 1940.",
                            "prazo_estimado_dias": 4,
                            "tipo_execucao": TipoExecucaoProcesso.TERCEIROS,
                            "opcional": True,
                        },
                    ],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_mod.status_code, 201)
        modelo_id = resp_mod.json()["modelo"]["id"]

        # 2) Aplica modelo no Item Rotor
        resp_apl = self.client.post(
            reverse("organizador:aplicar_modelo_rota", args=[self.item_rotor.id]),
            data=json.dumps({"modelo_id": modelo_id, "substituir": True}),
            content_type="application/json",
        )
        self.assertEqual(resp_apl.status_code, 200)
        etapas_aplicadas = resp_apl.json()["data"]["rota"]["etapas"]
        self.assertEqual(len(etapas_aplicadas), 3)
        self.assertEqual(etapas_aplicadas[0]["nome"], "Soldagem por Brasagem das Barras")
        self.assertEqual(etapas_aplicadas[1]["tempo_estimado_min"], 120)
        self.assertEqual(etapas_aplicadas[2]["tipo_execucao"], TipoExecucaoProcesso.TERCEIROS)

        # 3) Altera o modelo original depois da aplicação (altera nome, tempo e remove etapa)
        modelo_obj = ModeloRotaProcesso.objects.get(pk=modelo_id)
        modelo_obj.nome = "Rota Rotor Alterada v2"
        modelo_obj.save()
        et_mod_1 = modelo_obj.etapas.order_by("ordem").first()
        et_mod_1.nome = "NOME ALTERADO NO MODELO"
        et_mod_1.tempo_estimado_min = 999
        et_mod_1.save()
        modelo_obj.etapas.order_by("ordem").last().delete()

        # 4) Verifica que a rota já aplicada ao Item Rotor permanece 100% preservada
        rota_rotor = RotaProcessoItem.objects.get(item=self.item_rotor)
        self.assertEqual(rota_rotor.modelo_origem_nome, "Rota Rotor Padrão")
        etapas_db = list(EtapaRotaItem.objects.filter(rota=rota_rotor).order_by("ordem"))
        self.assertEqual(len(etapas_db), 3)
        self.assertEqual(etapas_db[0].nome, "Soldagem por Brasagem das Barras")
        self.assertEqual(etapas_db[0].tempo_estimado_min, 90)
        self.assertEqual(etapas_db[2].nome, "Balanceamento Dinâmico")

        # 5) Também permite salvar a rota de um item como novo modelo reutilizável
        resp_from_item = self.client.post(
            reverse("organizador:criar_modelo_rota"),
            data=json.dumps(
                {
                    "nome": "Modelo Derivado do Rotor",
                    "tipo_aplicacao": TipoAplicacaoModeloRota.MONTAGEM,
                    "origem_item_id": self.item_rotor.id,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_from_item.status_code, 201)
        self.assertEqual(resp_from_item.json()["modelo"]["total_etapas"], 3)

    def test_permissoes_e_autenticacao_processos_e_catalogo(self):
        url_obter = reverse("organizador:obter_processos_item", args=[self.item_rotor.id])
        url_catalogo = reverse("organizador:criar_processo_catalogo")

        # 1) Usuário anônimo recebe 401 JSON
        resp_anon_get = self.client.get(url_obter)
        self.assertEqual(resp_anon_get.status_code, 401)
        resp_anon_post = self.client.post(
            url_catalogo,
            data=json.dumps({"nome": "Processo Anônimo"}),
            content_type="application/json",
        )
        self.assertEqual(resp_anon_post.status_code, 401)

        # 2) Usuário autenticado comum acessa processos do item, mas recebe 403 no catálogo global
        self.client.force_login(self.user)
        resp_user_get = self.client.get(url_obter)
        self.assertEqual(resp_user_get.status_code, 200)
        self.assertFalse(resp_user_get.json()["data"]["permissoes"]["pode_gerenciar_catalogo"])

        resp_user_cat = self.client.post(
            url_catalogo,
            data=json.dumps({"nome": "Jateamento Especial", "categoria": "acabamento_superficial"}),
            content_type="application/json",
        )
        self.assertEqual(resp_user_cat.status_code, 403)

        # 3) Usuário com permissão explícita `add_processofabricacao` consegue cadastrar no catálogo
        perm_add = Permission.objects.get(codename="add_processofabricacao")
        self.user.user_permissions.add(perm_add)
        resp_perm_cat = self.client.post(
            url_catalogo,
            data=json.dumps(
                {
                    "nome": "Metalização Térmica",
                    "categoria": "acabamento_superficial",
                    "execucao_padrao": TipoExecucaoProcesso.TERCEIROS,
                    "tempo_padrao_min": 180,
                    "base_tempo_padrao": BaseTempoProcesso.LOTE,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_perm_cat.status_code, 201)
        self.assertTrue(ProcessoFabricacao.objects.filter(nome="Metalização Térmica").exists())

        # 4) Staff também possui acesso completo ao catálogo
        self.client.force_login(self.staff_user)
        resp_staff_get = self.client.get(url_obter)
        self.assertEqual(resp_staff_get.status_code, 200)
        self.assertTrue(resp_staff_get.json()["data"]["permissoes"]["pode_gerenciar_catalogo"])
