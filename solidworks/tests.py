from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from cadastros.models import (
    BobinaVariacaoEstator, CalcoRanhura, Cliente, DadosConstrutivosBobina, DadosEstator,
    DadosGeometricosMaquina, DadosPerifericos, Maquina, MateriaisBobinagemRoebel, OrdemServico,
)
from materiais.models import Condutor
from organizador.models import Conjunto, DocumentoItem, Item, Subconjunto
from organizador.models import OrdemServico as Projeto

from .equacoes import entradas, gerar_texto
from .forms import ModeloCADForm
from .geracao import GeracaoIncompleta, gerar_modelo
from .models import GeracaoCAD
from .modelos_cad import (
    CAVALETE, ENCHIMENTO, FORMA, ROEBEL, TRANSPOSICAO_ALINHADA, TRANSPOSICAO_FUNDO, TRANSPOSICAO_TOPO,
    modelo_do_estator, modelos_disponiveis,
)
from .piloto import medidas_do_projeto


def dados_formulario(modelo=ROEBEL):
    return {
        "revisar": "on", f"gerar_{modelo.chave}": "on",
        **{
            entrada.nome: format(entrada.referencia, "f")
            for item in modelos_disponiveis(modelo) for entrada in entradas(item)
        },
    }


class EquacoesRoebelTests(SimpleTestCase):
    def test_preserva_expressoes_e_grava_valores_com_ponto(self):
        texto = gerar_texto({"COMPRIMENTO_PARTE_RETA_FUNDO": Decimal("1201.50")})
        self.assertIn('"COMPRIMENTO_PARTE_RETA_FUNDO"= 1201.5\r\n', texto)
        self.assertIn('"LARGURA_BARRA_FUNDO"= "LARGURA_CONDUTOR_FUNDO" *', texto)

    def test_valida_decimal_localizado(self):
        dados = dados_formulario()
        dados["LARGURA_RANHURA"] = "23,10"
        dados["LARGURA_CONDUTOR_TOPO"] = "7.830"
        form = ModeloCADForm(dados, modelo=ROEBEL, medidas={})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["LARGURA_RANHURA"], Decimal("23.10"))
        self.assertEqual(form.cleaned_data["LARGURA_CONDUTOR_TOPO"], Decimal("7.83"))
        self.assertEqual(form.modelos_selecionados(), (ROEBEL,))

    @override_settings(USE_THOUSAND_SEPARATOR=True, THOUSAND_SEPARATOR=".")
    def test_envia_medidas_como_exibidas_e_forca_duas_colunas(self):
        class ValoresExibidos(HTMLParser):
            def __init__(self):
                super().__init__()
                self.valores = {}

            def handle_starttag(self, tag, attrs):
                atributos = dict(attrs)
                if tag == "input" and "value" in atributos:
                    self.valores[atributos["name"]] = atributos["value"]

        medidas = {
            "COMPRIMENTO_PARTE_RETA_TOPO": Decimal("1266.00"),
            "LARGURA_CONDUTOR_TOPO": Decimal("7.830"),
        }
        pagina = ValoresExibidos()
        for campo in ModeloCADForm(modelo=ROEBEL, medidas=medidas).medidas_selecionadas:
            pagina.feed(str(campo))

        self.assertEqual(pagina.valores["DIAMETRO_INTERNO_ESTATOR"], "12390")
        self.assertEqual(pagina.valores["COMPRIMENTO_TOTAL"], "2025")
        self.assertEqual(pagina.valores["COMPRIMENTO_PARTE_RETA_TOPO"], "1266,00")
        form = ModeloCADForm(
            {**pagina.valores, "revisar": "on", "gerar_roebel": "on", "N_COLUNAS_CONDUTOR": "1"},
            modelo=ROEBEL, medidas=medidas,
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["DIAMETRO_INTERNO_ESTATOR"], Decimal("12390"))
        self.assertEqual(form.cleaned_data["COMPRIMENTO_TOTAL"], Decimal("2025"))
        self.assertEqual(form.cleaned_data["COMPRIMENTO_PARTE_RETA_TOPO"], Decimal("1266"))
        self.assertEqual(form.cleaned_data["LARGURA_CONDUTOR_TOPO"], Decimal("7.83"))
        self.assertNotIn("N_COLUNAS_CONDUTOR", form.fields)
        txt = gerar_texto(form.valores_equacoes(), ROEBEL)
        for nome in ("N_COLUNAS_CONDUTOR", "GAP_CURVAS_1", "GAP_CURVAS_2"):
            self.assertIn(f'"{nome}"= 2', txt)
        self.assertNotIn("CONDUTOR_NU", txt)
        self.assertNotIn("PARTE_RETA_TRANSPOSICAO_", txt)

    def test_escolhe_tipo_pelo_estator_e_valida_medidas_do_enchimento(self):
        self.assertEqual(
            modelo_do_estator(SimpleNamespace(tipo_bobina="barra_roebel", tipo_bobinado="ondulado")),
            ROEBEL,
        )
        self.assertEqual(
            modelo_do_estator(SimpleNamespace(tipo_bobina="multiespiras", tipo_bobinado="cavalete")),
            CAVALETE,
        )
        self.assertIsNone(modelo_do_estator(SimpleNamespace(tipo_bobina="multiespiras", tipo_bobinado="imbricado")))
        dados = dados_formulario()
        dados.pop("COMPRIMENTO_FORMA_TOPO")
        form = ModeloCADForm(
            {**dados, "gerar_enchimento": "on", "gerar_forma": "on"}, modelo=ROEBEL, medidas={},
        )
        self.assertNotIn("ESPESSURA_CALCO_COMPENSACAO", form.fields)
        self.assertIn("COMPRIMENTO_FORMA_TOPO", form.errors)
        forma = ModeloCADForm({**dados_formulario(), "gerar_roebel": "", "gerar_forma": "on"}, modelo=ROEBEL, medidas={})
        self.assertTrue(forma.is_valid(), forma.errors)
        self.assertEqual(forma.modelos_selecionados(), (FORMA,))
        sem_modelo = ModeloCADForm({**dados_formulario(), "gerar_roebel": ""}, modelo=ROEBEL, medidas={})
        self.assertTrue(sem_modelo.non_field_errors())
        cavalete = ModeloCADForm(dados_formulario(CAVALETE), modelo=CAVALETE, medidas={})
        self.assertTrue(cavalete.is_valid(), cavalete.errors)
        self.assertNotIn("gerar_enchimento", cavalete.fields)
        self.assertEqual(cavalete.modelos_selecionados(), (CAVALETE,))
        self.assertEqual(cavalete.cleaned_data["passo_5"], 28)
        txt = gerar_texto(cavalete.valores_equacoes(), CAVALETE)
        self.assertIn('"passo_angular_5"= 360 / "n_ranhuras" * ( "passo_5" - 1 )', txt)
        self.assertIn('"raio_cabeceira_5"= 560', txt)

    def test_medidas_compartilhadas_aparecem_no_primeiro_modelo_selecionado(self):
        dados = {**dados_formulario(), "gerar_enchimento": "on", "gerar_forma": "on"}

        def exibidas(form):
            return {
                item.chave: {campo.name for _, campos in grupos for campo, _ in campos}
                for item, _, grupos in form.secoes_medidas
            }

        completo = ModeloCADForm(dados, modelo=ROEBEL, medidas={})
        grupos = exibidas(completo)
        self.assertIn("LARGURA_CONDUTOR_FUNDO", grupos["roebel"])
        self.assertNotIn("LARGURA_CONDUTOR_FUNDO", grupos["enchimento"])
        self.assertNotIn("LARGURA_CONDUTOR_FUNDO", grupos["forma"])
        self.assertIn("COMPRIMENTO_FORMA_FUNDO", grupos["forma"])

        dados.pop("gerar_roebel")
        dados["COMPRIMENTO_TOTAL"] = "campo desativado"
        sem_barra = ModeloCADForm(dados, modelo=ROEBEL, medidas={})
        self.assertTrue(sem_barra.is_valid(), sem_barra.errors)
        self.assertIn("LARGURA_CONDUTOR_FUNDO", exibidas(sem_barra)["enchimento"])
        self.assertNotIn("COMPRIMENTO_TOTAL", sem_barra.valores_equacoes())
        dados.pop("gerar_enchimento")
        apenas_forma = ModeloCADForm(dados, modelo=ROEBEL, medidas={})
        self.assertIn("LARGURA_CONDUTOR_FUNDO", exibidas(apenas_forma)["forma"])

    def test_transposicao_alinhada_conserva_as_medidas_de_cada_lado(self):
        medidas = {"N_CONDUTOR_TOPO": 40, "N_CONDUTOR_FUNDO": 30, "COMPRIMENTO_TRANSPOSICAO_FUNDO": Decimal("42")}
        inicial = ModeloCADForm(modelo=ROEBEL, medidas=medidas)
        self.assertEqual(inicial["N_CONDUTOR_TOPO"].initial, 40)
        self.assertEqual(inicial["N_CONDUTOR_FUNDO"].initial, 30)
        self.assertEqual(inicial["COMPRIMENTO_TRANSPOSICAO_FUNDO"].initial, Decimal("42"))
        self.assertEqual(inicial["COMPRIMENTO_TOTAL_TRANSPOSICAO_TOPO"].initial, Decimal("1050"))
        self.assertEqual(inicial["COMPRIMENTO_TOTAL_TRANSPOSICAO_TOPO"].help_text, "Referência do TXT")
        self.assertEqual(inicial.detalhes_medidas["transposicao_topo"]["COMPRIMENTO_TRANSPOSICAO_TOPO"]["referencia"], "35")
        self.assertEqual(inicial["COMPRIMENTO_TRANSPOSICAO_TOPO"].initial, Decimal("30"))
        self.assertEqual(inicial["N_COLUNAS_CONDUTORES_FUNDO"].initial, 2)

        dados = {
            **dados_formulario(), "gerar_transposicao_topo": "on", "gerar_transposicao_fundo": "on",
            "N_CONDUTOR_TOPO": "40", "N_CONDUTOR_FUNDO": "30", "COMPRIMENTO_PONTA_LIGACAO_FUNDO": "850",
            "N_COLUNAS_CONDUTORES_TOPO": "2", "N_COLUNAS_CONDUTORES_FUNDO": "3",
        }
        form = ModeloCADForm(dados, modelo=ROEBEL, medidas=medidas)
        self.assertTrue(form.is_valid(), form.errors)
        campos = {m.chave: {c.name for _, grupo in grupos for c, _ in grupo}
                  for m, _, grupos in form.secoes_medidas}
        self.assertIn("N_CONDUTOR_TOPO", campos["roebel"])
        self.assertNotIn("N_CONDUTOR_TOPO", campos["transposicao_topo"])
        self.assertIn("COMPRIMENTO_PONTA_LIGACAO_FUNDO", campos["transposicao_fundo"])

        topo = gerar_texto(form.valores_equacoes(), TRANSPOSICAO_TOPO)
        fundo = gerar_texto(form.valores_equacoes(), TRANSPOSICAO_FUNDO)
        self.assertEqual(len(topo.splitlines()), 9)
        self.assertEqual(len(fundo.splitlines()), 9)
        self.assertIn('"N_CONDUTORES"= 40', topo)
        self.assertIn('"N_CONDUTORES"= 30', fundo)
        self.assertIn('"N_COLUNAS_CONDUTORES"= 3', fundo)
        self.assertIn('"COMPRIMENTO_PONTA_LIGACAO"= 850', fundo)
        self.assertNotIn("COMPRIMENTO_PONTA_OPOSTA", topo)
        self.assertNotIn("ESPESSURA_CONDUTOR_NU", fundo)
        self.assertNotIn("PONTA_EXCEDENTE", fundo)

        dados.pop("gerar_roebel")
        dados.pop("gerar_transposicao_fundo")
        form = ModeloCADForm(dados, modelo=ROEBEL, medidas=medidas)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(set(form.valores_equacoes()), {entrada.nome for entrada in entradas(TRANSPOSICAO_TOPO)})

    @patch("solidworks.geracao._gerar_peca")
    def test_barras_iguais_geram_uma_transposicao_com_um_txt(self, gerar_peca):
        gerar_peca.side_effect = lambda _, caminho, modelo: caminho.write_bytes(b"peca")
        with TemporaryDirectory() as temp:
            pasta = Path(temp)
            titulo = "Usina"
            valores = {"N_CONDUTOR_TOPO": 40, "N_CONDUTOR_FUNDO": 30, "N_COLUNAS_CONDUTORES": 2}
            for barras_iguais, transposicao in ((True, TRANSPOSICAO_TOPO), (False, TRANSPOSICAO_ALINHADA)):
                with self.assertRaisesMessage(GeracaoIncompleta, "Selecione modelos compatíveis"):
                    gerar_modelo(
                        pasta, titulo, valores, modelo=ROEBEL, modelos=(transposicao,),
                        barras_iguais=barras_iguais,
                    )
            resultado = gerar_modelo(
                pasta, titulo, valores, modelo=ROEBEL, modelos=(TRANSPOSICAO_ALINHADA,), barras_iguais=True,
            )
            self.assertEqual([peca.name for peca in resultado.pecas], ["transposicao_alinhada_usina.SLDPRT"])
            self.assertEqual([txt.name for txt in resultado.equacoes], ["variaveis_transposicao_alinhada_usina.txt"])
            texto = resultado.equacoes[0].read_text()
            self.assertIn('"N_CONDUTORES"= 40', texto)
            self.assertNotIn("FUNDO", texto)
            gerar_peca.assert_called_once()

    @patch("solidworks.geracao._gerar_peca")
    def test_armazena_um_txt_por_modelo_sem_sobrescrever(self, gerar_peca):
        gerar_peca.side_effect = lambda equacoes, peca, modelo: peca.write_bytes(b"peca de teste")
        with TemporaryDirectory() as temp:
            opcoes = {"modelo": ROEBEL, "modelos": (ROEBEL, ENCHIMENTO, FORMA)}
            modelo = gerar_modelo(Path(temp), "UHE Volta Grande", {}, **opcoes)
            self.assertEqual(modelo.equacoes[0].parent.name, "Modelos SW")
            self.assertEqual([p.name for p in modelo.equacoes], [
                "variaveis_barra_roebel_uhe_volta_grande.txt",
                "variaveis_enchimento_ranhura_uhe_volta_grande.txt",
                "variaveis_forma_barra_roebel_uhe_volta_grande.txt",
            ])
            self.assertEqual([p.name for p in modelo.pecas], [
                "barra_roebel_uhe_volta_grande.SLDPRT", "enchimento_ranhura_uhe_volta_grande.SLDPRT",
                "forma_barra_roebel_uhe_volta_grande.SLDPRT",
            ])
            self.assertEqual([chamada.args[0] for chamada in gerar_peca.call_args_list], list(modelo.equacoes))
            self.assertEqual([chamada.args[2] for chamada in gerar_peca.call_args_list], [ROEBEL, ENCHIMENTO, FORMA])
            with self.assertRaises(GeracaoIncompleta):
                gerar_modelo(Path(temp), "UHE Volta Grande", {}, **opcoes)

    @patch("solidworks.geracao._gerar_peca")
    def test_complemento_usa_txt_proprio_sem_sobrescrever(self, gerar_peca):
        gerar_peca.side_effect = lambda equacoes, peca, modelo: peca.write_bytes(b"peca")
        with TemporaryDirectory() as temp:
            primeira = gerar_modelo(Path(temp), "Usina", {}, modelo=ROEBEL, modelos=(ROEBEL,))
            texto = primeira.equacoes[0].read_bytes()
            nova = gerar_modelo(
                Path(temp), "Usina", {"COMPRIMENTO_FORMA_TOPO": 1400}, modelo=ROEBEL, modelos=(FORMA,),
            )
            self.assertTrue(nova.pecas[0].exists())
            self.assertEqual(primeira.equacoes[0].read_bytes(), texto)
            self.assertIn('"COMPRIMENTO_FORMA_TOPO"= 1400', nova.equacoes[0].read_text())
            self.assertNotIn('"PASSO"', nova.equacoes[0].read_text())

    @patch("solidworks.geracao._gerar_peca", side_effect=GeracaoIncompleta("Falha"))
    def test_remove_txt_da_tentativa_se_o_cad_falhar(self, gerar_peca):
        with TemporaryDirectory() as temp:
            with self.assertRaises(GeracaoIncompleta):
                gerar_modelo(Path(temp), "Piloto", {}, modelo=ROEBEL, modelos=(ROEBEL,))
            self.assertEqual(list((Path(temp) / "Modelos SW").iterdir()), [])


class MedidasProjetoCavaleteTests(TestCase):
    def setUp(self):
        self.maquina = Maquina.objects.create(numero_serie="SW-CAVALETE")
        self.estator = DadosEstator.objects.create(
            maquina=self.maquina, tipo_bobina="multiespiras", tipo_bobinado="cavalete",
            possui_varios_tamanhos_bobina=True, numero_bobinas=27, numero_condutores_por_espira=4,
            numero_espiras_por_bobina=5, diametro_interno_nucleo=Decimal("585"),
        )
        self.geometria = DadosGeometricosMaquina.objects.create(
            maquina=self.maquina, tipo_ranhura="ranhura1", ranhura_a=60, ranhura_b=20,
            ranhura_c=55, ranhura_d=5, ranhura_e=Decimal("3.6"), folga_ranhura=Decimal("0.4"),
        )
        condutor = Condutor.objects.create(
            codigo_material="SW-CAV-COND", nome="Condutor",
            largura_mm=8, altura_mm=4, largura_isolacao_mm=Decimal("8.3"), altura_isolacao_mm=Decimal("4.7"),
        )
        MateriaisBobinagemRoebel.objects.create(maquina=self.maquina, posicao="unica", condutor=condutor)
        for numero, quantidade in enumerate((6, 6, 6, 6, 3), start=1):
            BobinaVariacaoEstator.objects.create(
                dados_estator=self.estator, ordem=numero, passo=str(16 + numero * 2), quantidade=quantidade,
                parte_reta_mm=1175, cabeceira_a_mm=670, raio_cabeceira_mm=405 + numero * 15,
            )

    def test_prontuario_preenche_os_cinco_grupos_e_preserva_as_expressoes(self):
        perifericos = DadosPerifericos.objects.create(maquina=self.maquina)
        CalcoRanhura.objects.create(dados_perifericos=perifericos, posicao="fundo", espessura_mm=Decimal("0.7"), quantidade=2)
        medidas = medidas_do_projeto(self.maquina, CAVALETE)
        self.assertEqual(medidas["parte_reta"], Decimal("1175"))
        self.assertEqual(medidas["dente_ranhura"], Decimal("5"))
        self.assertEqual(medidas["espessura_isolacao"], Decimal("1.5"))
        self.assertEqual(medidas["calco_fundo"], Decimal("1.4"))
        self.assertEqual(medidas["raio_interno_estator"], Decimal("292.5"))
        self.assertEqual(medidas["n_ranhuras"], 54)
        self.assertEqual(medidas["passo"], 26)
        form = ModeloCADForm(modelo=CAVALETE, medidas=medidas)
        grupos = dict(next(form.secoes_medidas)[2])
        for numero in range(1, 6):
            self.assertEqual(
                [campo.name for campo, _ in grupos[f"Bobina {numero}"]],
                [f"raio_cabeceira_{numero}", f"passo_{numero}"],
            )
            self.assertEqual(form[f"passo_{numero}"].initial, 16 + numero * 2)
            self.assertEqual(form[f"raio_cabeceira_{numero}"].initial, Decimal(405 + numero * 15))
        self.assertEqual(form["raio_vertical"].help_text, "Referência do TXT")
        txt = gerar_texto(medidas, CAVALETE)
        self.assertIn('"passo_angular_5"= 360 / "n_ranhuras" * ( "passo_5" - 1 )', txt)
        self.assertIn('"passo_5"= 26', txt)
        self.assertIn('"raio_cabeceira_5"= 480', txt)

    def test_parte_reta_divergente_pede_entrada_e_dente_usa_perfil_da_ranhura(self):
        self.estator.variacoes_bobinas.filter(ordem=2).update(parte_reta_mm=1210)
        self.geometria.tipo_ranhura = "ranhura2"
        self.geometria.ranhura_d = None
        self.geometria.save()
        avisos = []
        medidas = medidas_do_projeto(self.maquina, CAVALETE, avisos=avisos)
        self.assertEqual(medidas["dente_ranhura"], Decimal("5"))
        self.assertIsNone(medidas["parte_reta"])
        self.assertTrue(avisos)
        form = ModeloCADForm(modelo=CAVALETE, medidas=medidas)
        self.assertIsNone(form["parte_reta"].initial)
        self.assertNotIn("data-referencia-editavel", form.fields["parte_reta"].widget.attrs)
        self.geometria.tipo_ranhura = "ranhura3"
        self.geometria.save()
        self.assertNotIn("dente_ranhura", medidas_do_projeto(self.maquina, CAVALETE))

    def test_cavalete_de_tamanho_unico_consulta_o_croqui_geral(self):
        self.estator.possui_varios_tamanhos_bobina = False
        self.estator.passo = "25"
        self.estator.save()
        DadosConstrutivosBobina.objects.create(
            maquina=self.maquina, croqui_k=1110, raio_cabeceira_cavalete_mm=495,
        )
        medidas = medidas_do_projeto(self.maquina, CAVALETE)
        self.assertEqual(medidas["passo_1"], 25)
        self.assertEqual(medidas["parte_reta"], Decimal("1110"))
        self.assertEqual(medidas["raio_cabeceira_1"], Decimal("495"))
        self.assertNotIn("passo_2", medidas)


class MedidasProjetoRoebelTests(TestCase):
    @patch("solidworks.piloto.CompiladorCalculos.executar", return_value={})
    def test_prefere_calcos_de_topo_e_sugere_forma_pela_parte_reta_de_cada_lado(self, _executar_calculos):
        maquina = Maquina.objects.create(numero_serie="SW-ROEBEL")
        DadosEstator.objects.create(maquina=maquina, tipo_bobina="barra_roebel", tipo_bobinado="ondulado")
        croqui = DadosConstrutivosBobina.objects.create(
            maquina=maquina, barras_topo_fundo_iguais=False,
            fundo_l=Decimal("1256"), topo_l=Decimal("1266"),
            raio_desloc_radial=Decimal("215"), angulo_desloc_radial=Decimal("0"),
            topo_desloc_radial=Decimal("41"), desloc_tangencial=Decimal("242.5"),
        )
        perifericos = DadosPerifericos.objects.create(maquina=maquina)
        for posicao, espessura, quantidade in (
            ("fundo", "0.5", 1), ("meio", "6", 1), ("topo", "1.1", 2), ("topo", "0.5", 1),
        ):
            CalcoRanhura.objects.create(
                dados_perifericos=perifericos, posicao=posicao,
                espessura_mm=Decimal(espessura), quantidade=quantidade,
            )

        medidas = medidas_do_projeto(maquina, ROEBEL)
        formulario = ModeloCADForm(modelo=ROEBEL, medidas=medidas)
        self.assertEqual(formulario["ESPESSURA_CALCO_FUNDO"].initial, Decimal("0.5"))
        self.assertEqual(formulario["ESPESSURA_CALCO_MEIO"].initial, Decimal("6"))
        self.assertEqual(medidas["ESPESSURA_CALCO_COMPENSACAO"], Decimal("2.7"))
        self.assertNotIn("ESPESSURA_CALCO_COMPENSACAO", formulario.fields)
        self.assertEqual(formulario["COMPRIMENTO_FORMA_FUNDO"].initial, Decimal("1306"))
        self.assertEqual(formulario["COMPRIMENTO_FORMA_TOPO"].initial, Decimal("1316"))
        self.assertEqual(formulario["RAIO_DESLOC_RADIAL"].initial, Decimal("215"))
        self.assertEqual(formulario["RAIO_TANGENCIAL_INT"].initial, Decimal("85"))
        self.assertEqual(formulario["RAIO_TANGENCIAL_INT"].help_text, "Referência do TXT")
        self.assertEqual(formulario["ANGULO_DESLOC_RADIAL"].initial, Decimal("0"))
        self.assertEqual(formulario["DESLOC_RADIAL"].initial, Decimal("41"))
        self.assertEqual(formulario["DESLOC_RADIAL_DIF"].initial, Decimal("8"))
        self.assertEqual(medidas["DESLOC_TANGENCIAL"], Decimal("242.5"))
        self.assertNotIn("DESLOC_TANGENCIAL", formulario.fields)
        self.assertNotIn("DESLOC_RADIAL_FUNDO", formulario.fields)
        for topo, fundo, base, diferenca in (
            ("53", "41", "41", "12"), ("41", "53", "41", "12"), ("41", "41", "41", "0"),
        ):
            with self.subTest(topo=topo, fundo=fundo):
                croqui.topo_desloc_radial = Decimal(topo)
                croqui.fundo_desloc_radial = Decimal(fundo)
                croqui.save()
                calculadas = medidas_do_projeto(maquina, ROEBEL)
                self.assertEqual(calculadas["DESLOC_RADIAL"], Decimal(base))
                self.assertEqual(calculadas["DESLOC_RADIAL_DIF"], Decimal(diferenca))
        texto = gerar_texto({nome: valor for nome, valor in medidas.items() if nome.startswith(("RAIO_", "DESLOC_", "ANGULO_"))})
        self.assertIn('"RAIO_DESLOC_RADIAL"= 215\r\n', texto)
        self.assertIn('"DESLOC_RADIAL_DIF"= 8\r\n', texto)
        self.assertNotIn("DESLOC_TANGENCIAL", texto)

        dados = {**dados_formulario(), "gerar_forma": "on", "COMPRIMENTO_FORMA_TOPO": "1320"}
        formulario = ModeloCADForm(dados, modelo=ROEBEL, medidas=medidas)
        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.assertEqual(formulario.valores_equacoes()["COMPRIMENTO_FORMA_TOPO"], Decimal("1320"))


class PilotoRoebelViewTests(TestCase):
    def setUp(self):
        self.url = reverse("solidworks:piloto_roebel")
        usuario = get_user_model().objects.create_user(username="piloto")
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(usuario)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        usuario.is_superuser = True
        usuario.save(update_fields=["is_superuser"])

    def criar_projeto(self, numero):
        cliente, _ = Cliente.objects.get_or_create(nome="Cliente SolidWorks")
        ordem = OrdemServico.objects.create(numero=numero, nome="UG01 Gerador", maquina=self.maquina, cliente=cliente)
        projeto = Projeto.objects.bulk_create([Projeto(ordem_cadastros=ordem)])[0]
        conjunto = Conjunto.objects.bulk_create([Conjunto(os=projeto, acronimo_vv="02", titulo_1="Bobinado")])[0]
        subconjunto = Subconjunto.objects.bulk_create([Subconjunto(conjunto=conjunto, acronimo_uu="01")])[0]
        documentos = []
        for n, titulo in (("01", "Barra de topo"), ("02", "Barra de fundo")):
            item = Item.objects.bulk_create([Item(subconjunto=subconjunto, acronimo_tt=n, titulo_3=titulo)])[0]
            documentos.append(DocumentoItem.objects.create(item=item, tipo_documento="DT", criado_por="Piloto"))
        return projeto, documentos

    def preparar_fluxo(self):
        self.maquina = Maquina.objects.create(numero_serie="SW-TESTE")
        DadosEstator.objects.create(maquina=self.maquina, tipo_bobina="barra_roebel", tipo_bobinado="ondulado")
        projeto, desenhos = self.criar_projeto("2920.03-2026")
        url = f"{self.url}?projeto={projeto.pk}&maquina={self.maquina.pk}"
        felipe = get_user_model().objects.create_user(
            username="felipe", first_name="Felipe", last_name="Ghirardelli",
        )
        with patch("solidworks.etapas.configuracoes_do_template", return_value=("Topo", "Fundo")):
            resposta = self.client.post(url, {**dados_formulario(), "acao": "propriedades"})
        self.assertContains(resposta, "PROP. PART. INSIGHT.prtprp")
        self.assertContains(resposta, desenhos[0].codigo_completo)
        grupos = resposta.context["grupos_propriedades"]
        self.assertEqual(grupos[0].configuracoes[0][1]["verificador"].initial, felipe.pk)
        dados = {
            **dados_formulario(), "acao": "gerar", "configuracoes": resposta.context["token_configuracoes"],
        }
        for i, desenho in enumerate(desenhos):
            dados[f"roebel-{i}-desenho"] = desenho.pk
            dados[f"roebel-{i}-verificador"] = felipe.pk
            dados[f"roebel-{i}-aprovador"] = felipe.pk
        return url, desenhos, dados

    @patch("solidworks.views.medidas_do_projeto", return_value={"LARGURA_RANHURA": Decimal("23.10")})
    @patch("solidworks.views.gerar_modelo")
    def test_grava_apenas_na_etapa_final_e_registra_desenhos_distintos(self, gerar, _medidas):
        url, desenhos, dados = self.preparar_fluxo()
        gerar.assert_not_called()
        self.assertContains(self.client.get(url), "Cadastro da máquina")

        def simular_geracao(*args, pecas, ao_gravar, **kwargs):
            peca = pecas[ROEBEL]
            self.assertEqual(peca.nome, "barra roebel ondulada - 2920.03-2026.SLDPRT")
            topo, fundo = peca.configuracoes
            self.assertEqual(topo.propriedades["Título 03"], "Barra de topo")
            self.assertEqual(fundo.propriedades["N° do Desenho"], desenhos[1].codigo_completo)
            self.assertEqual(topo.propriedades["Alteração 01"], "Emissão Inicial")
            resultado = SimpleNamespace(pecas=(Path(peca.nome),), equacoes=(Path("variaveis_teste.txt"),))
            ao_gravar(resultado)
            return resultado

        gerar.side_effect = simular_geracao
        self.assertContains(self.client.post(url, dados), "Geração concluída e verificada")
        geracao = GeracaoCAD.objects.get()
        self.assertEqual(list(geracao.configuracoes.values_list("desenho_id", flat=True)), [d.pk for d in desenhos])
        self.assertEqual(geracao.configuracoes.first().arquivo_equacoes, "variaveis_teste.txt")
        self.assertContains(self.client.get(url), "Histórico da OS")

    @patch("solidworks.etapas.configuracoes_do_template", return_value=("Valor predeterminado", "ESCALONADO"))
    def test_transposicao_respeita_a_configuracao_das_barras_do_estator(self, listar_configuracoes):
        url, _, _ = self.preparar_fluxo()
        estator = self.maquina.dados_estator
        for iguais, opcoes in (
            (True, ("transposicao_alinhada",)),
            (False, ("transposicao_topo", "transposicao_fundo")),
        ):
            with self.subTest(barras_iguais=iguais):
                estator.barras_topo_fundo_iguais = iguais
                estator.save()
                resposta = self.client.get(url)
                form = resposta.context["form"]
                self.assertEqual(tuple(m.chave for m in form.opcoes[3:]), opcoes)
                if iguais:
                    self.assertContains(resposta, 'name="COMPRIMENTO_TOTAL_TRANSPOSICAO"')
                    self.assertNotContains(resposta, 'name="COMPRIMENTO_TOTAL_TRANSPOSICAO_TOPO"')
                    detalhes = form.detalhes_medidas["transposicao_alinhada"]
                    self.assertEqual(detalhes["LARGURA_CONDUTOR_TOPO"]["rotulo"], "Largura do condutor isolado (mm)")
                    dados = {
                        "acao": "propriedades", "revisar": "on", "gerar_transposicao_alinhada": "on",
                        **{entrada.nome: str(entrada.referencia) for entrada in entradas(TRANSPOSICAO_ALINHADA)},
                    }
                    resposta = self.client.post(url, dados)
                    grupos = resposta.context["grupos_propriedades"]
                    self.assertEqual([grupo.modelo for grupo in grupos], [TRANSPOSICAO_ALINHADA])
                    listar_configuracoes.assert_called_with(TRANSPOSICAO_ALINHADA)
                else:
                    self.assertContains(resposta, 'name="COMPRIMENTO_TOTAL_TRANSPOSICAO_TOPO"')
                    self.assertContains(resposta, 'name="COMPRIMENTO_TOTAL_TRANSPOSICAO_FUNDO"')

    @patch("solidworks.views.medidas_do_projeto", return_value={})
    @patch("solidworks.views.gerar_modelo")
    def test_rejeita_desenho_fora_da_os(self, gerar, _medidas):
        url, _, dados = self.preparar_fluxo()
        _, outros_desenhos = self.criar_projeto("3000.01-2026")
        dados["roebel-1-desenho"] = outros_desenhos[0].pk
        resposta = self.client.post(url, dados)
        self.assertEqual(resposta.status_code, 200)
        form_fundo = resposta.context["grupos_propriedades"][0].configuracoes[1][1]
        self.assertEqual(form_fundo.errors.as_data()["desenho"][0].code, "invalid_choice")
        gerar.assert_not_called()
