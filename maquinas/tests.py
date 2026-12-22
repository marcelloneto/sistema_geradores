import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    FerramentasFabricacao,
    FixacaoCuraIsolacao,
    Maquina,
    MateriaisBobinagemRoebel,
)
from calculos.calculos.compilador import CompiladorCalculos
from maquinas.prontuario_service import (
    _fmt_num,
    calcular_bobinagem_dinamico,
    salvar_secao_prontuario,
    serializar_prontuario_completo,
)
from materiais.models import Condutor, Fita, Isolacao, ResinaVerniz


class MaquinasFrontendTests(TestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user(username="tester_maquinas_frontend", password="123")
        self.client.force_login(usuario)

    def test_lista_e_prontuario_usam_urls_estaticas_absolutas(self):
        response = self.client.get("/maquinas/", HTTP_HOST="localhost")

        self.assertRegex(response.content.decode(), r'href="/static/react/styles\.css\?v=[^"]+"')
        self.assertRegex(response.content.decode(), r'src="/static/react/maquinas\.js\?v=[^"]+"')

        maquina = Maquina.objects.create(numero_serie="FRONTEND-001")
        prontuario = self.client.get(
            f"/maquinas/{maquina.pk}/",
            HTTP_HOST="localhost",
        )
        self.assertRegex(prontuario.content.decode(), r'href="/static/react/styles\.css\?v=[^"]+"')
        self.assertRegex(prontuario.content.decode(), r'src="/static/react/maquina_prontuario\.js\?v=[^"]+"')


class DadosFisicosMaquinaTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(username="tester_dados_fisicos")
        self.client.force_login(self.usuario)

    def salvar(self, maquina, aba, campos):
        return self.client.post(
            reverse("maquinas:api_prontuario_salvar", args=[maquina.pk]),
            {"tab_id": aba, "fields": campos},
            content_type="application/json",
        )

    def test_cadastro_em_kw_sem_fator_e_atualizacao_para_kva(self):
        response = self.client.post(
            reverse("maquinas:api_nova_maquina"),
            {"numero_serie": "NOMINAL-KW", "potencia_valor": "800,25", "potencia_unidade": "kW"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        maquina = Maquina.objects.get(numero_serie="NOMINAL-KW")
        self.assertEqual(maquina.potencia_kw, Decimal("800.25"))
        self.assertIsNone(maquina.potencia_kva)

        response = self.salvar(maquina, "dados_gerais", {"fator_potencia": "0,80"})
        self.assertEqual(response.status_code, 200, response.content)
        maquina.refresh_from_db()
        self.assertEqual(maquina.potencia_kw, Decimal("800.25"))
        self.assertEqual(maquina.potencia_kva, Decimal("1000.31"))
        caracteristicas = next(
            secao for secao in response.json()["tab"]["sections"] if secao["id"] == "caracteristicas"
        )
        campos = {campo["name"]: campo for campo in caracteristicas["fields"]}
        self.assertEqual(campos["potencia_valor"]["value"], "800.25")
        self.assertEqual(campos["potencia_unidade"]["value"], "kW")

        response = self.salvar(maquina, "dados_gerais", {
            "potencia_valor": "1200", "potencia_unidade": "kVA",
        })
        self.assertEqual(response.status_code, 200, response.content)
        maquina.refresh_from_db()
        self.assertIsNone(maquina.potencia_kw)
        self.assertEqual(maquina.potencia_kva, Decimal("1200"))

    def test_validacao_da_potencia_e_cadastro_legado(self):
        response = self.client.post(
            reverse("maquinas:api_nova_maquina"),
            {"numero_serie": "NOMINAL-KVA", "potencia_kva": "1200"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        maquina = Maquina.objects.get(numero_serie="NOMINAL-KVA")
        for unidade, valor, fator, campo in (
            ("MW", "800", "", "potencia_unidade"),
            ("kW", "NaN", "", "potencia_valor"),
            ("kW", "800", "1,20", "fator_potencia"),
        ):
            response = self.salvar(maquina, "dados_gerais", {
                "potencia_valor": valor, "potencia_unidade": unidade, "fator_potencia": fator,
            })
            self.assertEqual(response.status_code, 400, response.content)
            self.assertIn(campo, response.json()["errors"])
        maquina.refresh_from_db()
        self.assertEqual(maquina.potencia_kva, Decimal("1200"))
        self.assertIsNone(maquina.potencia_kw)

    def test_edita_lista_de_elementos_e_preserva_valor_ao_rejeitar_entrada(self):
        maquina = Maquina.objects.create(numero_serie="NOMINAL-ELEMENTOS")
        estator = DadosEstator.objects.create(maquina=maquina, numero_elementos="3")
        response = self.salvar(maquina, "estator", {"numero_elementos": "4,5; 8"})
        self.assertEqual(response.status_code, 200, response.content)
        campos = [
            campo for secao in response.json()["tab"]["sections"] for campo in secao["fields"]
        ]
        campo = next(campo for campo in campos if campo["name"] == "numero_elementos")
        self.assertEqual(campo["display"], "4, 5, 8")
        response = self.salvar(maquina, "estator", {"numero_elementos": "4, -5"})
        self.assertEqual(response.status_code, 400, response.content)
        estator.refresh_from_db()
        self.assertEqual(estator.numero_elementos, "4, 5, 8")
        response = self.salvar(maquina, "estator", {"numero_elementos": ""})
        self.assertEqual(response.status_code, 200, response.content)
        estator.refresh_from_db()
        self.assertEqual(estator.numero_elementos, "")


class ProntuarioBarrasEBobinagemTests(TestCase):
    def setUp(self):
        self.cond1 = Condutor.objects.create(
            nome="Condutor A", codigo_material="MAQ-C1", tipo_material="condutor", ativo=True
        )
        self.cond2 = Condutor.objects.create(
            nome="Condutor B", codigo_material="MAQ-C2", tipo_material="condutor", ativo=True
        )
        self.iso1 = Isolacao.objects.create(
            nome="Isolacao A", codigo_material="MAQ-I1", tipo_material="isolacao", ativo=True
        )
        self.fita1 = Fita.objects.create(
            nome="Fita A", codigo_material="MAQ-F1", tipo_material="fita", ativo=True
        )
        self.verniz1 = ResinaVerniz.objects.create(
            nome="Verniz A",
            codigo_material="MAQ-V1",
            tipo_material="resina_verniz",
            ativo=True,
        )

    def _criar_maquina_roebel(self, serie: str, iguais: bool = True) -> tuple[Maquina, DadosEstator]:
        maq = Maquina.objects.create(numero_serie=serie)
        est = DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            barras_topo_fundo_iguais=iguais,
        )
        return maq, est

    def test_rota_fabricacao_tem_16_etapas_e_mantem_rota_bobinagem(self):
        usuario = get_user_model().objects.create_user(username="tester_fabricacao_rota", password="123")
        self.client.force_login(usuario)
        maquina, _ = self._criar_maquina_roebel("PRONT-FAB-ROTA")
        resposta_fabricacao = self.client.get(f"/maquinas/{maquina.pk}/fabricacao/", HTTP_HOST="localhost")
        resposta_bobinagem = self.client.get(f"/maquinas/{maquina.pk}/bobinagem/", HTTP_HOST="localhost")

        self.assertEqual(resposta_fabricacao.status_code, 200)
        self.assertEqual(resposta_bobinagem.status_code, 200)
        dados = serializar_prontuario_completo(maquina, "fabricacao")
        aba = next(item for item in dados["tabs"] if item["id"] == "fabricacao")
        self.assertEqual(len(aba["fabricacao_positions"][0]["sections"]), 16)
        self.assertTrue(aba["ferramentas_sections"])

    def test_salvar_fabricacao_persiste_fixacoes_sem_apagar_bobinagem(self):
        usuario = get_user_model().objects.create_user(username="tester_fabricacao_salvar", password="123")
        self.client.force_login(usuario)
        maquina, _ = self._criar_maquina_roebel("PRONT-FAB-SALVAR")
        for posicao in ("topo", "fundo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=maquina, posicao=posicao, massa_condutiva=self.verniz1
            )

        resposta = self.client.post(
            reverse("maquinas:api_prontuario_salvar", args=[maquina.pk]),
            data=json.dumps({
                "tab_id": "fabricacao",
                "posicao": "compartilhada",
                "fields": {
                    "cura_cond_formas_qtd": 3,
                    "fixacoes_cura_isolacao": [
                        {"tipo": "barra_roscada", "tamanho": "M12", "comprimento_mm": "120", "quantidade": 4},
                        {"tipo": "porca", "tamanho": "M12", "comprimento_mm": "", "quantidade": 8},
                    ],
                },
            }),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 200, resposta.content.decode())
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maquina, posicao="topo").massa_condutiva_id,
            self.verniz1.pk,
        )
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maquina, posicao="fundo").massa_condutiva_id,
            self.verniz1.pk,
        )
        ferramentas = FerramentasFabricacao.objects.get(maquina=maquina)
        self.assertEqual(ferramentas.cura_cond_formas_qtd, 3)
        fixacoes = list(FixacaoCuraIsolacao.objects.filter(ferramentas=ferramentas))
        self.assertEqual(len(fixacoes), 2)
        self.assertEqual({item.tipo for item in fixacoes}, {"barra_roscada", "porca"})

    def test_secao_bobina_multiespiras_exibe_apenas_dimensoes_e_ate_h(self):
        maq = Maquina.objects.create(numero_serie="PRONT-GEO-MULTI")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")

        dados = serializar_prontuario_completo(maq, "geometricos")
        tab_geo = next(t for t in dados["tabs"] if t["id"] == "geometricos")
        sec_bobina = next(s for s in tab_geo["sections"] if s["id"] == "bobina")

        self.assertEqual(
            [(field["name"], field["label"]) for field in sec_bobina["fields"]],
            [
                ("bobina_e", "E"),
                ("bobina_f", "F"),
                ("bobina_g", "G"),
                ("bobina_h", "H"),
            ],
        )
        self.assertNotIn("barras_toggle", sec_bobina)

    def test_secao_bobina_roebel_pareia_somente_dimensoes_e_ate_h(self):
        maq, _ = self._criar_maquina_roebel("PRONT-GEO-ROEBEL")

        dados = serializar_prontuario_completo(maq, "geometricos")
        tab_geo = next(t for t in dados["tabs"] if t["id"] == "geometricos")
        sec_bobina = next(s for s in tab_geo["sections"] if s["id"] == "bobina")

        self.assertEqual(
            [pair["label_igual"] for pair in sec_bobina["barras_toggle"]["pairs"]],
            ["E", "F", "G", "H"],
        )
        self.assertEqual(
            {field["name"] for field in sec_bobina["fields"]},
            {
                "bobina_e",
                "bobina_f",
                "bobina_g",
                "bobina_h",
                "bobina_topo_e",
                "bobina_topo_f",
                "bobina_topo_g",
                "bobina_topo_h",
            },
        )

    def test_secao_condutor_multiespiras_exibe_uma_apresentacao(self):
        maq = Maquina.objects.create(numero_serie="PRONT-COND-MULTI")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")

        dados = serializar_prontuario_completo(maq, "geometricos")
        tab_geo = next(t for t in dados["tabs"] if t["id"] == "geometricos")
        sec_condutor = next(s for s in tab_geo["sections"] if s["id"] == "condutor")

        self.assertEqual(
            [field["name"] for field in sec_condutor["fields"]],
            ["condutor_e", "condutor_f", "condutor_E_iso", "condutor_F_iso"],
        )
        self.assertNotIn("barras_toggle", sec_condutor)

    def test_secao_condutor_roebel_mantem_campos_de_topo_e_fundo(self):
        maq, _ = self._criar_maquina_roebel("PRONT-COND-ROEBEL")

        dados = serializar_prontuario_completo(maq, "geometricos")
        tab_geo = next(t for t in dados["tabs"] if t["id"] == "geometricos")
        sec_condutor = next(s for s in tab_geo["sections"] if s["id"] == "condutor")

        self.assertEqual(len(sec_condutor["barras_toggle"]["pairs"]), 4)
        self.assertEqual(
            {field["name"] for field in sec_condutor["fields"]},
            {
                "condutor_e",
                "condutor_f",
                "condutor_E_iso",
                "condutor_F_iso",
                "condutor_topo_e",
                "condutor_topo_f",
                "condutor_topo_E_iso",
                "condutor_topo_F_iso",
            },
        )

    def test_selecao_protecao_exige_escolha_explicita_do_tipo(self):
        maq = Maquina.objects.create(numero_serie="PRONT-PROTECAO-DUPLA")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")

        ok, resposta = salvar_secao_prontuario(
            maq,
            "bobinagem",
            {
                "verniz_condutivo": str(self.verniz1.pk),
                "fita_condutiva": str(self.fita1.pk),
                "verniz_semicondutivo": str(self.verniz1.pk),
                "fita_semicondutiva": str(self.fita1.pk),
            },
            posicao="unica",
        )

        self.assertFalse(ok)
        self.assertEqual(
            set(resposta["errors"]),
            {
                "protecao_condutiva_tipo",
                "protecao_semicondutiva_tipo",
            },
        )
        self.assertFalse(MateriaisBobinagemRoebel.objects.filter(maquina=maq).exists())

    def test_secoes_protecao_expoem_seletor_de_tipo(self):
        maq = Maquina.objects.create(numero_serie="PRONT-PROTECAO-TIPO")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")

        dados = serializar_prontuario_completo(maq, "bobinagem")
        fabricacao = next(tab for tab in dados["tabs"] if tab["id"] == "fabricacao")
        sections = fabricacao["fabricacao_positions"][0]["sections"]
        condutivo = next(section for section in sections if section["id"] == "supressao_corona")
        semicondutivo = condutivo

        self.assertEqual(
            next(
                field for field in condutivo["fields"]
                if field["name"] == "protecao_condutiva_tipo"
            )["options"],
            [{"value": "verniz", "label": "Verniz"}, {"value": "fita", "label": "Fita"}],
        )
        self.assertEqual(
            next(
                field for field in semicondutivo["fields"]
                if field["name"] == "protecao_semicondutiva_tipo"
            )["options"],
            [{"value": "verniz", "label": "Verniz"}, {"value": "fita", "label": "Fita"}],
        )

    def test_selecao_protecao_limpa_a_alternativa_salva(self):
        maq = Maquina.objects.create(numero_serie="PRONT-PROTECAO-TROCA")
        DadosEstator.objects.create(maquina=maq, tipo_bobina="multiespiras")
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq,
            posicao="unica",
            verniz_condutivo=self.verniz1,
            fita_condutiva=self.fita1,
            verniz_semicondutivo=self.verniz1,
            fita_semicondutiva=self.fita1,
        )

        ok, _ = salvar_secao_prontuario(
            maq,
            "bobinagem",
            {
                "protecao_condutiva_tipo": "fita",
                "verniz_condutivo": "",
                "fita_condutiva": str(self.fita1.pk),
                "protecao_semicondutiva_tipo": "verniz",
                "verniz_semicondutivo": str(self.verniz1.pk),
                "fita_semicondutiva": "",
            },
            posicao="unica",
        )

        self.assertTrue(ok)
        materiais = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="unica")
        self.assertEqual(materiais.protecao_condutiva_tipo, "fita")
        self.assertIsNone(materiais.verniz_condutivo_id)
        self.assertEqual(materiais.fita_condutiva_id, self.fita1.pk)
        self.assertEqual(materiais.protecao_semicondutiva_tipo, "verniz")
        self.assertEqual(materiais.verniz_semicondutivo_id, self.verniz1.pk)
        self.assertIsNone(materiais.fita_semicondutiva_id)

    def test_bobinagem_sem_abas_quando_iguais_e_com_abas_quando_diferentes(self):
        maq, est = self._criar_maquina_roebel("PRONT-01", iguais=True)
        dados = serializar_prontuario_completo(maq, "bobinagem")
        tab_bob = next(t for t in dados["tabs"] if t["id"] == "bobinagem")
        self.assertEqual(tab_bob["bobinagem_mode"], "iguais")
        self.assertEqual(len(tab_bob["bobinagem_positions"]), 1)
        self.assertEqual(tab_bob["bobinagem_positions"][0]["posicao"], "compartilhada")
        tab_fab = next(t for t in dados["tabs"] if t["id"] == "fabricacao")
        campos_roebel = {
            campo["name"]: campo["label"]
            for secao in tab_fab["fabricacao_positions"][0]["sections"]
            for campo in secao["fields"]
        }
        self.assertEqual(
            campos_roebel["isolacao_condutores"],
            "Isola\u00e7\u00e3o da transposi\u00e7\u00e3o",
        )
        self.assertEqual(campos_roebel["isolacao_principal"], "Isola\u00e7\u00e3o principal")
        self.assertEqual(
            campos_roebel["isolacao_entre_colunas"],
            "Isola\u00e7\u00e3o entre colunas (Roebel)",
        )

        # Desmarca igualdade -> passa para modo separado imediatamente
        ok, resp = salvar_secao_prontuario(
            maq, "estator", {"barras_topo_fundo_iguais": False}
        )
        self.assertTrue(ok)
        tab_bob_sep = next(t for t in resp["tabs_atualizadas"] if t["id"] == "bobinagem")
        self.assertEqual(tab_bob_sep["bobinagem_mode"], "separadas")
        self.assertEqual(
            [p["posicao"] for p in tab_bob_sep["bobinagem_positions"]],
            ["topo", "fundo"],
        )

        # Multiespiras mantém posição unica
        est.tipo_bobina = "multiespiras"
        est.save()
        dados_m = serializar_prontuario_completo(maq, "bobinagem")
        tab_bob_m = next(t for t in dados_m["tabs"] if t["id"] == "bobinagem")
        self.assertEqual(tab_bob_m["bobinagem_mode"], "unica")
        self.assertEqual(
            [p["posicao"] for p in tab_bob_m["bobinagem_positions"]],
            ["unica"],
        )
        tab_fab_m = next(t for t in dados_m["tabs"] if t["id"] == "fabricacao")
        campos_multi = {
            campo["name"]: campo["label"]
            for secao in tab_fab_m["fabricacao_positions"][0]["sections"]
            for campo in secao["fields"]
        }
        self.assertEqual(
            campos_multi["isolacao_condutores"],
            "Isola\u00e7\u00e3o entre espiras",
        )
        self.assertEqual(
            campos_multi["isolacao_panqueca"],
            "Isola\u00e7\u00e3o da panqueca (etapa preliminar)",
        )
        self.assertEqual(campos_multi["isolacao_principal"], "Isola\u00e7\u00e3o principal")
        self.assertNotIn("condutor_topo", campos_multi)
        self.assertEqual(campos_multi["condutor"], "Condutor")

    def test_fabricacao_cavalete_e_roebel_nao_exibem_condutor_topo_duplicado(self):
        maq_cav = Maquina.objects.create(numero_serie="PRONT-FAB-CAVALETE")
        DadosEstator.objects.create(
            maquina=maq_cav,
            tipo_bobina="multiespiras",
            tipo_bobinado="cavalete",
        )
        dados_cav = serializar_prontuario_completo(maq_cav, "fabricacao")
        tab_cav = next(t for t in dados_cav["tabs"] if t["id"] == "fabricacao")
        self.assertEqual(len(tab_cav["fabricacao_positions"]), 1)
        self.assertEqual(tab_cav["fabricacao_positions"][0]["title"], "Bobina cavalete")
        sec_corte_cav = next(
            s for s in tab_cav["fabricacao_positions"][0]["sections"] if s["id"] == "corte_condutores"
        )
        self.assertEqual(
            [(f["name"], f["label"]) for f in sec_corte_cav["fields"]],
            [("condutor", "Condutor")],
        )

        maq_roe, _ = self._criar_maquina_roebel("PRONT-FAB-ROEBEL-COND", iguais=False)
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_roe,
            posicao="topo",
            condutor_topo=self.cond1,
        )
        dados_roe = serializar_prontuario_completo(maq_roe, "fabricacao")
        tab_roe = next(t for t in dados_roe["tabs"] if t["id"] == "fabricacao")
        pos_topo, pos_fundo = tab_roe["fabricacao_positions"]
        sec_topo = next(s for s in pos_topo["sections"] if s["id"] == "corte_condutores")
        sec_fundo = next(s for s in pos_fundo["sections"] if s["id"] == "corte_condutores")
        self.assertEqual(
            [(f["name"], f["label"]) for f in sec_topo["fields"]],
            [("condutor", "Condutor \u2014 Barra de Topo")],
        )
        self.assertEqual(sec_topo["fields"][0]["value"], str(self.cond1.pk))
        self.assertEqual(
            [(f["name"], f["label"]) for f in sec_fundo["fields"]],
            [("condutor", "Condutor \u2014 Barra de Fundo")],
        )

    def test_salvamento_compartilhado_cria_e_grava_em_topo_e_fundo(self):
        maq, _ = self._criar_maquina_roebel("PRONT-02", iguais=True)
        # Garante que topo e fundo não existem inicialmente
        MateriaisBobinagemRoebel.objects.filter(maquina=maq).delete()

        ok, _ = salvar_secao_prontuario(
            maq,
            "bobinagem",
            {
                "condutor": str(self.cond1.id),
                "isolacao_principal": str(self.iso1.id),
                "sobreposicao_iso_principal": "60",
            },
            posicao="compartilhada",
        )
        self.assertTrue(ok)

        topo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="topo")
        fundo = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="fundo")
        self.assertEqual(topo.condutor_id, self.cond1.id)
        self.assertEqual(fundo.condutor_id, self.cond1.id)
        self.assertEqual(topo.isolacao_principal_id, self.iso1.id)
        self.assertEqual(fundo.isolacao_principal_id, self.iso1.id)
        self.assertEqual(topo.sobreposicao_iso_principal, Decimal("60"))
        self.assertEqual(fundo.sobreposicao_iso_principal, Decimal("60"))

    def test_divergencia_nao_escolhida_silenciosamente_no_modo_compartilhado(self):
        maq, _ = self._criar_maquina_roebel("PRONT-03", iguais=True)
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq, posicao="topo", condutor=self.cond1, isolacao_principal=self.iso1
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq, posicao="fundo", condutor=self.cond2, isolacao_principal=self.iso1
        )

        dados = serializar_prontuario_completo(maq, "bobinagem")
        tab_fab = next(t for t in dados["tabs"] if t["id"] == "fabricacao")
        posicoes = tab_fab["fabricacao_positions"]
        campos_por_posicao = [
            {f["name"]: f for secao in pos["sections"] for f in secao["fields"]}
            for pos in posicoes
        ]
        self.assertEqual(campos_por_posicao[0]["condutor"]["value"], str(self.cond1.id))
        self.assertEqual(campos_por_posicao[1]["condutor"]["value"], str(self.cond2.id))
        self.assertEqual(campos_por_posicao[0]["isolacao_principal"]["value"], str(self.iso1.id))

        # Usuário seleciona valor comum -> grava nos dois
        ok, _ = salvar_secao_prontuario(
            maq,
            "bobinagem",
            {"condutor": str(self.cond1.id)},
            posicao="compartilhada",
        )
        self.assertTrue(ok)
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="topo").condutor_id,
            self.cond1.id,
        )
        self.assertEqual(
            MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao="fundo").condutor_id,
            self.cond1.id,
        )

    def test_numero_total_barras_par_impar_e_condutores(self):
        maq, est = self._criar_maquina_roebel("PRONT-04", iguais=True)

        # Total par com igualdade marcada -> metade em topo e metade em fundo, sem alterar numero_bobinas
        ok, _ = salvar_secao_prontuario(
            maq,
            "estator",
            {
                "numero_barras_total": "480",
                "condutores_barra_fundo": "56",
                "barras_topo_fundo_iguais": True,
            },
        )
        self.assertTrue(ok)
        est.refresh_from_db()
        self.assertEqual(est.numero_barras_topo, 240)
        self.assertEqual(est.numero_barras_fundo, 240)
        self.assertIsNone(est.numero_bobinas)
        self.assertEqual(est.condutores_barra_topo, 56)
        self.assertEqual(est.condutores_barra_fundo, 56)

        # Total ímpar -> rejeitado sem arredondar
        ok_imp, resp_imp = salvar_secao_prontuario(
            maq, "estator", {"numero_barras_total": "481"}
        )
        self.assertFalse(ok_imp)
        self.assertIn("numero_barras_total", resp_imp["errors"])
        est.refresh_from_db()
        self.assertEqual(est.numero_barras_topo, 240)
        self.assertEqual(est.numero_barras_fundo, 240)

        # Opção desmarcada -> total continua dividido igualmente, condutores separados
        ok_sep, _ = salvar_secao_prontuario(
            maq,
            "estator",
            {
                "barras_topo_fundo_iguais": False,
                "numero_barras_total": "360",
                "condutores_barra_topo": "48",
                "condutores_barra_fundo": "52",
            },
        )
        self.assertTrue(ok_sep)
        est.refresh_from_db()
        self.assertEqual(est.numero_barras_topo, 180)
        self.assertEqual(est.numero_barras_fundo, 180)
        self.assertEqual(est.condutores_barra_topo, 48)
        self.assertEqual(est.condutores_barra_fundo, 52)

        # Serialização exibe a soma (360)
        dados = serializar_prontuario_completo(maq, "estator")
        tab_est = next(t for t in dados["tabs"] if t["id"] == "estator")
        f_tot = next(
            f for f in tab_est["sections"][0]["fields"] if f["name"] == "numero_barras_total"
        )
        self.assertEqual(f_tot["value"], "360")
        self.assertEqual(f_tot["label"], "Nº de barras")

    def test_calculo_bobinagem_por_posicao_topo_fundo_e_consolidado(self):
        # Condutores com seções distintas para gerar pesos diferentes entre topo e fundo
        cond_topo = Condutor.objects.create(
            nome="Condutor Topo",
            codigo_material="MAQ-CT",
            tipo_material="condutor",
            forma="retangular",
            largura_mm=Decimal("10.00"),
            altura_mm=Decimal("2.00"),
            densidade_kg_m3=Decimal("8960"),
            ativo=True,
        )
        cond_fundo = Condutor.objects.create(
            nome="Condutor Fundo",
            codigo_material="MAQ-CF",
            tipo_material="condutor",
            forma="retangular",
            largura_mm=Decimal("8.00"),
            altura_mm=Decimal("2.00"),
            densidade_kg_m3=Decimal("8960"),
            ativo=True,
        )

        maq = Maquina.objects.create(numero_serie="PRONT-CALC-01")
        est = DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            barras_topo_fundo_iguais=False,
            numero_barras_topo=100,
            numero_barras_fundo=100,
            condutores_barra_topo=40,
            condutores_barra_fundo=30,
        )
        DadosGeometricosMaquina.objects.create(
            maquina=maq,
            ranhura_a=Decimal("20"),
            ranhura_b=Decimal("80"),
            ranhura_c=Decimal("15"),
            ranhura_d=Decimal("10"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq,
            barras_topo_fundo_iguais=False,
            fundo_a=Decimal("500"),
            fundo_b=Decimal("500"),
            fundo_c=Decimal("100"),
            fundo_d=Decimal("100"),
            fundo_l=Decimal("1000"),
            topo_a=Decimal("550"),
            topo_b=Decimal("550"),
            topo_c=Decimal("100"),
            topo_d=Decimal("100"),
            topo_l=Decimal("1000"),
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq, posicao="topo", condutor=cond_topo
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq, posicao="fundo", condutor=cond_fundo
        )

        comp = CompiladorCalculos(maquina=maq).executar()
        esperado_topo = f"{_fmt_num(comp['topo'].peso_cobre_total_kg)} kg"
        esperado_fundo = f"{_fmt_num(comp['fundo'].peso_cobre_total_kg)} kg"
        esperado_cons = f"{_fmt_num(comp['consolidado']['peso_cobre_total_kg'])} kg"
        self.assertNotEqual(esperado_topo, esperado_fundo)
        self.assertNotEqual(esperado_topo, esperado_cons)

        # Aba Barra de Topo -> somente resultado de topo
        res_topo = calcular_bobinagem_dinamico(maq, posicao="topo")
        self.assertEqual(res_topo["escopo"], "topo")
        metricas_t = {m["label"]: m["valor"] for m in res_topo["campos"]["condutor"]["metricas"]}
        self.assertEqual(metricas_t["Cobre total"], esperado_topo)

        # Aba Barra de Fundo -> somente resultado de fundo
        res_fundo = calcular_bobinagem_dinamico(maq, posicao="fundo")
        self.assertEqual(res_fundo["escopo"], "fundo")
        metricas_f = {m["label"]: m["valor"] for m in res_fundo["campos"]["condutor"]["metricas"]}
        self.assertEqual(metricas_f["Cobre total"], esperado_fundo)

        # Com barras iguais (página sem abas) -> resultado consolidado
        est.barras_topo_fundo_iguais = True
        est.save()
        maq.refresh_from_db()
        comp_iguais = CompiladorCalculos(maquina=maq).executar()
        esperado_cons_iguais = f"{_fmt_num(comp_iguais['consolidado']['peso_cobre_total_kg'])} kg"
        res_comp = calcular_bobinagem_dinamico(maq, posicao="compartilhada")
        self.assertEqual(res_comp["escopo"], "consolidado")
        metricas_c = {m["label"]: m["valor"] for m in res_comp["campos"]["condutor"]["metricas"]}
        self.assertEqual(metricas_c["Cobre total"], esperado_cons_iguais)


    def test_metricas_armalon_exibem_rolos_e_rendimento(self):
        from types import SimpleNamespace
        from maquinas.prontuario.bobinagem import _extrair_metricas_lado

        materiais = MateriaisBobinagemRoebel(isolacao_antiaderente_id=self.iso1.id)
        lado = SimpleNamespace(
            resultado_armalon={
                "metros_total": Decimal("30"),
                "metros_total_margem": Decimal("33"),
                "rolos_total_margem": 1,
                "pecas_por_rolo": 75,
            }
        )
        consolidado = {
            "armalon_metros_total": Decimal("30"),
            "armalon_metros_margem": Decimal("33"),
            "armalon_rolos_margem": 1,
            "armalon_pecas_por_rolo": 75,
        }

        campos = _extrair_metricas_lado(
            materiais,
            lado,
            consolidado,
            usar_lado_especifico=True,
            is_multiespira=True,
            qtd_barras=2,
        )
        metricas = {item["label"]: item["valor"] for item in campos["isolacao_antiaderente"]["metricas"]}
        self.assertEqual(metricas["Rolos"], "1 un.")
        self.assertEqual(metricas["Rendimento"], "75 bobinas/rolo")

    def test_resumo_ferramentas_automaticas_usa_total_compilado_e_override(self):
        from types import SimpleNamespace
        from maquinas.prontuario.fabricacao import (
            calcular_ferramentas_automaticas,
            calcular_fixacoes_cura_condutores_roebel,
        )

        # Cálculo por lote de 50 barras Roebel (arredondamento para cima no lote, não proporcional)
        for qtd_barras, lotes_esp, br_esp, porca_esp in (
            (0, 0, 0, 0),
            (1, 1, 6, 96),
            (50, 1, 6, 96),
            (51, 2, 12, 192),
            (120, 3, 18, 288),
            (576, 12, 72, 1152),
        ):
            with self.subTest(qtd_barras=qtd_barras):
                res = calcular_fixacoes_cura_condutores_roebel(qtd_barras)
                self.assertEqual(res["lotes"], lotes_esp)
                self.assertEqual(res["barra_roscada_1"], br_esp)
                self.assertEqual(res["porca_1"], porca_esp)

        automatico_multi = calcular_ferramentas_automaticas({"is_multiespira": True, "quantidade_barras_considerada": 7})
        self.assertEqual(automatico_multi["etiquetas"]["efetivo"], 7)
        self.assertEqual(automatico_multi["lixas"]["efetivo"], 14)
        self.assertIsNone(automatico_multi["cura_cond_barra_roscada_1"]["automatico"])
        self.assertIsNone(automatico_multi["cura_cond_porca_1"]["automatico"])

        automatico_roebel = calcular_ferramentas_automaticas({"is_multiespira": False, "quantidade_barras_considerada": 120})
        self.assertEqual(automatico_roebel["cura_cond_barra_roscada_1"]["lotes"], 3)
        self.assertEqual(automatico_roebel["cura_cond_barra_roscada_1"]["automatico"], 18)
        self.assertEqual(automatico_roebel["cura_cond_barra_roscada_1"]["efetivo"], 18)
        self.assertEqual(automatico_roebel["cura_cond_porca_1"]["automatico"], 288)
        self.assertEqual(automatico_roebel["cura_cond_porca_1"]["efetivo"], 288)

        manual = calcular_ferramentas_automaticas(
            {"is_multiespira": False, "quantidade_barras_considerada": 120},
            SimpleNamespace(
                etiquetas_qtd_manual=12,
                acab_cond_lixas_qtd_manual=9,
                cura_cond_barra_roscada_qtd=24,
                cura_cond_porca_qtd=0,
            ),
        )
        self.assertEqual(manual["etiquetas"]["automatico"], 120)
        self.assertEqual(manual["etiquetas"]["efetivo"], 12)
        self.assertEqual(manual["lixas"]["efetivo"], 9)
        self.assertEqual(manual["cura_cond_barra_roscada_1"]["automatico"], 18)
        self.assertEqual(manual["cura_cond_barra_roscada_1"]["efetivo"], 24)
        self.assertEqual(manual["cura_cond_porca_1"]["automatico"], 288)
        self.assertEqual(manual["cura_cond_porca_1"]["efetivo"], 0)

        # Prontuário serializa subtítulo e rótulos de ajuste manual em Roebel
        maq, est = self._criar_maquina_roebel("PRONT-FIX-ROEBEL-120", iguais=True)
        est.numero_barras_topo = 60
        est.numero_barras_fundo = 60
        est.save()
        pront = serializar_prontuario_completo(maq, "fabricacao")
        tab_fab = next(t for t in pront["tabs"] if t["id"] == "fabricacao")
        sec_cura = next(s for s in tab_fab["ferramentas_sections"] if s["id"] == "ferramentas_cura_condutores")
        self.assertIn("3 lote(s)", sec_cura["subtitle"])
        self.assertIn('Barra roscada 1": 18 un.', sec_cura["subtitle"])
        self.assertIn('Porca 1": 288 un.', sec_cura["subtitle"])
        rotulos = {f["name"]: f["label"] for f in sec_cura["fields"]}
        self.assertEqual(rotulos["cura_cond_barra_roscada_qtd"], 'Barra roscada 1" (ajuste manual)')
        self.assertEqual(rotulos["cura_cond_porca_qtd"], 'Porca 1" (ajuste manual)')

    def test_prontuario_persiste_roebel_dupla_e_oculta_parametros_especificos_na_multiespira(self):
        maq, est = self._criar_maquina_roebel("PRONT-ROEBEL-DUPLA", iguais=True)
        resultado = serializar_prontuario_completo(maq, "bobinagem")
        tab = next(t for t in resultado["tabs"] if t["id"] == "fabricacao")
        nomes = {
            campo["name"]
            for pos in tab["fabricacao_positions"]
            for secao in pos["sections"]
            for campo in secao["fields"]
        }
        self.assertTrue({"isolacao_entre_colunas", "comprimento_transposicao_mm", "n_transposicao"} <= nomes)

        ok, resposta = salvar_secao_prontuario(
            maq,
            "estator",
            {
                "tipo_bobina": "barra_roebel",
                "tipo_bobinado": "ondulado",
                "tipo_construcao_roebel": "dupla",
            },
        )
        self.assertTrue(ok, resposta)
        est.refresh_from_db()
        self.assertEqual(est.tipo_construcao_roebel, "dupla")

        ok, resposta = salvar_secao_prontuario(
            maq,
            "bobinagem",
            {
                "isolacao_entre_colunas": str(self.iso1.id),
                "comprimento_transposicao_mm": "40",
                "n_transposicao": "24",
            },
            posicao="compartilhada",
        )
        self.assertTrue(ok, resposta)
        for posicao in ("topo", "fundo"):
            materiais = MateriaisBobinagemRoebel.objects.get(maquina=maq, posicao=posicao)
            self.assertEqual(materiais.isolacao_entre_colunas_id, self.iso1.id)
            self.assertEqual(materiais.comprimento_transposicao_mm, Decimal("40"))
            self.assertEqual(materiais.n_transposicao, 24)

        ok, resposta = salvar_secao_prontuario(
            maq,
            "estator",
            {"tipo_bobina": "barra_roebel", "tipo_bobinado": "cavalete"},
        )
        self.assertFalse(ok)
        self.assertIn("tipo_bobinado", resposta["errors"])

        maq_multi = Maquina.objects.create(numero_serie="PRONT-ROEBEL-NAO-MULTI")
        DadosEstator.objects.create(maquina=maq_multi, tipo_bobina="multiespiras")
        dados_multi = serializar_prontuario_completo(maq_multi, "bobinagem")
        tab_multi = next(t for t in dados_multi["tabs"] if t["id"] == "bobinagem")
        nomes_multi = {
            campo["name"]
            for secao in tab_multi["sections"]
            for campo in secao["fields"]
        }
        tab_fab_multi = next(t for t in dados_multi["tabs"] if t["id"] == "fabricacao")
        nomes_fab_multi = {
            campo["name"]
            for pos in tab_fab_multi["fabricacao_positions"]
            for secao in pos["sections"]
            for campo in secao["fields"]
        }
        self.assertTrue({"isolacao_panqueca", "sobreposicao_iso_panqueca"} <= nomes_fab_multi)
        self.assertTrue(
            {"isolacao_entre_colunas", "comprimento_transposicao_mm", "n_transposicao"}.isdisjoint(nomes_fab_multi)
        )
        self.assertTrue({"isolacao_panqueca", "sobreposicao_iso_panqueca"}.isdisjoint(nomes_multi))


class FiltroFinalidadeMaquinasTests(TestCase):
    def setUp(self):
        self.iso_principal = Isolacao.objects.create(
            codigo_material="MAQ-FIN-I1", nome="Mica Principal", finalidades=["principal"], ativo=True
        )
        self.iso_principal_inativa = Isolacao.objects.create(
            codigo_material="MAQ-FIN-I2", nome="Mica Principal Inativa", finalidades=["principal"], ativo=False
        )
        self.iso_estrutural = Isolacao.objects.create(
            codigo_material="MAQ-FIN-I3", nome="Placa Estrutural", finalidades=["estrutural"], ativo=True
        )
        self.fita_condutiva = Fita.objects.create(
            codigo_material="MAQ-FIN-F1", nome="Fita Condutiva", finalidades=["condutiva"], ativo=True
        )
        self.fita_semicondutiva = Fita.objects.create(
            codigo_material="MAQ-FIN-F2", nome="Fita Semicondutiva", finalidades=["semicondutiva"], ativo=True
        )
        self.maq = Maquina.objects.create(numero_serie="MAQ-FIN-001")
        DadosEstator.objects.create(maquina=self.maq, tipo_bobina="barra_roebel")

    def test_form_filtra_querysets_preserva_inativo_compativel_e_rejeita_incompativel(self):
        from maquinas.forms import MateriaisBobinagemRoebelForm

        # Novo registro: apenas ativos compatíveis
        form_novo = MateriaisBobinagemRoebelForm()
        self.assertEqual(
            set(form_novo.fields["isolacao_principal"].queryset.values_list("id", flat=True)),
            {self.iso_principal.id},
        )
        self.assertEqual(
            set(form_novo.fields["fita_condutiva"].queryset.values_list("id", flat=True)),
            {self.fita_condutiva.id},
        )
        self.assertEqual(
            set(form_novo.fields["fita_semicondutiva"].queryset.values_list("id", flat=True)),
            {self.fita_semicondutiva.id},
        )

        # Registro existente com inativo compatível preserva o valor atual no queryset
        mat_inativo_ok = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq,
            posicao="topo",
            isolacao_principal=self.iso_principal_inativa,
        )
        form_inativo = MateriaisBobinagemRoebelForm(instance=mat_inativo_ok)
        self.assertIn(
            self.iso_principal_inativa.id,
            set(form_inativo.fields["isolacao_principal"].queryset.values_list("id", flat=True)),
        )
        self.assertEqual(form_inativo.selecoes_legadas_incompativeis, {})

        # Registro existente com material incompatível sinaliza legado e rejeita POST com ID incompatível
        mat_incomp = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq,
            posicao="fundo",
            isolacao_principal=self.iso_estrutural,
            fita_condutiva=self.fita_semicondutiva,
        )
        form_leg = MateriaisBobinagemRoebelForm(instance=mat_incomp)
        self.assertIn("isolacao_principal", form_leg.selecoes_legadas_incompativeis)
        self.assertIn("fita_condutiva", form_leg.selecoes_legadas_incompativeis)
        self.assertNotIn(
            self.iso_estrutural.id,
            set(form_leg.fields["isolacao_principal"].queryset.values_list("id", flat=True)),
        )

        form_post_invalido = MateriaisBobinagemRoebelForm(
            data={
                "isolacao_principal": str(self.iso_estrutural.id),
                "fita_condutiva": str(self.fita_semicondutiva.id),
                "sobreposicao_iso_principal": "50.00",
                "sobreposicao_semicondutiva": "50.00",
                "comprimento_semicondutiva_cabeceira_mm": "200.00",
                "sobreposicao_fibra_vidro": "30.00",
                "sobressalente_bobinas": "0",
                "coeficiente_seguranca_bobinas": "1.00",
            },
            instance=mat_incomp,
        )
        self.assertFalse(form_post_invalido.is_valid())
        self.assertIn("isolacao_principal", form_post_invalido.errors)
        self.assertIn("fita_condutiva", form_post_invalido.errors)

    def test_filtro_transposicao_roebel_vs_entre_espiras_multiespiras_e_limpeza_legada(self):
        from maquinas.forms import MateriaisBobinagemRoebelForm

        iso_transp = Isolacao.objects.create(
            codigo_material="MAQ-FIN-TR", nome="Nomex Transposição", finalidades=["condutores"], ativo=True
        )
        iso_espiras = Isolacao.objects.create(
            codigo_material="MAQ-FIN-ESP", nome="Fita Entre Espiras", finalidades=["entre_espiras"], ativo=True
        )

        # Roebel (topo/fundo): Isolação da transposição aceita apenas "condutores", rejeitando "entre_espiras"
        mat_roebel = MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq,
            posicao="topo",
            isolacao_condutores=iso_espiras,
        )
        form_roebel = MateriaisBobinagemRoebelForm(instance=mat_roebel)
        ids_roebel = set(form_roebel.fields["isolacao_condutores"].queryset.values_list("id", flat=True))
        self.assertEqual(ids_roebel, {iso_transp.id})
        self.assertIn("isolacao_condutores", form_roebel.selecoes_legadas_incompativeis)
        self.assertIn("condutores", form_roebel.selecoes_legadas_incompativeis["isolacao_condutores"]["mensagem"])

        # Rejeita salvar material apenas entre_espiras em Roebel
        ok_incomp, resp_incomp = salvar_secao_prontuario(
            self.maq,
            "fabricacao",
            {"isolacao_condutores": str(iso_espiras.id)},
            posicao="topo",
        )
        self.assertFalse(ok_incomp)
        self.assertIn("isolacao_condutores", resp_incomp["errors"])

        # Permite limpar (não preencher) inclusive quando havia seleção legada incompatível
        ok_vazio, resp_vazio = salvar_secao_prontuario(
            self.maq,
            "fabricacao",
            {
                "isolacao_condutores": "",
                "isolacao_entre_colunas": "",
                "comprimento_transposicao_mm": "40.00",
                "n_transposicao": "",
            },
            posicao="topo",
        )
        self.assertTrue(ok_vazio, resp_vazio)
        mat_roebel.refresh_from_db()
        self.assertIsNone(mat_roebel.isolacao_condutores_id)
        self.assertIsNone(mat_roebel.isolacao_entre_colunas_id)
        self.assertIsNone(mat_roebel.n_transposicao)

        # Multiespiras (unica): Isolação entre espiras aceita apenas "entre_espiras", excluindo "condutores"
        maq_multi = Maquina.objects.create(numero_serie="MAQ-FIN-MULTI-001")
        DadosEstator.objects.create(maquina=maq_multi, tipo_bobina="multiespiras")
        mat_multi = MateriaisBobinagemRoebel.objects.create(maquina=maq_multi, posicao="unica")
        form_multi = MateriaisBobinagemRoebelForm(instance=mat_multi)
        ids_multi = set(form_multi.fields["isolacao_condutores"].queryset.values_list("id", flat=True))
        self.assertEqual(ids_multi, {iso_espiras.id})

        ok_multi_vazio, resp_multi_vazio = salvar_secao_prontuario(
            maq_multi,
            "fabricacao",
            {"isolacao_condutores": "", "isolacao_panqueca": ""},
            posicao="unica",
        )
        self.assertTrue(ok_multi_vazio, resp_multi_vazio)

class VariacoesBobinaProntuarioTests(TestCase):

    def test_cavalete_tem_card_de_passos_e_croqui_proprio(self):
        maquina = Maquina.objects.create(numero_serie="VAR-BOB-CARDS")
        estator = DadosEstator.objects.create(
            maquina=maquina, tipo_bobina="multiespiras", tipo_bobinado="cavalete", numero_bobinas=2, passo=20
        )
        bobina = DadosConstrutivosBobina.objects.create(maquina=maquina, croqui_j=25, croqui_l=75, croqui_k=1150)

        dados = serializar_prontuario_completo(maquina, "estator")
        abas = {aba["id"]: aba for aba in dados["tabs"]}
        secoes = {secao["id"]: secao for secao in abas["estator"]["sections"]}
        campos_passos = {campo["name"] for campo in secoes["passos_cavalete"]["fields"]}
        self.assertEqual(campos_passos, {"passo", "numero_bobinas", "possui_varios_tamanhos_bobina"})
        self.assertTrue(campos_passos.isdisjoint(campo["name"] for campo in secoes["bobinado"]["fields"]))
        croqui = next(secao for secao in abas["construtivos"]["sections"] if secao["id"] == "croqui")
        self.assertFalse(croqui.get("image_url"))
        self.assertEqual(
            {campo["name"] for campo in croqui["fields"]},
            {"croqui_k", "comprimento_cabeceira_cavalete_mm", "raio_cabeceira_cavalete_mm", "croqui_ponta"},
        )

        ok, resposta = salvar_secao_prontuario(maquina, "construtivos", {
            "comprimento_cabeceira_cavalete_mm": "100",
            "raio_cabeceira_cavalete_mm": "12,5",
        })
        self.assertTrue(ok, resposta)
        bobina.refresh_from_db()
        self.assertEqual((bobina.croqui_j, bobina.croqui_l), (Decimal("25"), Decimal("75")))
        self.assertEqual(bobina.raio_cabeceira_cavalete_mm, Decimal("12.5"))

        ok, resposta = salvar_secao_prontuario(maquina, "construtivos", {
            "comprimento_cabeceira_cavalete_mm": "250",
        })
        self.assertTrue(ok, resposta)
        bobina.refresh_from_db()
        self.assertEqual(bobina.croqui_j, Decimal("250"))
        self.assertIsNone(bobina.croqui_l)

        ok, resposta = salvar_secao_prontuario(maquina, "estator", {
            "possui_varios_tamanhos_bobina": True,
            "variacoes_bobina": [{"passo": "20", "quantidade": "2"}],
        })
        self.assertTrue(ok, resposta)
        self.assertEqual(estator.variacoes_bobinas.get().raio_cabeceira_mm, Decimal("12.5"))
        ok, resposta = salvar_secao_prontuario(maquina, "estator", {"cor_estator": "Azul"})
        self.assertTrue(ok, resposta)
        self.assertEqual(estator.variacoes_bobinas.get().quantidade, 2)

    def test_estator_salva_passos_sem_validar_ou_sobrescrever_cotas_do_croqui(self):
        usuario = get_user_model().objects.create_user(username="tester_variacoes_prontuario")
        self.client.force_login(usuario)
        maquina = Maquina.objects.create(numero_serie="VAR-BOB-SEM-COTAS")
        estator = DadosEstator.objects.create(
            maquina=maquina, tipo_bobina="multiespiras", tipo_bobinado="cavalete", numero_bobinas=27
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maquina, croqui_j=0, croqui_l=0, croqui_k=1150
        )
        url = reverse("maquinas:api_prontuario_salvar", args=[maquina.pk])
        grupos = [
            {"passo": str(passo), "quantidade": str(quantidade), "cabeceira_a_mm": "0"}
            for passo, quantidade in [(20, 6), (22, 6), (24, 6), (26, 6), (28, 3)]
        ]
        campos = {"possui_varios_tamanhos_bobina": True, "variacoes_bobina": grupos}

        resposta = self.client.post(url, {"tab_id": "estator", "fields": campos}, content_type="application/json")
        self.assertEqual(resposta.status_code, 200, resposta.json().get("errors"))
        salvas = list(estator.variacoes_bobinas.all())
        self.assertEqual([item.passo for item in salvas], ["20", "22", "24", "26", "28"])
        self.assertEqual(sum(item.quantidade for item in salvas), 27)
        self.assertEqual(salvas[0].parte_reta_mm, Decimal("1150"))
        self.assertIsNone(salvas[0].cabeceira_a_mm)
        self.assertIsNone(salvas[1].parte_reta_mm)

        for grupo, salva in zip(grupos, salvas):
            grupo["id"] = salva.id
        croqui = self.client.post(
            url, {"tab_id": "construtivos", "fields": {"variacoes_bobina": grupos}},
            content_type="application/json",
        )
        self.assertEqual(croqui.status_code, 400)
        self.assertIn("variacoes_bobina.1.cabeceira_a_mm", croqui.json()["errors"])

        for grupo in grupos:
            grupo.update(parte_reta_mm="1150", cabeceira_a_mm="1410", cabeceira_b_mm="0")
        croqui = self.client.post(
            url, {"tab_id": "construtivos", "fields": {"variacoes_bobina": grupos}},
            content_type="application/json",
        )
        self.assertEqual(croqui.status_code, 200, croqui.json().get("errors"))

        grupos[0].update(passo="21", parte_reta_mm="", cabeceira_a_mm="0")
        resposta = self.client.post(url, {"tab_id": "estator", "fields": campos}, content_type="application/json")
        self.assertEqual(resposta.status_code, 200, resposta.json().get("errors"))
        salvas[0].refresh_from_db()
        self.assertEqual(salvas[0].passo, "21")
        self.assertEqual(salvas[0].parte_reta_mm, Decimal("1150"))
        self.assertEqual(salvas[0].cabeceira_a_mm, Decimal("1410"))

    def test_validacao_e_reordenacao_preservam_variacoes_e_medidas(self):
        from cadastros.models import BobinaVariacaoEstator
        from maquinas.prontuario.variacoes_bobina import (
            salvar_variacoes_bobina,
            validar_variacoes_bobina,
        )

        maquina = Maquina.objects.create(numero_serie="VAR-BOB-001")
        estator = DadosEstator.objects.create(
            maquina=maquina,
            tipo_bobina="multiespiras",
            tipo_bobinado="cavalete",
            numero_bobinas=3,
            possui_varios_tamanhos_bobina=True,
        )
        primeira = BobinaVariacaoEstator.objects.create(
            dados_estator=estator, ordem=1, passo="1-8", quantidade=2,
            parte_reta_mm=1000, cabeceira_a_mm=300,
        )
        segunda = BobinaVariacaoEstator.objects.create(
            dados_estator=estator, ordem=2, passo="2-9", quantidade=1,
            parte_reta_mm=1100, cabeceira_a_mm=350,
        )
        dados = [
            {"id": segunda.pk, "passo": "2-9", "quantidade": "1", "parte_reta_mm": "1150", "cabeceira_a_mm": "360"},
            {"id": primeira.pk, "passo": "1-8", "quantidade": "2", "parte_reta_mm": "1000", "cabeceira_a_mm": "300"},
        ]
        preparados, erros = validar_variacoes_bobina(
            estator, dados, 3, tipo_bobinado="cavalete", exigir_medidas=True
        )
        self.assertEqual(erros, {})
        salvar_variacoes_bobina(estator, preparados)

        salvas = list(estator.variacoes_bobinas.order_by("ordem", "id"))
        self.assertEqual([item.pk for item in salvas], [segunda.pk, primeira.pk])
        self.assertEqual(salvas[0].parte_reta_mm, Decimal("1150"))
        self.assertEqual(salvas[1].cabeceira_a_mm, Decimal("300"))

        dados[0]["quantidade"] = "2"
        preparados_invalidos, erros_quantidade = validar_variacoes_bobina(
            estator, dados, 3, tipo_bobinado="cavalete", exigir_medidas=True
        )
        self.assertIsNone(preparados_invalidos)
        self.assertIn("variacoes_bobina.quantidade", erros_quantidade)

    def test_prontuario_transposicao_roebel_exibe_rolos_fracionarios_e_omite_em_multiespiras_cavalete(self):
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosGeometricosMaquina,
            MateriaisBobinagemRoebel,
        )
        from materiais.models import Condutor, Isolacao
        from maquinas.prontuario.bobinagem import calcular_bobinagem_dinamico
        from maquinas.prontuario.serializacao import serializar_prontuario_completo

        cond = Condutor.objects.create(
            codigo_material="PRONT-TR-C1",
            nome="Cobre Pront TR",
            forma="retangular",
            largura_mm=Decimal("10"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("10.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        iso_914 = Isolacao.objects.create(
            codigo_material="PRONT-TR-I1",
            nome="Nomex 914 Pront",
            finalidades=["condutores", "entre_espiras"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=Decimal("30"),
        )
        iso_sem_rolo = Isolacao.objects.create(
            codigo_material="PRONT-TR-I2",
            nome="Nomex Sem Rolo Pront",
            finalidades=["condutores"],
            espessura_mm=Decimal("0.15"),
            largura_mm=Decimal("914"),
            comprimento_rolo_m=None,
        )

        # 1) Roebel de referência (576 barras, 40 transp, 40 mm, 914 mm, 30 m, margem 0%)
        maq_r = Maquina.objects.create(numero_serie="PRONT-TR-ROEBEL")
        DadosEstator.objects.create(
            maquina=maq_r,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            numero_barras_fundo=288,
            numero_barras_topo=288,
            barras_topo_fundo_iguais=True,
            condutores_barra_fundo=20,
            condutores_barra_topo=20,
        )
        DadosGeometricosMaquina.objects.create(maquina=maq_r, ranhura_b=Decimal("25"), ranhura_c=Decimal("80"))
        DadosConstrutivosBobina.objects.create(
            maquina=maq_r, fundo_l=Decimal("1000"), fundo_a=Decimal("200"), fundo_b=Decimal("200"), barras_topo_fundo_iguais=True
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=maq_r,
                posicao=pos,
                condutor=cond,
                isolacao_condutores=iso_914,
                comprimento_transposicao_mm=Decimal("40"),
                n_transposicao=40,
                coeficiente_seguranca_bobinas=Decimal("1.00"),
            )

        res_r = calcular_bobinagem_dinamico(maq_r)
        self.assertTrue(res_r["ok"])
        campo_tr = res_r["campos"]["isolacao_condutores"]
        self.assertTrue(campo_tr["calculavel"])
        valores = {m["label"]: m["valor"] for m in campo_tr["metricas"]}
        self.assertEqual(valores["Metros necessários"], "16,768 m")
        self.assertEqual(valores["Rolos equivalentes"], "0,6 rolo")

        # Sem comprimento nominal -> preserva metros e exibe aviso
        res_sr = calcular_bobinagem_dinamico(maq_r, overrides={"isolacao_condutores": iso_sem_rolo.id})
        campo_sr = res_sr["campos"]["isolacao_condutores"]
        self.assertTrue(campo_sr["calculavel"])
        self.assertEqual(campo_sr["metricas"][0]["valor"], "16,768 m")
        self.assertIn("comprimento_rolo_m", campo_sr["aviso"])

        # 2) Multiespiras convencional e Cavalete com isolacao_condutores preenchido: sem transposição!
        for tipo_bobinado in ("imbricado", "cavalete"):
            with self.subTest(tipo_bobinado=tipo_bobinado):
                maq_m = Maquina.objects.create(numero_serie=f"PRONT-TR-{tipo_bobinado.upper()}")
                DadosEstator.objects.create(
                    maquina=maq_m,
                    tipo_bobina="multiespiras",
                    tipo_bobinado=tipo_bobinado,
                    numero_bobinas=10,
                    numero_espiras_por_bobina=3,
                    numero_condutores_por_espira=2,
                )
                DadosGeometricosMaquina.objects.create(maquina=maq_m, ranhura_b=Decimal("25"), ranhura_c=Decimal("80"))
                DadosConstrutivosBobina.objects.create(
                    maquina=maq_m, croqui_k=Decimal("1000"), croqui_j=Decimal("400"), croqui_l=Decimal("400")
                )
                MateriaisBobinagemRoebel.objects.create(
                    maquina=maq_m,
                    posicao="unica",
                    condutor=cond,
                    isolacao_condutores=iso_914,
                    comprimento_transposicao_mm=Decimal("40"),
                    n_transposicao=40,
                )
                pront = serializar_prontuario_completo(maq_m, "fabricacao")
                tab_fab = next(t for t in pront["tabs"] if t["id"] == "fabricacao")
                campos_fab = [
                    c for pos in tab_fab["fabricacao_positions"] for s in pos["sections"] for c in s["fields"]
                ]
                self.assertFalse(any("transposi" in c["label"].lower() for c in campos_fab))
                self.assertFalse(any(c["name"] in ("comprimento_transposicao_mm", "n_transposicao") for c in campos_fab))
                campo_esp = next(c for c in campos_fab if c["name"] == "isolacao_condutores")
                self.assertEqual(campo_esp["label"], "Isolação entre espiras")


class RanhuraTipo2ProntuarioTests(TestCase):
    """Cobre cadastro, rótulos, ocultação de F, validação cruzada e prévia do Tipo 2 no Prontuário."""

    def test_serializacao_salvamento_parcial_validacao_cruzada_e_previa_tipo_2(self):
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
        )
        from materiais.models import Condutor
        from maquinas.prontuario.bobinagem import calcular_bobinagem_dinamico
        from maquinas.prontuario.persistencia import salvar_secao_prontuario
        from maquinas.prontuario.serializacao import serializar_prontuario_completo

        cond = Condutor.objects.create(
            codigo_material="PRONT-R2-C1",
            nome="Condutor R2",
            forma="retangular",
            largura_mm=Decimal("8"),
            altura_mm=Decimal("2"),
            largura_isolacao_mm=Decimal("8.4"),
            altura_isolacao_mm=Decimal("2.4"),
            densidade_kg_m3=Decimal("8960"),
        )
        maq = Maquina.objects.create(numero_serie="PRONT-RANHURA-2")
        DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            barras_topo_fundo_iguais=True,
            numero_barras_fundo=10,
            numero_barras_topo=10,
            condutores_barra_fundo=10,
            condutores_barra_topo=10,
        )
        geo = DadosGeometricosMaquina.objects.create(
            maquina=maq,
            tipo_ranhura="ranhura1",
            tipo_canal="duplo",
            ranhura_a=Decimal("70"),
            ranhura_b=Decimal("24"),
            ranhura_c=Decimal("60"),
            ranhura_d=Decimal("10"),
            ranhura_e=None,
            ranhura_f=Decimal("5.50"),
            tipo_calco="trapezoidal",
            calco_a=Decimal("24"),
            calco_b=Decimal("8"),
            calco_c=Decimal("10"),
            calco_d=Decimal("500"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq,
            barras_topo_fundo_iguais=True,
            fundo_l=Decimal("1000"),
            fundo_a=Decimal("200"),
            fundo_b=Decimal("200"),
            fundo_c=Decimal("50"),
            fundo_d=Decimal("50"),
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(maquina=maq, posicao=pos, condutor=cond)

        # 1) Trocar para Tipo 2 sem E (cadastro parcial permitido): preserva ranhura_f e exibe pendência no enchimento
        ok_parcial, resp_parcial = salvar_secao_prontuario(
            maq,
            "geometricos",
            {"tipo_ranhura": "ranhura2", "ranhura_a": "70", "ranhura_b": "24", "ranhura_c": "60", "ranhura_d": "10", "ranhura_e": ""},
        )
        self.assertTrue(ok_parcial, resp_parcial)
        geo.refresh_from_db()
        self.assertEqual(geo.tipo_ranhura, "ranhura2")
        self.assertEqual(geo.ranhura_f, Decimal("5.50"))  # F preservado!

        dados_geo = serializar_prontuario_completo(maq, "geometricos")
        tab_geo = next(t for t in dados_geo["tabs"] if t["id"] == "geometricos")
        sec_ranhura = next(s for s in tab_geo["sections"] if s["id"] == "ranhura")
        self.assertIn("ranhura_2.png", sec_ranhura["image_url"])
        self.assertIn("ranhura_2.png", sec_ranhura["image_map"]["ranhura2"])
        self.assertEqual(sec_ranhura["hidden_fields_by_selector"]["ranhura2"], ["ranhura_f"])
        rotulos_salvos = {f["name"]: f["label"] for f in sec_ranhura["fields"]}
        self.assertIn("Altura total (A)", rotulos_salvos["ranhura_a"])
        self.assertIn("obrigatória", rotulos_salvos["ranhura_e"])
        self.assertEqual(sec_ranhura["field_labels_by_selector"]["ranhura2"]["ranhura_e"], rotulos_salvos["ranhura_e"])

        # Enchimento inválido por falta de E, mas visualização avulsa da bobinagem continua válida
        previa_sem_e = calcular_bobinagem_dinamico(maq)
        self.assertTrue(previa_sem_e["visualizacao"]["valido"])
        self.assertFalse(previa_sem_e["visualizacao"]["enchimento_ranhura"]["valido"])
        self.assertIn("Informe a largura da boca (E) para o Tipo 2", previa_sem_e["visualizacao"]["enchimento_ranhura"]["aviso"])

        # Salvamento de outro grupo (calco_geo) continua funcionando mesmo com ranhura parcial
        ok_calco, _ = salvar_secao_prontuario(maq, "geometricos", {"calco_d": "550"})
        self.assertTrue(ok_calco)

        # 2) Validação cruzada rejeita E >= B e D incompatível, conservando dados anteriores
        ok_e_inv, resp_e_inv = salvar_secao_prontuario(maq, "geometricos", {"ranhura_e": "24"})
        self.assertFalse(ok_e_inv)
        self.assertIn("ranhura_e", resp_e_inv["errors"])
        geo.refresh_from_db()
        self.assertIsNone(geo.ranhura_e)

        ok_d_inv, resp_d_inv = salvar_secao_prontuario(maq, "geometricos", {"ranhura_d": "12", "ranhura_e": "8"})
        self.assertFalse(ok_d_inv)
        self.assertIn("ranhura_d", resp_d_inv["errors"])
        geo.refresh_from_db()
        self.assertEqual(geo.ranhura_d, Decimal("10"))

        # 3) Salvar E = 8 válido gera o contorno exato do Tipo 2
        ok_valido, resp_valido = salvar_secao_prontuario(maq, "geometricos", {"ranhura_e": "8"})
        self.assertTrue(ok_valido, resp_valido)
        ench = resp_valido["bobinagem_calculos"]["visualizacao"]["enchimento_ranhura"]
        self.assertTrue(ench["valido"])
        self.assertEqual(ench["maquina_nome"], "PRONT-RANHURA-2")
        self.assertEqual(
            ench["contorno_ranhura"],
            [
                {"x": 8.0, "y": 0.0},
                {"x": 0.0, "y": 10.0},
                {"x": 0.0, "y": 70.0},
                {"x": 24.0, "y": 70.0},
                {"x": 24.0, "y": 10.0},
                {"x": 16.0, "y": 0.0},
            ],
        )


class RanhuraTipo1ProntuarioTests(TestCase):
    def test_edicao_do_encaixe_tipo_1_no_prontuario(self):
        from cadastros.models import DadosGeometricosMaquina, Maquina
        from maquinas.forms_modules.geometricos import DadosGeometricosForm
        from maquinas.prontuario.persistencia import salvar_secao_prontuario
        from maquinas.prontuario.serializacao import serializar_prontuario_completo

        maquina = Maquina.objects.create(numero_serie="PRONT-RANHURA-1")
        geo = DadosGeometricosMaquina.objects.create(
            maquina=maquina, tipo_ranhura="ranhura1", ranhura_a=70, ranhura_b=24,
            ranhura_c=60, ranhura_d=10,
        )
        prontuario = serializar_prontuario_completo(maquina, "geometricos")
        aba = next(t for t in prontuario["tabs"] if t["id"] == "geometricos")
        ranhura = next(s for s in aba["sections"] if s["id"] == "ranhura")
        self.assertIn("ranhura_1.png", ranhura["image_url"])
        campos = {campo["name"]: campo["label"] for campo in ranhura["fields"]}
        self.assertEqual(campos["ranhura_f"], "Largura do encaixe (F) [mm]")
        self.assertNotIn("ranhura_f", ranhura["hidden_fields_by_selector"].get("ranhura1", []))

        form = DadosGeometricosForm(data={
            "tipo_ranhura": "ranhura1", "ranhura_a": 70, "ranhura_b": 24,
            "ranhura_c": 60, "ranhura_f": 24,
        })
        self.assertIn("ranhura_f", form.errors)
        ok, erro = salvar_secao_prontuario(maquina, "geometricos", {"ranhura_f": "24"})
        self.assertFalse(ok)
        self.assertIn("ranhura_f", erro["errors"])
        geo.refresh_from_db()
        self.assertIsNone(geo.ranhura_f)

        ok, resposta = salvar_secao_prontuario(
            maquina, "geometricos", {"ranhura_f": "40", "ranhura_e": "25", "ranhura_d": ""},
        )
        self.assertTrue(ok, resposta)
        geo.refresh_from_db()
        self.assertEqual(geo.ranhura_f, 40)
        self.assertEqual(geo.ranhura_e, 25)
        self.assertIsNone(geo.ranhura_d)


class IsolacaoEntreColunasProntuarioTests(TestCase):
    def test_prontuario_e_listagem_materiais_exibem_metros_em_roebel_e_omitem_em_multiespiras(self):
        from cadastros.models import (
            DadosConstrutivosBobina,
            DadosEstator,
            DadosGeometricosMaquina,
            Maquina,
            MateriaisBobinagemRoebel,
        )
        from materiais.models import Condutor, Isolacao
        from maquinas.prontuario.bobinagem import calcular_bobinagem_dinamico

        usuario = get_user_model().objects.create_user(username="tester_iec_pront")
        self.client.force_login(usuario)

        cond = Condutor.objects.create(
            codigo_material="PRONT-IEC-C",
            nome="Cobre Pront IEC",
            forma="retangular",
            largura_mm=Decimal("8"),
            altura_mm=Decimal("4"),
            largura_isolacao_mm=Decimal("8.5"),
            altura_isolacao_mm=Decimal("5.0"),
            densidade_kg_m3=Decimal("8960"),
        )
        iso_col = Isolacao.objects.create(
            codigo_material="PRONT-IEC-I",
            nome="Nomex Entre Colunas Pront",
            categoria="papel_filme",
            finalidades=["entre_colunas"],
            espessura_mm=Decimal("0.30"),
            largura_mm=Decimal("1000"),
            comprimento_rolo_m=Decimal("30"),
            metros_por_kg=Decimal("12"),
        )

        maq = Maquina.objects.create(numero_serie="PRONT-IEC-01")
        DadosEstator.objects.create(
            maquina=maq,
            tipo_bobina="barra_roebel",
            tipo_bobinado="ondulado",
            tipo_construcao_roebel="simples",
            barras_topo_fundo_iguais=True,
            numero_barras_fundo=100,
            numero_barras_topo=100,
            condutores_barra_fundo=18,
            condutores_barra_topo=18,
        )
        DadosGeometricosMaquina.objects.create(
            maquina=maq, ranhura_a=Decimal("80"), ranhura_b=Decimal("24"), ranhura_c=Decimal("70"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq,
            barras_topo_fundo_iguais=True,
            topo_l=Decimal("1000"), topo_a=Decimal("200"), topo_b=Decimal("200"),
            topo_c=Decimal("50"), topo_d=Decimal("50"),
            fundo_l=Decimal("1000"), fundo_a=Decimal("200"), fundo_b=Decimal("200"),
            fundo_c=Decimal("50"), fundo_d=Decimal("50"),
        )
        for pos in ("fundo", "topo"):
            MateriaisBobinagemRoebel.objects.create(
                maquina=maq,
                posicao=pos,
                condutor=cond,
                isolacao_entre_colunas=iso_col,
                sobressalente_bobinas=Decimal("0"),
                coeficiente_seguranca_bobinas=Decimal("1.10"),
            )

        previa = calcular_bobinagem_dinamico(maq, posicao="compartilhada")
        self.assertTrue(previa["ok"])
        campo_col = previa["campos"].get("isolacao_entre_colunas")
        self.assertIsNotNone(campo_col)
        self.assertTrue(campo_col["calculavel"])
        metricas = {m["label"]: m["valor"] for m in campo_col["metricas"]}
        self.assertEqual(metricas["Metros necessários"], "16,5 m")
        self.assertEqual(metricas["Com margem"], "18 m")

        resp = self.client.get(reverse("maquinas:api_listagem_materiais", args=[maq.pk]))
        self.assertEqual(resp.status_code, 200)
        itens = resp.json()["itens"]
        item_col = next((i for i in itens if i["aplicacao"] == "Isolação entre colunas"), None)
        self.assertIsNotNone(item_col)
        self.assertEqual(item_col["unidade"], "m")
        self.assertEqual(item_col["qtd_calculada"], 16.5)
        self.assertEqual(item_col["qtd_recomendada"], 18.0)

        # Em Multiespiras não deve aparecer
        maq_m = Maquina.objects.create(numero_serie="PRONT-IEC-MULT")
        DadosEstator.objects.create(
            maquina=maq_m, tipo_bobina="multiespiras", tipo_bobinado="imbricado",
            numero_bobinas=12, numero_espiras_bobina=4, numero_condutores_por_espira=2,
        )
        DadosGeometricosMaquina.objects.create(
            maquina=maq_m, ranhura_a=Decimal("60"), ranhura_b=Decimal("20"), ranhura_c=Decimal("50"),
        )
        DadosConstrutivosBobina.objects.create(
            maquina=maq_m, croqui_k=Decimal("1000"), croqui_j=Decimal("200"), croqui_l=Decimal("200"),
        )
        MateriaisBobinagemRoebel.objects.create(
            maquina=maq_m, posicao="unica", condutor=cond, isolacao_entre_colunas=iso_col,
        )
        previa_m = calcular_bobinagem_dinamico(maq_m, posicao="unica")
        self.assertNotIn("isolacao_entre_colunas", previa_m["campos"])
        resp_m = self.client.get(reverse("maquinas:api_listagem_materiais", args=[maq_m.pk]))
        self.assertFalse(any(i["aplicacao"] == "Isolação entre colunas" for i in resp_m.json()["itens"]))
