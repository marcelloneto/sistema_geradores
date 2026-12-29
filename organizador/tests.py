import os
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cadastros.models import Cliente, OrdemServico as OrdemServicoCadastros
from organizador.models import (
    ArquivoAdicionalDocumento,
    Conjunto,
    DocumentoItem,
    HistoricoDocumento,
    Item,
    OrdemServico,
    Subconjunto,
)

User = get_user_model()


class DesanexarArquivoEditavelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="eng_teste", password="Teste@2026")
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)

        self.cliente = Cliente.objects.create(nome="Cliente Teste Org")
        self.os_cad = OrdemServicoCadastros.objects.create(
            numero="9999.01-2026",
            nome="OS Teste",
            cliente=self.cliente,
        )
        self.os_obj = OrdemServico.objects.create(
            ordem_cadastros=self.os_cad,
            descricao="OS Teste",
            criado_por="eng_teste",
        )
        self.conj = Conjunto.objects.create(
            os=self.os_obj, acronimo_vv="01", titulo_1="Conjunto 1", criado_por="eng_teste"
        )
        self.sub = Subconjunto.objects.create(
            conjunto=self.conj, acronimo_uu="01", titulo_2="Subconjunto 1", criado_por="eng_teste"
        )
        self.item = Item.objects.create(
            subconjunto=self.sub, acronimo_tt="01", titulo_3="Item 1", criado_por="eng_teste"
        )

        self.pasta_doc = os.path.join(self.tmpdir.name, "Memorial")
        os.makedirs(self.pasta_doc, exist_ok=True)
        self.arq_editavel = os.path.join(self.pasta_doc, "MC.9999.01.01.01.docx")
        self.arq_pdf = os.path.join(self.pasta_doc, "MC.9999.01.01.01.pdf")
        with open(self.arq_editavel, "wb") as f:
            f.write(b"conteudo editavel errado")
        with open(self.arq_pdf, "wb") as f:
            f.write(b"%PDF-1.4 teste")

        self.doc = DocumentoItem.objects.create(
            item=self.item,
            tipo_documento="MC",
            caminho_editavel=self.arq_editavel,
            caminho_pdf=self.arq_pdf,
            criado_por="eng_teste",
        )
        self.adendo = ArquivoAdicionalDocumento.objects.create(
            documento=self.doc,
            finalidade="referencia",
            nome_arquivo="ref.pdf",
            caminho_arquivo=self.arq_pdf,
        )
        self.hist = HistoricoDocumento.objects.create(
            documento=self.doc,
            usuario=self.user,
            acao="Histórico pré-existente",
        )
        self.url = reverse("organizador:desanexar_arquivo_editavel", args=[self.doc.id])

    def test_desanexar_editavel_move_para_obsoleto_e_preserva_demais_dados(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            self.url,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["doc"]["nome_arquivo_editavel_atual"], "")
        self.assertIn("conjuntos", payload)

        self.doc.refresh_from_db()
        # Editável desassociado e movido para OBSOLETO (não excluído permanentemente)
        self.assertIsNone(self.doc.caminho_editavel)
        self.assertFalse(os.path.exists(self.arq_editavel))
        pasta_obsoleto = os.path.join(self.pasta_doc, "OBSOLETO")
        self.assertTrue(os.path.isdir(pasta_obsoleto))
        arquivos_obsoletos = os.listdir(pasta_obsoleto)
        self.assertEqual(len(arquivos_obsoletos), 1)
        self.assertTrue(arquivos_obsoletos[0].startswith("MC.9999.01.01.01_"))

        # PDF, adendos, histórico e registro do documento preservados
        self.assertEqual(self.doc.caminho_pdf, self.arq_pdf)
        self.assertTrue(os.path.exists(self.arq_pdf))
        self.assertEqual(self.doc.arquivos_adicionais.count(), 1)
        self.assertEqual(self.doc.historico.count(), 1)
        self.assertEqual(self.doc.historico.first().pk, self.hist.pk)

    def test_desanexar_sem_editavel_retorna_400(self):
        self.client.force_login(self.user)
        self.doc.caminho_editavel = None
        self.doc.save(update_fields=["caminho_editavel"])

        resp = self.client.post(
            self.url,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()["success"])

    def test_desanexar_desenho_tecnico_retorna_400(self):
        self.client.force_login(self.user)
        doc_dt = DocumentoItem.objects.create(
            item=self.item,
            tipo_documento="DT",
            caminho_editavel=self.arq_editavel,
            criado_por="eng_teste",
        )
        url_dt = reverse("organizador:desanexar_arquivo_editavel", args=[doc_dt.id])
        resp = self.client.post(
            url_dt,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()["success"])

    def test_desanexar_rejeita_get_e_anonimo(self):
        # Anônimo -> 401 JSON
        resp_anon = self.client.post(
            self.url,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_anon.status_code, 401)

        # Autenticado com GET -> 405
        self.client.force_login(self.user)
        resp_get = self.client.get(
            self.url,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_get.status_code, 405)

    def test_desanexar_pdf_move_para_obsoleto_e_preserva_demais_dados(self):
        self.client.force_login(self.user)
        url_pdf = reverse("organizador:desanexar_arquivo_pdf", args=[self.doc.id])
        resp = self.client.post(
            url_pdf,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["doc"]["nome_arquivo_pdf_atual"], "")
        self.assertIn("conjuntos", payload)

        self.doc.refresh_from_db()
        # PDF desassociado e movido para OBSOLETO (sem exclusão permanente)
        self.assertIsNone(self.doc.caminho_pdf)
        self.assertFalse(os.path.exists(self.arq_pdf))
        pasta_obsoleto = os.path.join(self.pasta_doc, "OBSOLETO")
        self.assertTrue(os.path.isdir(pasta_obsoleto))
        arquivos_obsoletos = os.listdir(pasta_obsoleto)
        self.assertEqual(len(arquivos_obsoletos), 1)
        self.assertTrue(arquivos_obsoletos[0].endswith(".pdf"))

        # Editável, adendos, histórico e registro do documento preservados
        self.assertEqual(self.doc.caminho_editavel, self.arq_editavel)
        self.assertTrue(os.path.exists(self.arq_editavel))
        self.assertEqual(self.doc.arquivos_adicionais.count(), 1)
        self.assertEqual(self.doc.historico.count(), 1)
        self.assertEqual(self.doc.historico.first().pk, self.hist.pk)

    def test_desanexar_pdf_sem_pdf_retorna_400_e_rejeita_get_e_anonimo(self):
        url_pdf = reverse("organizador:desanexar_arquivo_pdf", args=[self.doc.id])
        # Anônimo -> 401 JSON
        resp_anon = self.client.post(
            url_pdf,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_anon.status_code, 401)

        self.client.force_login(self.user)
        # GET -> 405
        resp_get = self.client.get(
            url_pdf,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_get.status_code, 405)

        # Sem PDF -> 400
        self.doc.caminho_pdf = None
        self.doc.save(update_fields=["caminho_pdf"])
        resp_vazio = self.client.post(
            url_pdf,
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_vazio.status_code, 400)
        self.assertFalse(resp_vazio.json()["success"])


class ListaMaterialMateriasPrimasTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="eng_lm", password="Teste@2026")
        self.cliente = Cliente.objects.create(nome="Cliente Teste LM")
        self.os_cad = OrdemServicoCadastros.objects.create(
            numero="9998.01-2026",
            nome="OS Teste LM",
            cliente=self.cliente,
        )
        self.os_obj = OrdemServico.objects.create(
            ordem_cadastros=self.os_cad,
            descricao="OS Teste LM",
            criado_por="eng_lm",
        )
        self.conj = Conjunto.objects.create(
            os=self.os_obj, acronimo_vv="01", titulo_1="Estator", criado_por="eng_lm"
        )
        self.sub = Subconjunto.objects.create(
            conjunto=self.conj, acronimo_uu="01", titulo_2="Bobinagem", criado_por="eng_lm"
        )
        self.item = Item.objects.create(
            subconjunto=self.sub, acronimo_tt="01", titulo_3="Barra", criado_por="eng_lm"
        )
        self.doc = DocumentoItem.objects.create(
            item=self.item,
            tipo_documento="DT",
            criado_por="eng_lm",
        )

    def test_mapeamento_familias_catalogo_como_fonte_unica(self):
        from materiais.models import Material
        from organizador.identificador_mecanico import (
            TIPOS_CATALOGO_ESTRUTURAL,
            TIPOS_CATALOGO_FIXADOR,
            TIPOS_CATALOGO_MATERIA_PRIMA,
            TIPOS_CATALOGO_TRANSMISSAO,
            categoria_lm_para_tipo_catalogo,
            classificar_categoria_item,
        )

        # Toda família cadastrada em Material.TipoMaterial deve ser coberta
        todas_familias = {t.value for t in Material.TipoMaterial}
        cobertas = (
            TIPOS_CATALOGO_ESTRUTURAL
            | TIPOS_CATALOGO_FIXADOR
            | TIPOS_CATALOGO_TRANSMISSAO
            | TIPOS_CATALOGO_MATERIA_PRIMA
        )
        self.assertEqual(todas_familias, cobertas)

        # Famílias elétricas, químicas e auxiliares NUNCA são estruturais
        familias_mp = [
            Material.TipoMaterial.CONDUTOR,
            Material.TipoMaterial.ISOLACAO,
            Material.TipoMaterial.FITA,
            Material.TipoMaterial.TERMORRETRATIL,
            Material.TipoMaterial.RESINA_VERNIZ,
            Material.TipoMaterial.SOLDA,
            Material.TipoMaterial.CORDAO_PAVIO,
            Material.TipoMaterial.CALCO,
            Material.TipoMaterial.CUNHA,
            Material.TipoMaterial.SENSOR,
            Material.TipoMaterial.AUXILIAR,
        ]
        for fam in familias_mp:
            self.assertEqual(categoria_lm_para_tipo_catalogo(fam), "materia_prima")
            self.assertEqual(
                classificar_categoria_item(descricao="Item de bobinagem", tipo_item_mecanico=fam),
                "materia_prima",
            )

        # Categorias existentes preservadas
        self.assertEqual(classificar_categoria_item(descricao="CH 9,52x1000x500", tipo_item_mecanico="chapa"), "estrutural")
        self.assertEqual(classificar_categoria_item(descricao="Parafuso M12", tipo_item_mecanico="fixador"), "fixador")
        self.assertEqual(classificar_categoria_item(descricao="Rolamento 6312", tipo_item_mecanico="transmissao_movimentacao"), "transmissao")
        self.assertEqual(classificar_categoria_item(descricao="Submontagem Rotor"), "submontagem")
        self.assertEqual(classificar_categoria_item(descricao="Eixo Principal", numero_peca="DT.9998.01.01.02"), "peca")

    def test_salvar_buscar_serializar_e_consolidar_materia_prima(self):
        import json
        from materiais.models import Condutor, Material, MaterialAuxiliar, ResinaVerniz
        from organizador.models import ItemListaMaterialDocumento
        from organizador.services.gerenciar_documento_service import (
            _serializar_item_lm,
            explodir_lista_materiais_documento,
        )

        condutor = Condutor.objects.create(
            codigo_material="COND-CU-001",
            nome="Condutor Cobre Retangular 9,54x1,91",
        )
        resina = ResinaVerniz.objects.create(
            codigo_material="RES-EPX-001",
            nome="Resina Epoxi VPI Classe H",
        )
        aux = MaterialAuxiliar.objects.create(
            codigo_material="AUX-LUV-001",
            nome="Conector Terminal Cobre 50mm",
        )

        self.client.force_login(self.user)

        # 1) Busca no catálogo prioriza matérias-primas e expõe família + categoria sugerida
        resp_busca = self.client.get(
            reverse("organizador:buscar_materiais_catalogo"),
            {"q": "Resina", "categoria": "materia_prima"},
        )
        self.assertEqual(resp_busca.status_code, 200)
        itens_busca = resp_busca.json()["items"]
        self.assertTrue(any(i["id"] == resina.id for i in itens_busca))
        match_resina = next(i for i in itens_busca if i["id"] == resina.id)
        self.assertEqual(match_resina["tipo_material"], Material.TipoMaterial.RESINA_VERNIZ)
        self.assertEqual(match_resina["tipo_display"], resina.get_tipo_material_display())
        self.assertEqual(match_resina["categoria_lm_sugerida"], "materia_prima")

        # 2) Salvar LM com categoria explícita e também com classificação automática via catálogo
        payload_salvar = {
            "formato": "A3",
            "tipo_desenho": "montagem",
            "itens": [
                {
                    "pos": "1",
                    "qtd": "4",
                    "descricao": condutor.nome,
                    "material_catalogo_id": condutor.id,
                    "categoria_item": "",  # deve classificar automaticamente como materia_prima
                    "peso_kg": "12,5",
                },
                {
                    "pos": "2",
                    "qtd": "2",
                    "descricao": resina.nome,
                    "material_catalogo_id": resina.id,
                    "categoria_item": "materia_prima",
                    "peso_kg": "5",
                },
                {
                    "pos": "3",
                    "qtd": "10",
                    "descricao": aux.nome,
                    "material_catalogo_id": aux.id,
                    "categoria_item": "",  # auxiliar não pode cair em estrutural
                    "peso_kg": "1",
                },
            ],
        }
        resp_save = self.client.post(
            reverse("organizador:salvar_lm_pdf", args=[self.doc.id]),
            data=json.dumps(payload_salvar),
            content_type="application/json",
        )
        self.assertEqual(resp_save.status_code, 200)
        self.assertTrue(resp_save.json()["success"])

        salvos = list(
            ItemListaMaterialDocumento.objects.filter(documento=self.doc)
            .select_related("material_catalogo")
            .order_by("ordem")
        )
        self.assertEqual(len(salvos), 3)
        for it in salvos:
            self.assertEqual(it.categoria_item, ItemListaMaterialDocumento.CategoriaItem.MATERIA_PRIMA)

        # 3) Serialização preserva distinção entre categoria_item e família do catálogo
        ser_cond = _serializar_item_lm(salvos[0])
        self.assertEqual(ser_cond["categoria_item"], "materia_prima")
        self.assertEqual(ser_cond["material_catalogo_tipo"], Material.TipoMaterial.CONDUTOR)
        self.assertEqual(ser_cond["material_catalogo_tipo_display"], condutor.get_tipo_material_display())

        # 4) Consolidação mantém categoria materia_prima e família do catálogo
        explosao = explodir_lista_materiais_documento(self.doc, salvos)
        consolidados = explosao["itens_consolidados"]
        self.assertEqual(len(consolidados), 3)
        por_id = {c["material_catalogo_id"]: c for c in consolidados}
        self.assertEqual(por_id[condutor.id]["categoria_item"], "materia_prima")
        self.assertEqual(por_id[condutor.id]["material_catalogo_tipo"], Material.TipoMaterial.CONDUTOR)
        self.assertEqual(por_id[condutor.id]["material_catalogo_tipo_display"], condutor.get_tipo_material_display())
        self.assertEqual(por_id[resina.id]["categoria_item"], "materia_prima")
        self.assertEqual(por_id[resina.id]["material_catalogo_tipo_display"], resina.get_tipo_material_display())

    def test_busca_catalogo_parcial_multiplos_termos_e_limite_caracteres(self):
        from decimal import Decimal
        from materiais.models import Isolacao

        mica_g = Isolacao.objects.create(
            codigo_material="ORG-409",
            nome="FITA DE MICA 1230G 0,12MM X 25MM X 50M",
            espessura_mm=Decimal("0.120"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("50.00"),
        )
        mica_m = Isolacao.objects.create(
            codigo_material="ORG-410",
            nome="FITA DE MICA 1230M 0,12MM X 25MM X 50M",
            espessura_mm=Decimal("0.120"),
            largura_mm=Decimal("25.00"),
            comprimento_rolo_m=Decimal("50.00"),
        )
        self.client.force_login(self.user)

        # Limite mínimo de 3 caracteres mantido
        resp_curto = self.client.get(reverse("organizador:buscar_materiais_catalogo"), {"q": "mi"})
        self.assertEqual(resp_curto.status_code, 200)
        self.assertEqual(resp_curto.json()["items"], [])

        # Termos parciais em qualquer ordem, preservando distinção 1230G vs 1230M
        resp_multi = self.client.get(
            reverse("organizador:buscar_materiais_catalogo"),
            {"q": "0.12 x 25 1230g mica", "categoria": "materia_prima"},
        )
        self.assertEqual(resp_multi.status_code, 200)
        itens = resp_multi.json()["items"]
        ids = [i["id"] for i in itens]
        self.assertIn(mica_g.id, ids)
        self.assertNotIn(mica_m.id, ids)
        match = next(i for i in itens if i["id"] == mica_g.id)
        self.assertIn("categoria_label", match)
        self.assertIn("resumo_curto", match)
