from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cadastros.models import Cliente, OrdemServico
from organizador.models import Conjunto, DocumentoItem, Item, OrdemServico as Acervo, Subconjunto

from .projetos.contexto import url_secao
from .templatetags.documentos_projetos import url_documento_global


def _criar_documento(acervo, codigo, subcodigo, item_codigo, **dados):
    conjunto = Conjunto.objects.create(os=acervo, acronimo_vv=codigo, titulo_1="Estator", criado_por="Teste")
    sub, _ = Subconjunto.objects.get_or_create(
        conjunto=conjunto, acronimo_uu=subcodigo, defaults={"titulo_2": "Bobinado", "criado_por": "Teste"},
    )
    item = Item.objects.create(subconjunto=sub, acronimo_tt=item_codigo, titulo_3="Barra", criado_por="Teste")
    return DocumentoItem.objects.create(item=item, criado_por="Teste", **dados)


class DocumentosGlobaisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(username="consulta_documentos")
        cliente = Cliente.objects.create(nome="Cliente da consulta")
        cls.os1 = OrdemServico.objects.create(numero="3068.01-2026", nome="Projeto alfa", cliente=cliente)
        cls.os2 = OrdemServico.objects.create(numero="ABC 2920.03-2026", nome="Projeto beta", cliente=cliente)
        cls.acervo1 = Acervo.objects.create(ordem_cadastros=cls.os1, descricao="Acervo Alfa")
        cls.acervo2 = Acervo.objects.create(ordem_cadastros=cls.os2, descricao="Acervo Beta", modelo_codigo=Acervo.MODELO_2)
        cls.doc1 = _criar_documento(
            cls.acervo1, "02", "03", "04", tipo_documento="DT", disciplina="ELE",
            revisao="R02", status="Aprovado", titulo_3_custom="Tampa especial",
        )
        cls.doc2 = _criar_documento(
            cls.acervo2, "002", "000", "004", tipo_documento="RT", disciplina="MEC",
            revisao="R01", status="Em revisão",
        )
        cls.legado = Acervo.objects.create(descricao="Projeto legado")
        cls.doc_legado = _criar_documento(cls.legado, "05", "03", "04", tipo_documento="LM")
        cls.global_url = url_secao("documentos")

    def setUp(self):
        self.client.force_login(self.usuario)

    def url_ramo(self, tipo, pk):
        return reverse("portal:projetos:ramo_documentos", args=[tipo, pk])

    def test_arvore_carrega_somente_o_ramo_e_respeita_os_modelos(self):
        resposta = self.client.get(self.global_url)
        self.assertContains(resposta, self.os1.numero)
        grupos = resposta.context["documentos_initial_data"]["grupos"]
        self.assertTrue(any(not grupo["numero_os"] for grupo in grupos))
        self.assertTrue(all(grupo["ramos"] is None for grupo in grupos))
        self.assertNotContains(resposta, self.doc1.codigo_completo)

        ramo1 = self.client.get(self.url_ramo("os", self.os1.pk))
        self.assertContains(ramo1, 'data-nivel="conjunto"')
        self.assertContains(ramo1, 'data-nivel="subconjunto"')
        self.assertContains(ramo1, 'data-nivel="item"')
        self.assertContains(ramo1, self.doc1.codigo_completo)
        self.assertNotContains(ramo1, self.doc2.codigo_completo)

        ramo2 = self.client.get(self.url_ramo("os", self.os2.pk))
        self.assertContains(ramo2, 'data-nivel="componente"')
        self.assertContains(ramo2, 'data-nivel="item"')
        self.assertNotContains(ramo2, 'data-nivel="subconjunto"')
        self.assertContains(ramo2, self.doc2.codigo_completo)

        legado = self.client.get(self.url_ramo("acervo", self.legado.pk))
        self.assertContains(legado, self.doc_legado.codigo_completo)
        self.assertEqual(self.client.get(self.url_ramo("acervo", self.acervo1.pk)).status_code, 404)
        self.assertEqual(self.client.get(self.url_ramo("invalido", self.legado.pk)).status_code, 404)

    def test_busca_e_filtros_compartilhados_exibem_os_mesmos_documentos(self):
        filtros = {"q": "Tampa especial", "os": self.os1.numero, "tipo_documento": "DT",
                   "disciplina": "ELE", "revisao": "R02", "status": "Aprovado"}
        lista = self.client.get(self.global_url, {**filtros, "modo": "lista"})
        self.assertEqual([doc.pk for doc in lista.context["pagina_documentos"]], [self.doc1.pk])
        titulo_completo = self.client.get(self.global_url, {"modo": "lista", "q": self.doc1.nome_completo_formatado})
        self.assertEqual([doc.pk for doc in titulo_completo.context["pagina_documentos"]], [self.doc1.pk])
        arvore = self.client.get(self.global_url, filtros)
        self.assertEqual([grupo["ordem"] for grupo in arvore.context["grupos_documentos"]], [self.os1])
        self.assertEqual(arvore.context["grupos_documentos"][0]["total"], 1)
        ramo = self.client.get(self.url_ramo("os", self.os1.pk), filtros)
        self.assertContains(ramo, self.doc1.codigo_completo)
        self.assertNotContains(self.client.get(self.url_ramo("os", self.os2.pk), filtros), self.doc2.codigo_completo)

        for documento in (self.doc1, self.doc2, self.doc_legado):
            por_codigo = self.client.get(self.global_url, {"modo": "lista", "q": documento.nome_arquivo_padrao})
            self.assertEqual([item.pk for item in por_codigo.context["pagina_documentos"]], [documento.pk])
        lista_legado = self.client.get(self.global_url, {"modo": "lista", "os": "sem-os"})
        self.assertEqual([item.pk for item in lista_legado.context["pagina_documentos"]], [self.doc_legado.pk])
        os_invalida = self.client.get(self.global_url, {"modo": "lista", "os": "inexistente"})
        filtros_invalidos = os_invalida.context["documentos_initial_data"]["filtros"]
        erros_os = next(campo["erros"] for campo in filtros_invalidos if campo["nome"] == "os")
        self.assertEqual(erros_os, ["Esta OS não foi encontrada."])
        self.assertEqual(len(os_invalida.context["pagina_documentos"]), 0)

    def test_pagina_e_modo_persistem_ao_voltar_do_documento(self):
        for n in range(26):
            item = Item.objects.create(
                subconjunto=self.doc1.item.subconjunto, acronimo_tt=str(n + 10), criado_por="Teste",
            )
            DocumentoItem.objects.create(item=item, tipo_documento="DT", criado_por="Teste")
        resposta = self.client.get(self.global_url, {
            "os": self.os1.numero, "modo": "lista", "page": 2, "tipo_documento": "DT",
        })
        pagina = resposta.context["pagina_documentos"]
        self.assertEqual(pagina.number, 2)
        self.assertEqual(len(pagina), 2)
        retorno = resposta.context["retorno_documentos"]
        self.assertIn("page=2", retorno)
        dados = resposta.context["documentos_initial_data"]
        self.assertEqual(dados["paginacao"]["atual"], 2)
        self.assertEqual(len(dados["documentos"]), 2)
        abrir = dados["documentos"][0]["url"]
        self.assertEqual(parse_qs(urlsplit(abrir).query)["projeto_os"], [str(self.os1.pk)])
        with patch("organizador.views.documentos._sincronizar_pasta_documento"):
            gerenciar = self.client.get(abrir)
            self.assertEqual(gerenciar.context["initial_data"]["urls"]["voltar_os"], retorno)
            self.assertTrue(gerenciar.context["initial_data"]["consulta_global"])
            externo = self.client.get(url_documento_global(self.doc1, "//externo.tld/projetos/documentos/"))
            self.assertEqual(externo.context["initial_data"]["urls"]["voltar_os"], url_secao("documentos", self.os1.pk))

        ramo = self.client.get(self.url_ramo("os", self.os1.pk), {"q": self.doc1.codigo_completo})
        retorno = ramo.context["ramos"][0]["retorno"]
        self.assertIn(f"expandir=os-{self.os1.pk}", retorno)
        reaberta = self.client.get(retorno)
        grupo, = reaberta.context["documentos_initial_data"]["grupos"]
        self.assertEqual(grupo["chave"], f"os-{self.os1.pk}")
        self.assertIsNotNone(grupo["ramos"])
        self.assertContains(reaberta, self.doc1.codigo_completo)

    def test_ramo_json_entrega_os_niveis_e_o_retorno_para_o_react(self):
        headers = {"Accept": "application/json"}
        for os, doc, niveis in (
            (self.os1, self.doc1, ("conjunto", "subconjunto", "item")),
            (self.os2, self.doc2, ("componente", "item")),
        ):
            resposta = self.client.get(self.url_ramo("os", os.pk), {"q": doc.codigo_completo}, headers=headers)
            self.assertEqual(resposta.status_code, 200)
            self.assertIn("Accept", resposta.headers["Vary"])
            ramo, = resposta.json()["ramos"]
            no, = ramo["nos"]
            for nivel in niveis[:-1]:
                self.assertEqual(no["nivel"], nivel)
                no, = no["filhos"]
            self.assertEqual(no["nivel"], "item")
            folha, = no["documentos"]
            self.assertEqual(folha["codigo"], doc.codigo_completo)
            retorno, = parse_qs(urlsplit(folha["url"]).query)["retorno_documentos"]
            self.assertIn(f"expandir=os-{os.pk}", retorno)

        invalido = self.client.get(self.url_ramo("os", self.os1.pk), {"os": "inválida"}, headers=headers)
        self.assertEqual(invalido.status_code, 400)
        self.assertEqual(invalido.json(), {"ramos": []})

    def test_arvore_global_nao_cria_o_subconjunto_tecnico_em_leitura(self):
        conjunto = Conjunto.objects.bulk_create([Conjunto(
            os=self.acervo2, acronimo_vv="003", modelo_codigo=Acervo.MODELO_2, criado_por="Teste",
        )])[0]
        self.assertFalse(conjunto.subconjuntos.exists())
        resposta = self.client.get(self.url_ramo("os", self.os2.pk))
        self.assertContains(resposta, 'data-nivel="componente"', count=2)
        self.assertFalse(conjunto.subconjuntos.exists())
        self.client.logout()
        self.assertEqual(self.client.get(self.url_ramo("os", self.os2.pk)).status_code, 401)
