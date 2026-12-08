from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cadastros.models import (
    Cliente,
    DadosEstator,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
)
from materiais.models import Isolacao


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
