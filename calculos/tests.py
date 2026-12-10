from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from unittest.mock import patch
from django.urls import reverse

from cadastros.models import (
    Cliente,
    DadosEstator,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
)
from materiais.models import Isolacao


class BobinagemCalculoTests(SimpleTestCase):
    CONDUTOR = {
        "codigo": "TESTE-10X2",
        "nome": "Condutor retangular de teste",
        "forma": "retangular",
        "largura_mm": Decimal("10"),
        "altura_mm": Decimal("2"),
        "largura_isolacao_mm": Decimal("10.4"),
        "altura_isolacao_mm": Decimal("2.4"),
        "densidade_kg_m3": Decimal("8960"),
    }
    ISOLACAO_ESPIRAS = {
        "nome": "Fita entre espiras",
        "largura_mm": Decimal("10"),
        "espessura_mm": Decimal("0.2"),
        "comprimento_rolo_m": Decimal("50"),
    }
    ISOLACAO_PANQUECA = {
        "nome": "Fita de panqueca",
        "largura_mm": Decimal("25"),
        "espessura_mm": Decimal("0.2"),
        "comprimento_rolo_m": Decimal("2"),
    }

    def _multiespiras(self, espiras=3, iso_espiras=None, panqueca=None, sobreposicao="50"):
        from calculos.calculos.bobina_multiespira import BobinaMultiespira

        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            return BobinaMultiespira(
                dados_estator={
                    "numero_bobinas": 2,
                    "numero_condutores_por_espira": 2,
                    "numero_espiras_por_bobina": espiras,
                },
                dados_geometricos={"ranhura_b": "40", "ranhura_c": "60"},
                dados_croqui={"A": "20", "L": "100", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_espiras=iso_espiras,
                iso_panqueca=panqueca,
                parametros={"sobreposicao_iso_panqueca_pct": sobreposicao},
            )

    def _roebel(self, construcao="simples", n_condutores=12, n_transposicao=None, iso_colunas=None):
        from calculos.calculos.roebel_ondulada import BarraRoebelOndulada

        with patch(
            "calculos.services.parametros_service.obter_parametro_calculo",
            return_value=Decimal("8960"),
        ):
            return BarraRoebelOndulada(
                dados_estator={"numero_barras": 2, "numero_condutores_barra": n_condutores},
                dados_geometricos={"ranhura_b": "25", "ranhura_c": "60"},
                dados_croqui={"L": "100", "A": "20", "B": "20", "C": "0", "D": "0"},
                condutor=self.CONDUTOR,
                iso_condutores={"nome": "Fita de transposi??o", "espessura_mm": "0.15", "comprimento_rolo_m": "1"},
                isolacao_entre_colunas=iso_colunas,
                tipo_construcao=construcao,
                n_transposicao=n_transposicao,
            )

    def test_panqueca_usa_sobreposicao_perimetro_comprimento_e_rolos(self):
        calculo = self._multiespiras(
            iso_espiras=self.ISOLACAO_ESPIRAS,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        resultado = calculo.resultado_iso_panqueca
        voltas = calculo.comprimento_isolado_mm / Decimal("12.5")
        metros_por_bobina = voltas * calculo.perimetro_med_reta_mm / Decimal("1000")

        self.assertTrue(resultado["calculavel"])
        self.assertEqual(resultado["sobreposicao_pct"], Decimal("50"))
        self.assertEqual(resultado["camadas"], Decimal("1"))
        self.assertEqual(resultado["metros_barra"], metros_por_bobina)
        self.assertEqual(resultado["metros_total"], metros_por_bobina * 2)
        self.assertEqual(
            resultado["metros_total_margem"],
            metros_por_bobina * 2 * Decimal("1.1"),
        )
        self.assertEqual(resultado["rolos_total_margem"], 3)

    def test_panqueca_rejeita_sobreposicao_invalida_e_material_sem_largura(self):
        for percentual in ("-1", "100", "120", "NaN"):
            with self.subTest(percentual=percentual):
                calculo = self._multiespiras(
                    panqueca=self.ISOLACAO_PANQUECA,
                    sobreposicao=percentual,
                )
                self.assertFalse(calculo.resultado_iso_panqueca["calculavel"])
                self.assertTrue(calculo.resultado_iso_panqueca["motivo_indisponivel"])

        sem_largura = {"nome": "Material incompleto", "espessura_mm": "0.2"}
        calculo = self._multiespiras(panqueca=sem_largura)
        self.assertFalse(calculo.resultado_iso_panqueca["calculavel"])
        self.assertIn("Largura", calculo.resultado_iso_panqueca["motivo_indisponivel"])

    def test_espiras_calculam_interfaces_e_nao_usam_panqueca_como_fallback(self):
        uma_espira = self._multiespiras(
            espiras=1,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertEqual(uma_espira.resultado_iso_espiras["metros_total"], Decimal("0"))

        tres_espiras = self._multiespiras(
            espiras=3,
            iso_espiras=self.ISOLACAO_ESPIRAS,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertEqual(
            tres_espiras.resultado_iso_espiras["metros_total"],
            Decimal("2") * tres_espiras.comprimento_espira_media_mm * Decimal("2") / Decimal("1000"),
        )

        sem_material_entre_espiras = self._multiespiras(
            espiras=3,
            panqueca=self.ISOLACAO_PANQUECA,
        )
        self.assertFalse(sem_material_entre_espiras.resultado_iso_espiras["calculavel"])
        self.assertTrue(sem_material_entre_espiras.resultado_iso_panqueca["calculavel"])

    def test_roebel_transposicao_defaults_quantitativo_e_alturas_simples_dupla(self):
        simples = self._roebel()
        dupla = self._roebel(construcao="dupla")

        self.assertEqual(simples.comprimento_transposicao_mm, Decimal("40"))
        self.assertEqual(simples.n_transposicao, 24)
        self.assertEqual(
            simples.resultado_iso_transposicao["metros_total"],
            Decimal("40") * Decimal("24") / Decimal("1000") * Decimal("2"),
        )
        self.assertEqual(
            simples.altura_feixe_reta_mm,
            simples.altura_feixe_reta_simples_mm,
        )
        self.assertEqual(
            dupla.altura_feixe_reta_mm - simples.altura_feixe_reta_mm,
            Decimal("2.4") + Decimal("2") * Decimal("0.15"),
        )
        self.assertEqual(dupla.altura_barra_isolada_reta_mm, dupla.altura_feixe_reta_mm + 2 * dupla.parede_isolacao_mm)
        self.assertEqual(dupla.perimetro_med_reta_mm, 2 * (dupla.altura_media_reta_mm + dupla.largura_media_mm))

        editado = self._roebel(n_transposicao=7)
        self.assertEqual(editado.n_transposicao, 7)
        self.assertEqual(
            editado.resultado_iso_transposicao["metros_total"],
            Decimal("40") * Decimal("7") / Decimal("1000") * Decimal("2"),
        )

    def test_roebel_svg_distribui_total_sem_adicionar_condutores(self):
        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem

        for construcao, faixas_esperadas in (("simples", 2), ("dupla", 4)):
            with self.subTest(construcao=construcao):
                calculo = self._roebel(construcao=construcao, iso_colunas={"espessura_mm": "0.3"})
                visual = construir_visualizacao_bobinagem({
                    "status": "ok",
                    "is_multiespira": False,
                    "fundo": calculo,
                    "topo": None,
                    "barras_iguais": True,
                })
                secao = visual["secoes"][0]
                self.assertTrue(secao["valido"])
                self.assertEqual(len(secao["condutores"]), 12)
                self.assertEqual(sum(i["tipo"] == "transposicao" for i in secao["isolacoes"]), faixas_esperadas)
                self.assertEqual(sum(i["tipo"] == "entre_colunas" for i in secao["isolacoes"]), 1)
                self.assertEqual(secao["espiras"], 1)
                self.assertEqual(secao["condutor"]["codigo"], "TESTE-10X2")

    def test_roebel_contagens_invalidas_nao_geram_distribuicao_parcial(self):
        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem

        calculo = self._roebel(construcao="dupla", n_condutores=3)
        visual = construir_visualizacao_bobinagem({
            "status": "ok",
            "is_multiespira": False,
            "fundo": calculo,
            "topo": None,
            "barras_iguais": True,
        })
        self.assertFalse(visual["valido"])
        self.assertEqual(visual["secoes"][0]["condutores"], [])
        self.assertIn("N par", visual["secoes"][0]["aviso"])

        transposicao_invalida = self._roebel(n_transposicao=-1)
        self.assertFalse(transposicao_invalida.resultado_iso_transposicao["calculavel"])
        self.assertTrue(any(p["tipo"] == "erro" for p in transposicao_invalida.pendencias))

        material_colunas_incompleto = self._roebel(iso_colunas={"espessura_mm": "0"})
        self.assertFalse(material_colunas_incompleto.geometria_valida)
        self.assertIn("espessura positiva", material_colunas_incompleto.motivo_geometria_invalida)

        from calculos.calculos.visualizacao_bobinagem import construir_visualizacao_bobinagem
        isolacao_espiras_incompleta = self._multiespiras(
            espiras=3,
            iso_espiras={"nome": "Isola??o sem espessura"},
        )
        visual_multi = construir_visualizacao_bobinagem({
            "status": "ok",
            "is_multiespira": True,
            "fundo": isolacao_espiras_incompleta,
            "topo": None,
            "barras_iguais": True,
        })
        self.assertFalse(visual_multi["valido"])
        self.assertIn("espessura positiva", visual_multi["aviso"])


class CalculosFinalidadeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="tester_calc_fin", password="123")
        self.client.force_login(self.user)
        self.cliente = Cliente.objects.create(nome="Cliente Calculos")

        self.iso_principal = Isolacao.objects.create(
            codigo_material="CALC-I1", nome="Mica Principal", finalidades=["principal"]
        )
        self.iso_condutores = Isolacao.objects.create(
            codigo_material="CALC-I2", nome="Iso Transposicao", finalidades=["condutores"]
        )
        self.iso_panqueca = Isolacao.objects.create(
            codigo_material="CALC-I3", nome="Iso Panqueca", finalidades=["panqueca"]
        )
        self.iso_entre_espiras = Isolacao.objects.create(
            codigo_material="CALC-I4", nome="Iso Entre Espiras", finalidades=["entre_espiras"]
        )
        self.iso_estrutural = Isolacao.objects.create(
            codigo_material="CALC-I5", nome="Placa Estrutural", finalidades=["estrutural"]
        )

        # Máquina Roebel
        self.maq_roebel = Maquina.objects.create(numero_serie="CALC-ROEBEL-01")
        DadosEstator.objects.create(maquina=self.maq_roebel, tipo_bobina="barra_roebel")
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_roebel,
            posicao="topo",
            isolacao_principal=self.iso_estrutural,  # legado incompatível proposital
        )
        self.os_roebel = OrdemServico.objects.create(
            numero="OS-CALC-R1", cliente=self.cliente, maquina=self.maq_roebel
        )

        # Máquina Multiespira
        self.maq_multi = Maquina.objects.create(numero_serie="CALC-MULTI-01")
        DadosEstator.objects.create(maquina=self.maq_multi, tipo_bobina="multiespiras")
        MateriaisBobinagemRoebel.objects.create(
            maquina=self.maq_multi,
            posicao="unica",
            isolacao_principal=self.iso_principal,
        )
        self.os_multi = OrdemServico.objects.create(
            numero="OS-CALC-M1", cliente=self.cliente, maquina=self.maq_multi
        )

    def test_roebel_e_multiespira_recebem_listas_separadas_e_sinalizam_legado(self):
        url = reverse("calculos:api_compilar")

        # Roebel: secundária aceita somente 'condutores'; legado incompatível sinalizado
        resp_r = self.client.get(url, {"os": self.os_roebel.numero})
        self.assertEqual(resp_r.status_code, 200)
        data_r = resp_r.json()
        ids_princ_r = {o["id"] for o in data_r["opcoes"]["isolacoes_principal"]}
        ids_sec_r = {o["id"] for o in data_r["opcoes"]["isolacoes_secundaria"]}
        self.assertEqual(ids_princ_r, {self.iso_principal.id})
        self.assertEqual(ids_sec_r, {self.iso_condutores.id})
        self.assertIn("iso_principal_id", data_r["simulacao"]["selecoes_legadas"])
        self.assertIsNone(data_r["simulacao"]["iso_principal_id"])

        # Multiespira: secundária aceita 'panqueca' e 'entre_espiras'
        resp_m = self.client.get(url, {"os": self.os_multi.numero})
        self.assertEqual(resp_m.status_code, 200)
        data_m = resp_m.json()
        ids_sec_m = {o["id"] for o in data_m["opcoes"]["isolacoes_secundaria"]}
        self.assertEqual(ids_sec_m, {self.iso_panqueca.id, self.iso_entre_espiras.id})

    def test_post_rejeita_ids_incompativeis_e_nao_grava_na_sessao(self):
        url = reverse("calculos:api_compilar")

        # Roebel rejeita placa estrutural na principal e panqueca na transposição
        resp = self.client.post(
            url,
            data={
                "os": self.os_roebel.numero,
                "iso_principal_id": str(self.iso_estrutural.id),
                "iso_condutores_id": str(self.iso_panqueca.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        erros = resp.json().get("erros_campos", {})
        self.assertIn("iso_principal_id", erros)
        self.assertIn("iso_condutores_id", erros)

        # Multiespira rejeita 'condutores' em iso_panqueca_id e aceita 'entre_espiras'
        resp_m_err = self.client.post(
            url,
            data={
                "os": self.os_multi.numero,
                "iso_panqueca_id": str(self.iso_condutores.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_m_err.status_code, 400)
        self.assertIn("iso_panqueca_id", resp_m_err.json().get("erros_campos", {}))

        resp_m_ok = self.client.post(
            url,
            data={
                "os": self.os_multi.numero,
                "iso_panqueca_id": str(self.iso_entre_espiras.id),
            },
            content_type="application/json",
        )
        self.assertEqual(resp_m_ok.status_code, 200)
        self.assertEqual(
            resp_m_ok.json()["simulacao"]["iso_panqueca_id"], self.iso_entre_espiras.id
        )
