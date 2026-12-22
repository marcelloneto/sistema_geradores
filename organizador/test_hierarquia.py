"""Regressões dos vínculos da árvore documental por modelo e por OS."""

import json
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from cadastros.models import Cliente, OrdemServico as OrdemServicoCadastros
from organizador.models import Conjunto, DocumentoItem, HistoricoDocumento, Item, OrdemServico, Subconjunto


class VinculosHierarquiaTests(TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        config = override_settings(CAMINHO_BASE_PROJETOS=pasta.name)
        config.enable()
        self.addCleanup(config.disable)
        self.user = get_user_model().objects.create_user(username="hierarquia_teste")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Hierarquia")

    def os(self, numero, modelo="modelo_1"):
        oficial = OrdemServicoCadastros.objects.create(numero=numero, nome=f"Projeto {numero}", cliente=self.cliente)
        return OrdemServico.objects.create(ordem_cadastros=oficial, modelo_codigo=modelo, criado_por=self.user.username)

    def ramo(self, os_obj, codigo, codigo_item="01"):
        conj = Conjunto.objects.create(os=os_obj, acronimo_vv=codigo, criado_por=self.user.username)
        if os_obj.eh_modelo_2:
            sub = conj.subconjuntos.get(acronimo_uu="000")
        else:
            sub = Subconjunto.objects.create(conjunto=conj, acronimo_uu="01", criado_por=self.user.username)
        item = Item.objects.create(subconjunto=sub, acronimo_tt=codigo_item, criado_por=self.user.username)
        return conj, sub, item

    def get(self, rota, pk):
        return self.client.get(reverse(f"organizador:{rota}", args=[pk]), HTTP_ACCEPT="application/json")

    def post(self, rota, pk, **dados):
        return self.client.post(
            reverse(f"organizador:{rota}", args=[pk]),
            {"criado_por": self.user.username, **dados},
            HTTP_ACCEPT="application/json",
        )

    def test_subconjunto_modelo_1_respeita_pai_e_sugere_codigo_por_ramo(self):
        os_obj = self.os("8101")
        a, _, _ = self.ramo(os_obj, "01")
        b, _, _ = self.ramo(os_obj, "02")
        Subconjunto.objects.create(conjunto=b, acronimo_uu="04", criado_por=self.user.username)

        data = self.get("cadastrar_subconjunto", a.pk).json()
        self.assertEqual(data["initial"]["conjunto"], a.pk)
        self.assertEqual(data["next_code"], "02")
        self.assertEqual({opt["id"]: opt["next_code"] for opt in data["conjunto_opcoes"]}, {a.pk: "02", b.pk: "05"})

        resposta = self.post("cadastrar_subconjunto", a.pk, conjunto=b.pk, acronimo_uu="05")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        sub = Subconjunto.objects.get(pk=resposta.json()["criado_id"])
        self.assertEqual(sub.conjunto, b)
        data = self.get("editar_subconjunto", sub.pk).json()
        self.assertEqual(data["initial"]["conjunto"], b.pk)
        self.assertEqual(len(data["conjunto_opcoes"]), 2)
        resposta = self.post("editar_subconjunto", sub.pk, conjunto=a.pk, acronimo_uu="05")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        sub.refresh_from_db()
        self.assertEqual(sub.conjunto, a)

        self.assertEqual(self.get("cadastrar_subconjunto_os", os_obj.pk).status_code, 200)
        resposta = self.post("cadastrar_subconjunto_os", os_obj.pk, conjunto=b.pk, acronimo_uu="06")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertTrue(b.subconjuntos.filter(acronimo_uu="06").exists())

    def test_item_modelo_1_respeita_subconjunto_de_outro_conjunto_da_os(self):
        os_obj = self.os("8102")
        a, sa, _ = self.ramo(os_obj, "01", "01")
        b, sb, _ = self.ramo(os_obj, "02", "09")
        data = self.get("cadastrar_item", sa.pk).json()
        self.assertEqual(data["initial"]["conjunto"], a.pk)
        self.assertEqual(data["initial"]["subconjunto"], sa.pk)
        self.assertEqual({opt["id"]: opt["next_code"] for opt in data["subconjunto_opcoes"]}, {sa.pk: "02", sb.pk: "10"})

        resposta = self.post("cadastrar_item", sa.pk, subconjunto=sb.pk, acronimo_tt="10")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        item = Item.objects.get(pk=resposta.json()["criado_id"])
        self.assertEqual(item.subconjunto, sb)
        data = self.get("editar_item", item.pk).json()
        self.assertEqual(data["initial"]["conjunto"], b.pk)
        resposta = self.post("editar_item", item.pk, subconjunto=sa.pk, acronimo_tt="10")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        item.refresh_from_db()
        self.assertEqual(item.subconjunto, sa)

        self.assertEqual(self.get("cadastrar_item_os", os_obj.pk).status_code, 200)
        resposta = self.post("cadastrar_item_os", os_obj.pk, subconjunto=sb.pk, acronimo_tt="11")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertTrue(sb.itens.filter(acronimo_tt="11").exists())

    def test_item_modelo_2_inicializa_000_legado_e_aceita_troca_de_componente(self):
        os_obj = self.os("8103", "modelo_2")
        a, sa, _ = self.ramo(os_obj, "001", "001")
        b = Conjunto(os=os_obj, modelo_codigo="modelo_2", acronimo_vv="002", criado_por=self.user.username)
        Conjunto.objects.bulk_create([b])
        data = self.get("cadastrar_item_os", os_obj.pk).json()
        sb = b.subconjuntos.get(acronimo_uu="000")
        self.assertTrue(data["eh_modelo_2"])
        self.assertEqual({opt["id"]: opt["next_code"] for opt in data["subconjunto_opcoes"]}, {sa.pk: "002", sb.pk: "001"})
        self.assertEqual({opt["id"] for opt in data["conjunto_opcoes"]}, {a.pk, b.pk})
        resposta = self.post("cadastrar_item_os", os_obj.pk, subconjunto=sb.pk, acronimo_tt="002")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        item = sb.itens.get(acronimo_tt="002")
        resposta = self.post("editar_item", item.pk, subconjunto=sa.pk, acronimo_tt="002")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        item.refresh_from_db()
        self.assertEqual(item.subconjunto, sa)
        self.assertEqual(self.get("cadastrar_subconjunto_os", os_obj.pk).status_code, 400)
        self.assertEqual(self.get("editar_subconjunto", sa.pk).status_code, 400)

    def test_documento_troca_item_dentro_da_os_e_realoca_arquivo_nos_dois_modelos(self):
        for modelo, codigos in (("modelo_1", ("01", "02")), ("modelo_2", ("001", "002"))):
            with self.subTest(modelo=modelo):
                os_obj = self.os("8104" if modelo == "modelo_1" else "8105", modelo)
                a, sa, ia = self.ramo(os_obj, codigos[0], codigos[0])
                b, sb, ib = self.ramo(os_obj, codigos[1], codigos[0])
                data = self.get("cadastrar_documento", ia.pk).json()
                self.assertEqual(data["initial"]["conjunto"], a.pk)
                self.assertEqual(data["initial"]["subconjunto"], sa.pk)
                self.assertEqual(data["initial"]["item"], ia.pk)
                self.assertEqual({opt["id"]: (opt["conjunto_id"], opt["subconjunto_id"]) for opt in data["item_opcoes"]},
                                 {ia.pk: (a.pk, sa.pk), ib.pk: (b.pk, sb.pk)})
                self.assertEqual("subconjunto_opcoes" in data, modelo == "modelo_1")
                resposta = self.post("cadastrar_documento", ia.pk, item=ib.pk, tipo_documento="DT", disciplina="MEC")
                self.assertEqual(resposta.status_code, 200, resposta.content)
                doc = DocumentoItem.objects.get(pk=resposta.json()["doc_id"])
                self.assertEqual(doc.item, ib)
                inicial = self.get("editar_documento", doc.pk).json()["initial"]
                self.assertEqual(inicial["item"], ib.pk)
                self.assertEqual(inicial["conjunto"], b.pk)

                pasta = Path(doc.obter_pasta_destino(criar=True))
                antigo = pasta / f"{doc.nome_arquivo_padrao}.pdf"
                antigo.write_bytes(b"%PDF-1.4 conteudo")
                doc.caminho_pdf = str(antigo)
                doc.save()
                evento = HistoricoDocumento.objects.create(documento=doc, acao="Revisão aprovada")
                resposta = self.post("editar_documento", doc.pk, item=ia.pk, tipo_documento="DT", disciplina="MEC")
                self.assertEqual(resposta.status_code, 200, resposta.content)
                doc.refresh_from_db()
                self.assertEqual(doc.item, ia)
                self.assertEqual(Path(doc.caminho_pdf).name, f"{doc.nome_arquivo_padrao}.pdf")
                self.assertEqual(Path(doc.caminho_pdf).read_bytes(), b"%PDF-1.4 conteudo")
                self.assertFalse(antigo.exists())
                self.assertEqual(evento.documento_id, doc.pk)

                self.assertEqual(self.get("cadastrar_documento_os", os_obj.pk).status_code, 200)
                resposta = self.post("cadastrar_documento_os", os_obj.pk, item=ib.pk, tipo_documento="MC", disciplina="MEC")
                self.assertEqual(resposta.status_code, 200, resposta.content)
                self.assertTrue(ib.documentos.filter(tipo_documento="MC").exists())

    def test_rejeita_vinculo_cruzado_nas_rotas_de_criacao_e_edicao(self):
        os_obj = self.os("8106")
        outra = self.os("8107")
        c, s, i = self.ramo(os_obj, "01")
        outro_c, outro_s, outro_i = self.ramo(outra, "01")
        doc = DocumentoItem.objects.create(item=i, tipo_documento="MC", criado_por=self.user.username)

        casos = (
            ("cadastrar_subconjunto", c.pk, {"conjunto": outro_c.pk, "acronimo_uu": "02"}),
            ("cadastrar_subconjunto_os", os_obj.pk, {"conjunto": outro_c.pk, "acronimo_uu": "02"}),
            ("editar_subconjunto", s.pk, {"conjunto": outro_c.pk, "acronimo_uu": "02"}),
            ("cadastrar_item", s.pk, {"subconjunto": outro_s.pk, "acronimo_tt": "02"}),
            ("cadastrar_item_os", os_obj.pk, {"subconjunto": outro_s.pk, "acronimo_tt": "02"}),
            ("editar_item", i.pk, {"subconjunto": outro_s.pk, "acronimo_tt": "02"}),
            ("cadastrar_documento", i.pk, {"item": outro_i.pk, "tipo_documento": "DT", "disciplina": "MEC"}),
            ("cadastrar_documento_os", os_obj.pk, {"item": outro_i.pk, "tipo_documento": "DT", "disciplina": "MEC"}),
            ("editar_documento", doc.pk, {"item": outro_i.pk, "tipo_documento": "DT", "disciplina": "MEC"}),
        )
        for rota, pk, dados in casos:
            with self.subTest(rota=rota):
                resposta = self.post(rota, pk, **dados)
                self.assertEqual(resposta.status_code, 400, resposta.content)
                self.assertTrue(resposta.json()["errors"])
        for obj, campo, pai in ((s, "conjunto", c), (i, "subconjunto", s), (doc, "item", i)):
            obj.refresh_from_db()
            self.assertEqual(getattr(obj, campo), pai)
        self.assertFalse(outro_i.documentos.exists())

    def test_rotas_os_sem_pai_e_urls_expostas_no_detalhe(self):
        os_obj = self.os("8108")
        for rota in ("cadastrar_subconjunto_os", "cadastrar_item_os", "cadastrar_documento_os"):
            resposta = self.get(rota, os_obj.pk)
            self.assertEqual(resposta.status_code, 400)
            self.assertIn("Cadastre", resposta.json()["errors"][0])
        resposta = self.get("detalhe_os", os_obj.pk)
        urls = resposta.context["initial_data"]["urls"]
        for entidade in ("subconjunto", "item", "documento"):
            self.assertEqual(urls[f"novo_{entidade}"], reverse(f"organizador:cadastrar_{entidade}_os", args=[os_obj.pk]))

    def test_novo_conjunto_modelo_1_grava_documentos_nos_itens_de_cada_subconjunto(self):
        os_obj = self.os("8110")
        linhas = [
            {"codigo": "01", "nome": "Base", "itens": [
                {"codigo": "01", "nome": "Estrutura", "tipos_doc": ["DT", "MC"],
                 "docs_config": {"DT": {"disciplina": "ELE", "responsavel": self.user.username}}},
                {"codigo": "02", "nome": "Fixação", "tipos_doc": ["DT"]},
            ]},
            {"codigo": "02", "nome": "Carcaça", "itens": [{"codigo": "01", "nome": "Tampa"}]},
            {"codigo": "03", "nome": "Reserva", "itens": []},
        ]
        resp = self.post("cadastrar_conjunto", os_obj.pk, os=os_obj.pk, acronimo_vv="01", cascata_payload=json.dumps(linhas))
        self.assertEqual(resp.status_code, 200, resp.content)
        conjunto = os_obj.conjuntos.get()
        base = conjunto.subconjuntos.get(acronimo_uu="01")
        estrutura = base.itens.get(acronimo_tt="01")
        self.assertCountEqual(estrutura.documentos.values_list("tipo_documento", flat=True), ["DT", "MC"])
        dt = estrutura.documentos.get(tipo_documento="DT")
        self.assertEqual(dt.codigo_completo, "DT.8110.01.01.01")
        self.assertEqual((dt.disciplina, dt.responsavel), ("ELE", self.user.username))
        self.assertEqual(base.itens.get(acronimo_tt="02").documentos.get().codigo_completo, "DT.8110.01.01.02")
        self.assertFalse(conjunto.subconjuntos.get(acronimo_uu="02").itens.get().documentos.exists())
        self.assertFalse(conjunto.subconjuntos.get(acronimo_uu="03").itens.exists())

    def test_novo_subconjunto_grava_itens_e_documentos_no_conjunto_selecionado(self):
        os_obj = self.os("8111")
        a, _, _ = self.ramo(os_obj, "01")
        b, _, _ = self.ramo(os_obj, "02")
        linhas = [{"codigo": "03", "tipos_doc": ["DT"]}, {"codigo": "07", "tipos_doc": ["LM"]}]
        resp = self.post("cadastrar_subconjunto", a.pk, conjunto=b.pk, acronimo_uu="09", cascata_payload=json.dumps(linhas))
        self.assertEqual(resp.status_code, 200, resp.content)
        sub = b.subconjuntos.get(acronimo_uu="09")
        self.assertCountEqual(
            [item.documentos.get().codigo_completo for item in sub.itens.all()],
            ["DT.8111.02.09.03", "LM.8111.02.09.07"],
        )
        self.assertFalse(a.subconjuntos.filter(acronimo_uu="09").exists())

    def test_cascata_invalida_nao_deixa_ramo_parcial(self):
        os_obj = self.os("8112")
        c, _, _ = self.ramo(os_obj, "01")
        erros = [
            [{"codigo": "01"}, {"codigo": "01"}],
            [{"codigo": "01", "tipos_doc": ["DT", "DT"]}],
            [{"codigo": "01"}, {"codigo": "02", "nome": "a" * 151}],
        ]
        for linhas in erros:
            with self.subTest(linhas=linhas):
                resp = self.post(
                    "cadastrar_subconjunto_os", os_obj.pk, conjunto=c.pk,
                    acronimo_uu="02", cascata_payload=json.dumps(linhas),
                )
                self.assertEqual(resp.status_code, 400, resp.content)
                self.assertFalse(c.subconjuntos.filter(acronimo_uu="02").exists())

        linhas = [{"codigo": "01", "itens": [{"codigo": "01"}], "tipos_doc": ["DT"]}]
        resp = self.post("cadastrar_conjunto", os_obj.pk, os=os_obj.pk, acronimo_vv="02", cascata_payload=json.dumps(linhas))
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertFalse(os_obj.conjuntos.filter(acronimo_vv="02").exists())

    def test_cascata_aceita_item_do_formulario_antigo_e_componente_modelo_2(self):
        for numero, modelo, codigo, dados in (
            ("8113", "modelo_1", "01", [{"codigo": "01", "item_codigo": "08", "tipos_doc": ["DT"]}]),
            ("8114", "modelo_2", "001", [{"codigo": "008", "tipos_doc": ["DT"]}]),
        ):
            with self.subTest(modelo=modelo):
                os_obj = self.os(numero, modelo)
                resp = self.post("cadastrar_conjunto", os_obj.pk, os=os_obj.pk, acronimo_vv=codigo, cascata_payload=json.dumps(dados))
                self.assertEqual(resp.status_code, 200, resp.content)
                sub = os_obj.conjuntos.get().subconjuntos.get()
                esperado = "DT.8113.01.01.08" if modelo == "modelo_1" else "DT.8114.001.008"
                self.assertEqual(sub.itens.get().documentos.get().codigo_completo, esperado)

    def test_post_legado_sem_campo_pai_usa_contexto_da_url(self):
        os_obj = self.os("8109")
        c, s, i = self.ramo(os_obj, "01")
        self.assertEqual(self.post("cadastrar_subconjunto", c.pk, acronimo_uu="02").status_code, 200)
        self.assertEqual(self.post("cadastrar_item", s.pk, acronimo_tt="02").status_code, 200)
        self.assertEqual(self.post("cadastrar_documento", i.pk, tipo_documento="DT", disciplina="MEC").status_code, 200)
        self.assertTrue(i.documentos.filter(tipo_documento="DT").exists())

    def test_preferencia_visualizacao_padrao_e_isolamento_cookie_por_usuario(self):
        from urllib.parse import quote

        os_obj = self.os("8115")
        url_detalhe = reverse("organizador:detalhe_os", args=[os_obj.pk])

        # Sem cookie: padrão deve ser hierarquia / codigo / asc e chave específica do usuário
        resp_default = self.client.get(url_detalhe)
        self.assertEqual(resp_default.status_code, 200)
        init_default = resp_default.context["initial_data"]
        cookie_u1 = f"organizador_vis_u{self.user.pk}"
        self.assertEqual(init_default["cookie_visualizacao_nome"], cookie_u1)
        self.assertEqual(
            init_default["preferencias_visualizacao"],
            {"modo": "hierarquia", "ordenar_por": "codigo", "direcao": "asc"},
        )

        # Cookie válido do usuário 1 deve ser lido corretamente
        self.client.cookies[cookie_u1] = quote(
            json.dumps({"modo": "lista", "ordenar_por": "data", "direcao": "desc"})
        )
        resp_u1 = self.client.get(url_detalhe)
        self.assertEqual(
            resp_u1.context["initial_data"]["preferencias_visualizacao"],
            {"modo": "lista", "ordenar_por": "data", "direcao": "desc"},
        )

        # Outro usuário no mesmo navegador (cookie do usuário 1 presente) volta ao padrão hierarquia
        outro_user = get_user_model().objects.create_user(username="hierarquia_outro")
        self.client.force_login(outro_user)
        resp_u2 = self.client.get(url_detalhe)
        init_u2 = resp_u2.context["initial_data"]
        cookie_u2 = f"organizador_vis_u{outro_user.pk}"
        self.assertEqual(init_u2["cookie_visualizacao_nome"], cookie_u2)
        self.assertEqual(
            init_u2["preferencias_visualizacao"],
            {"modo": "hierarquia", "ordenar_por": "codigo", "direcao": "asc"},
        )

        # Cookie corrompido ou com valores inválidos cai com segurança no padrão
        self.client.cookies[cookie_u2] = quote(
            json.dumps({"modo": "invalido", "ordenar_por": "responsavel", "direcao": "x"})
        )
        resp_u2_invalido = self.client.get(url_detalhe)
        self.assertEqual(
            resp_u2_invalido.context["initial_data"]["preferencias_visualizacao"],
            {"modo": "hierarquia", "ordenar_por": "responsavel", "direcao": "asc"},
        )

    def test_complemento_substitui_nome_da_os_nos_documentos_sem_alterar_pasta(self):
        oficial = OrdemServicoCadastros.objects.create(
            numero="3068.10-2026",
            nome="FABRICAÇÃO DA MÁQUINA DE CORTAR CONDUTOR",
            cliente=self.cliente,
        )
        os_obj = OrdemServico.objects.create(
            ordem_cadastros=oficial,
            modelo_codigo="modelo_1",
            descricao="",
            criado_por=self.user.username,
        )
        conj = Conjunto.objects.create(
            os=os_obj, acronimo_vv="02", titulo_1="ESTRUTURA", criado_por=self.user.username
        )
        sub = Subconjunto.objects.create(
            conjunto=conj, acronimo_uu="01", titulo_2="BASE", criado_por=self.user.username
        )
        item = Item.objects.create(
            subconjunto=sub, acronimo_tt="01", titulo_3="CHAPA LATERAL", criado_por=self.user.username
        )
        doc = DocumentoItem.objects.create(
            item=item, tipo_documento="DT", disciplina="MEC", criado_por=self.user.username
        )

        # Sem complemento preenchido: usa Nome da OS oficial tanto no título quanto na pasta
        pasta_original = os_obj.caminho_pasta
        self.assertEqual(os_obj.titulo_documentos, "FABRICAÇÃO DA MÁQUINA DE CORTAR CONDUTOR")
        self.assertEqual(
            doc.nome_completo_formatado,
            "FABRICAÇÃO DA MÁQUINA DE CORTAR CONDUTOR - ESTRUTURA - CHAPA LATERAL - DESENHO TÉCNICO",
        )

        # Com complemento preenchido: altera apenas o título dos documentos, sem mover a pasta
        os_obj.descricao = "MÁQUINA DE CORTAR CONDUTOR"
        os_obj.save()
        doc.refresh_from_db()
        self.assertEqual(os_obj.caminho_pasta, pasta_original)
        self.assertEqual(os_obj.titulo_documentos, "MÁQUINA DE CORTAR CONDUTOR")
        self.assertEqual(
            doc.nome_completo_formatado,
            "MÁQUINA DE CORTAR CONDUTOR - ESTRUTURA - CHAPA LATERAL - DESENHO TÉCNICO",
        )

        # Ao limpar o complemento: volta a usar automaticamente o Nome da OS oficial
        os_obj.descricao = ""
        os_obj.save()
        doc.refresh_from_db()
        self.assertEqual(os_obj.descricao, "")
        self.assertEqual(os_obj.titulo_documentos, "FABRICAÇÃO DA MÁQUINA DE CORTAR CONDUTOR")
        self.assertEqual(
            doc.nome_completo_formatado,
            "FABRICAÇÃO DA MÁQUINA DE CORTAR CONDUTOR - ESTRUTURA - CHAPA LATERAL - DESENHO TÉCNICO",
        )

    def test_gerenciar_documento_exige_arquivo_apenas_fora_de_nao_iniciado_e_em_elaboracao(self):
        os_obj = self.os("8116", "modelo_2")
        _, _, item = self.ramo(os_obj, "002", "003")
        doc = DocumentoItem.objects.create(
            item=item,
            tipo_documento="DT",
            disciplina="MEC",
            status="Não iniciado",
            revisao="R00",
            criado_por=self.user.username,
        )
        url = reverse("organizador:gerenciar_documento_arquivos", args=[doc.pk])

        # Mudar para "Em elaboração" sem arquivo deve ser permitido
        resp_elab = self.client.post(
            url,
            {"status": "Em elaboração", "responsavel": self.user.username, "revisao": "R00"},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resp_elab.status_code, 200, resp_elab.content)
        doc.refresh_from_db()
        self.assertEqual(doc.status, "Em elaboração")

        # Voltar para "Não iniciado" sem arquivo também deve ser permitido
        resp_nao_ini = self.client.post(
            url,
            {"status": "Não iniciado", "responsavel": self.user.username, "revisao": "R00"},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resp_nao_ini.status_code, 200, resp_nao_ini.content)
        doc.refresh_from_db()
        self.assertEqual(doc.status, "Não iniciado")

        # Avançar para "Em revisão" sem arquivo deve bloquear
        resp_rev_sem_arq = self.client.post(
            url,
            {"status": "Em revisão", "responsavel": self.user.username, "revisao": "R00"},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resp_rev_sem_arq.status_code, 400, resp_rev_sem_arq.content)
        doc.refresh_from_db()
        self.assertEqual(doc.status, "Não iniciado")

        # Com arquivo físico correspondente na pasta, avançar para "Em revisão" deve passar
        pasta = Path(doc.obter_pasta_destino(criar=True))
        (pasta / f"{doc.nome_arquivo_padrao}.pdf").write_bytes(b"%PDF-1.4 ok")
        resp_rev_com_arq = self.client.post(
            url,
            {"status": "Em revisão", "responsavel": self.user.username, "revisao": "R00"},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(resp_rev_com_arq.status_code, 200, resp_rev_com_arq.content)
        doc.refresh_from_db()
        self.assertEqual(doc.status, "Em revisão")

    def test_cadastrar_os_com_documentos_padrao_e_arvore_nos_dois_modelos(self):
        url = reverse("organizador:cadastrar_os")

        # 1) Documentos iniciais padrão (sem árvore) nos dois modelos
        for numero, modelo, esperados in (
            ("8201.01-2026", "modelo_1", ["DT.8201.01.01.01", "LM.8201.01.01.01"]),
            ("8202.01-2026", "modelo_2", ["DT.8202.001.001", "LM.8202.001.001"]),
        ):
            with self.subTest(caso="docs_padrao", modelo=modelo):
                oficial = OrdemServicoCadastros.objects.create(
                    numero=numero, nome=f"OS {numero}", cliente=self.cliente
                )
                item_key = "001|000|001" if modelo == "modelo_2" else "01|01|01"
                resp = self.client.post(
                    url,
                    {
                        "ordem_cadastros": oficial.pk,
                        "modelo_codigo": modelo,
                        "criado_por": self.user.username,
                        "documentos_iniciais": ["DT", "LM", "DT"],
                        "disciplinas_docs_payload": json.dumps({f"{item_key}::DT": "ELE"}),
                        "responsaveis_docs_payload": json.dumps({f"{item_key}::DT": self.user.username}),
                    },
                )
                self.assertEqual(resp.status_code, 302)
                os_criada = OrdemServico.objects.get(ordem_cadastros=oficial)
                docs = list(
                    DocumentoItem.objects.filter(item__subconjunto__conjunto__os=os_criada)
                    .order_by("tipo_documento")
                )
                self.assertEqual([d.codigo_completo for d in docs], esperados)
                dt = next(d for d in docs if d.tipo_documento == "DT")
                self.assertEqual(dt.disciplina, "ELE")
                self.assertEqual(dt.responsavel, self.user.username)
                self.assertTrue(Path(os_criada.caminho_projetos).is_dir())

        # 2) Árvore completa com componentes/itens e documentos pré-definidos no Modelo 2
        oficial_m2 = OrdemServicoCadastros.objects.create(
            numero="8203.01-2026", nome="OS Arvore M2", cliente=self.cliente
        )
        hierarquia_m2 = [
            {
                "acronimo_vv": "001",
                "titulo_1": "Estator",
                "itens": [
                    {"acronimo_tt": "001", "titulo_3": "Bobinas", "tipos_doc": ["DT", "MC"]},
                    {"acronimo_tt": "002", "titulo_3": "Núcleo", "tipos_doc": ["LM"]},
                ],
            },
            {
                "acronimo_vv": "002",
                "titulo_1": "Rotor",
                "itens": [
                    {"acronimo_tt": "001", "titulo_3": "Polos", "tipos_doc": ["DT"]},
                ],
            },
        ]
        resp = self.client.post(
            url,
            {
                "ordem_cadastros": oficial_m2.pk,
                "modelo_codigo": "modelo_2",
                "criado_por": self.user.username,
                "hierarquia_os_payload": json.dumps(hierarquia_m2),
            },
        )
        self.assertEqual(resp.status_code, 302)
        os_m2 = OrdemServico.objects.get(ordem_cadastros=oficial_m2)
        self.assertEqual(os_m2.conjuntos.count(), 2)
        self.assertEqual(Item.objects.filter(subconjunto__conjunto__os=os_m2).count(), 3)
        self.assertCountEqual(
            [d.codigo_completo for d in DocumentoItem.objects.filter(item__subconjunto__conjunto__os=os_m2)],
            ["DT.8203.001.001", "MC.8203.001.001", "LM.8203.001.002", "DT.8203.002.001"],
        )

    def test_cadastrar_os_falha_em_hierarquia_faz_rollback_atomico_sem_os_orfa_nem_pasta(self):
        from unittest.mock import patch
        from django.core.exceptions import ValidationError

        url = reverse("organizador:cadastrar_os")

        # 1) Payload com código acima de 10 chars é barrado na validação antes de persistir
        oficial_1 = OrdemServicoCadastros.objects.create(
            numero="8204.01-2026", nome="OS Codigo Longo", cliente=self.cliente
        )
        hierarquia_invalida = [
            {
                "acronimo_vv": "001",
                "titulo_1": "Estator",
                "itens": [{"acronimo_tt": "12345678901", "titulo_3": "Item Longo", "tipos_doc": ["DT"]}],
            }
        ]
        resp_1 = self.client.post(
            url,
            {
                "ordem_cadastros": oficial_1.pk,
                "modelo_codigo": "modelo_2",
                "criado_por": self.user.username,
                "hierarquia_os_payload": json.dumps(hierarquia_invalida),
            },
        )
        self.assertEqual(resp_1.status_code, 200)
        self.assertFalse(OrdemServico.objects.filter(ordem_cadastros=oficial_1).exists())
        init_1 = resp_1.context["react_os_initial_data"]
        self.assertTrue(init_1["erros"])
        self.assertTrue(any(o["id"] == str(oficial_1.pk) for o in init_1["os_cadastros"]))

        # 2) ValidationError durante criação de DocumentoItem faz rollback completo (OS, componentes, itens e pasta)
        oficial_2 = OrdemServicoCadastros.objects.create(
            numero="8205.01-2026", nome="OS Rollback Atomico", cliente=self.cliente
        )
        os_preview = OrdemServico(ordem_cadastros=oficial_2, modelo_codigo="modelo_2")
        pasta_prevista = Path(os_preview.caminho_projetos)
        self.assertFalse(pasta_prevista.exists())

        hierarquia_valida = [
            {
                "acronimo_vv": "001",
                "titulo_1": "Estator",
                "itens": [{"acronimo_tt": "001", "titulo_3": "Bobina", "tipos_doc": ["DT"]}],
            },
            {
                "acronimo_vv": "002",
                "titulo_1": "Rotor",
                "itens": [{"acronimo_tt": "001", "titulo_3": "Polo", "tipos_doc": ["LM"]}],
            },
        ]
        with patch.object(DocumentoItem, "save", side_effect=ValidationError("Falha simulada ao criar documento.")):
            resp_2 = self.client.post(
                url,
                {
                    "ordem_cadastros": oficial_2.pk,
                    "modelo_codigo": "modelo_2",
                    "criado_por": self.user.username,
                    "hierarquia_os_payload": json.dumps(hierarquia_valida),
                },
            )

        self.assertEqual(resp_2.status_code, 200)
        self.assertFalse(OrdemServico.objects.filter(ordem_cadastros=oficial_2).exists())
        self.assertFalse(Conjunto.objects.filter(os__ordem_cadastros=oficial_2).exists())
        self.assertFalse(Item.objects.filter(subconjunto__conjunto__os__ordem_cadastros=oficial_2).exists())
        self.assertFalse(DocumentoItem.objects.filter(item__subconjunto__conjunto__os__ordem_cadastros=oficial_2).exists())
        self.assertFalse(pasta_prevista.exists())

        # A OS oficial deve continuar disponível no dropdown após o rollback para o usuário reenviar
        init_2 = resp_2.context["react_os_initial_data"]
        self.assertIn("Falha simulada ao criar documento.", init_2["erros"])
        self.assertTrue(any(o["id"] == str(oficial_2.pk) for o in init_2["os_cadastros"]))
