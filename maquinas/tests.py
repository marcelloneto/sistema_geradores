from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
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
        bobinagem = next(tab for tab in dados["tabs"] if tab["id"] == "bobinagem")
        sections = bobinagem["bobinagem_positions"][0]["sections"]
        condutivo = next(section for section in sections if section["id"] == "condutivo")
        semicondutivo = next(
            section for section in sections if section["id"] == "semicondutivo"
        )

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
        campos_roebel = {
            campo["name"]: campo["label"]
            for secao in tab_bob["bobinagem_positions"][0]["sections"]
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
        campos_multi = {
            campo["name"]: campo["label"]
            for secao in tab_bob_m["bobinagem_positions"][0]["sections"]
            for campo in secao["fields"]
        }
        self.assertEqual(
            campos_multi["isolacao_condutores"],
            "Isola\u00e7\u00e3o entre espiras",
        )
        self.assertEqual(
            campos_multi["isolacao_panqueca"],
            "Isola\u00e7\u00e3o da Panqueca (etapa preliminar)",
        )
        self.assertEqual(campos_multi["isolacao_principal"], "Isola\u00e7\u00e3o principal")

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
        tab_bob = next(t for t in dados["tabs"] if t["id"] == "bobinagem")
        sec_ci = tab_bob["bobinagem_positions"][0]["sections"][0]
        f_cond = next(f for f in sec_ci["fields"] if f["name"] == "condutor")
        f_iso = next(f for f in sec_ci["fields"] if f["name"] == "isolacao_principal")

        self.assertEqual(f_cond["value"], "")
        self.assertTrue(f_cond.get("divergente"))
        self.assertEqual(f_iso["value"], str(self.iso1.id))
        self.assertFalse(f_iso.get("divergente", False))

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


    def test_prontuario_persiste_roebel_dupla_e_oculta_parametros_especificos_na_multiespira(self):
        maq, est = self._criar_maquina_roebel("PRONT-ROEBEL-DUPLA", iguais=True)
        resultado = serializar_prontuario_completo(maq, "bobinagem")
        tab = next(t for t in resultado["tabs"] if t["id"] == "bobinagem")
        nomes = {
            campo["name"]
            for secao in tab["sections"]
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
        self.assertTrue({"isolacao_panqueca", "sobreposicao_iso_panqueca"} <= nomes_multi)
        self.assertTrue(
            {"isolacao_entre_colunas", "comprimento_transposicao_mm", "n_transposicao"}.isdisjoint(nomes_multi)
        )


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
