from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from django.test import TestCase
from django.urls import reverse

from cadastros.models import Cliente, DadosEstator, Maquina, OrdemServico, Usinas
from ensaios.models import RegistroEnsaio, TipoEnsaio
from organizador.models import Conjunto, DocumentoItem, Item, OrdemServico as ProjetoOrganizador, Subconjunto

from .projetos.contexto import SESSAO_RECENTES, url_prontuario, url_secao


class ProjetosNavegacaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(username="usuario_projetos")
        cliente = Cliente.objects.create(nome="Energia do Vale")
        usina = Usinas.objects.create(nome="Usina do Vale")
        cls.principal = Maquina.objects.create(numero_serie="PRINCIPAL-01", cliente=cliente)
        cls.secundaria = Maquina.objects.create(numero_serie="SECUNDARIA-02", cliente=cliente)
        cls.os_a = OrdemServico.objects.create(
            numero="3068.01-2026", nome="Reparo do estator", cliente=cliente, maquina=cls.principal,
        )
        cls.os_a.maquinas.add(cls.secundaria)
        cls.os_a.usinas.add(usina)
        cls.os_b = OrdemServico.objects.create(numero="2920.03-2026", nome="Inspeção", cliente=cliente)
        cls.acervo = ProjetoOrganizador.objects.create(ordem_cadastros=cls.os_a, descricao="Acervo de teste")
        conjunto = Conjunto.objects.create(os=cls.acervo, acronimo_vv="01", titulo_1="Estator", criado_por="Teste")
        subconjunto = Subconjunto.objects.create(conjunto=conjunto, acronimo_uu="01", titulo_2="Bobinado", criado_por="Teste")
        item = Item.objects.create(subconjunto=subconjunto, acronimo_tt="01", titulo_3="Barra", criado_por="Teste")
        cls.documento = DocumentoItem.objects.create(item=item, tipo_documento="DT", criado_por="Teste")
        tipo = TipoEnsaio.objects.create(nome="Inspeção elétrica")
        cls.ensaio_a = RegistroEnsaio.objects.create(
            ordem_servico=cls.os_a, maquina=cls.principal, tipo_ensaio=tipo,
            data_realizacao=timezone.now(), responsavel=cls.usuario,
        )
        cls.ensaio_b = RegistroEnsaio.objects.create(
            ordem_servico=cls.os_b, maquina=cls.secundaria, tipo_ensaio=tipo,
            data_realizacao=timezone.now(), responsavel=cls.usuario,
        )
        ProjetoOrganizador.objects.create(descricao="Acervo legado")

    def setUp(self):
        self.client.force_login(self.usuario)

    def test_entrada_abre_documentos_globais_mesmo_com_os_recente(self):
        self.client.get(url_secao("visao-geral", self.os_a.pk))
        resposta = self.client.get(reverse("portal:projetos:entrada"), follow=True)
        self.assertEqual(resposta.redirect_chain, [(url_secao("documentos"), 302)])
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Todos os projetos")
        self.assertContains(resposta, 'data-projetos-seletor')
        self.assertContains(resposta, 'id="projetos-documentos-root"')
        grupos = resposta.context["documentos_initial_data"]["grupos"]
        self.assertTrue(any(grupo["total"] == 1 for grupo in grupos))
        self.assertTrue(any(not grupo["numero_os"] for grupo in grupos))
        self.assertContains(resposta, url_secao("documentos", self.os_a.pk))

    def test_os_explicita_identifica_a_pagina_e_nao_depende_da_ultima_selecao(self):
        a = url_secao("documentos", self.os_a.pk)
        b = url_secao("fotos", self.os_b.pk)
        self.client.get(a)
        resposta_b = self.client.get(b)
        self.assertEqual(resposta_b.context["initial_data"]["os_id"], self.os_b.pk)
        self.assertContains(resposta_b, 'id="fotos-os-root"')
        self.assertContains(resposta_b, url_secao("documentos", self.os_b.pk))
        self.assertEqual(self.client.session[SESSAO_RECENTES], [self.os_b.pk, self.os_a.pk])
        resposta_a = self.client.get(a)
        self.assertEqual(resposta_a.context["os"].ordem_cadastros, self.os_a)
        self.assertContains(resposta_a, 'id="react-organizador-detalhe-root"')
        self.assertNotContains(resposta_a, "Acervo legado")
        self.assertEqual(self.client.get(url_secao("documentos", 999_999)).status_code, 404)

    def test_documentos_ausentes_e_destinos_sem_os(self):
        resposta = self.client.get(url_secao("documentos", self.os_b.pk))
        self.assertContains(resposta, "Esta OS ainda não possui um acervo")
        resposta = self.client.get(url_secao("calculos"))
        self.assertContains(resposta, "Selecione uma ordem de serviço")
        resposta = self.client.get(url_secao("ensaios"))
        self.assertContains(resposta, 'id="react-ensaios-root"')
        self.assertNotContains(resposta, "Modelos 3D")

    def test_busca_respeita_o_destino_e_filtra_por_usina_e_cliente(self):
        url = reverse("portal:projetos:buscar_ordens")
        resposta = self.client.get(url, {"q": "Energia Usina", "secao": "fotos"}).json()
        self.assertEqual(
            [(linha["numero"], linha["url"]) for linha in resposta["resultados"]],
            [(self.os_a.numero, url_secao("fotos", self.os_a.pk))],
        )
        self.assertIsNone(resposta["proxima_pagina"])
        self.assertEqual(self.client.get(url, {"secao": "modelos-3d"}).status_code, 404)

    def test_visao_geral_exibe_dados_da_os_e_das_maquinas_vinculadas(self):
        self.os_a.localizacao = "Casa de máquinas, unidade 2"
        self.os_a.tag_equipamento = "TAG DA OS 23"
        self.os_a.tipo_acionamento = OrdemServico.TipoAcionamento.HIDROGERADOR
        self.os_a.tipos_servico = [OrdemServico.TipoServico.REBOBINAMENTO]
        self.os_a.componentes = [OrdemServico.ComponenteMaquina.NUCLEO_ESTATOR]
        self.os_a.save()
        self.principal.tag_equipamento = "TAG PRINCIPAL 19"
        self.principal.potencia_kw = "400"
        self.principal.fator_potencia = "0.8"
        self.principal.tensao_v = 690
        self.principal.save()
        self.secundaria.potencia_kva = 35
        self.secundaria.tag_equipamento = "TAG SECUNDÁRIA 27"
        self.secundaria.save()

        resposta = self.client.get(url_secao("visao-geral", self.os_a.pk))
        self.assertEqual([item["objeto"] for item in resposta.context["maquinas"]], [self.principal, self.secundaria])
        self.assertContains(resposta, f"{reverse('operacao:home')}?os={self.os_a.numero}&amp;editar=1")
        self.assertTemplateUsed(resposta, "operacao/partials/resumo_os.html")
        operacao = self.client.get(reverse("operacao:home"), {"os": self.os_a.numero})
        self.assertTemplateUsed(operacao, "operacao/partials/resumo_os.html")
        self.assertContains(operacao, "btn-abrir-edicao-extra")
        self.assertNotContains(resposta, "Abrir dados da OS")
        for texto in (
            "Resumo e Escopo da Ordem de Serviço", self.os_a.numero, self.os_a.nome, "Energia do Vale",
            "Casa de máquinas, unidade 2", "TAG DA OS 23", "Usina do Vale", "Rebobinamento",
            "Núcleo Magnético do Estator", "Cadastrada em", "535,00 kVA", "Máquina principal",
            "TAG PRINCIPAL 19", "400 kW", "500 kVA", "690 V", "TAG SECUNDÁRIA 27", "35 kVA",
        ):
            self.assertContains(resposta, texto)
        for maquina in (self.principal, self.secundaria):
            self.assertContains(resposta, url_prontuario(self.os_a, maquina))

    def test_visao_geral_mostra_a_planta_fabril_sem_maquinas(self):
        self.os_b.tipo_planta = OrdemServico.TipoPlanta.PLANTA_FABRIL
        self.os_b.unidade_fabril = "Unidade fabril sul"
        self.os_b.save()
        resposta = self.client.get(url_secao("visao-geral", self.os_b.pk))
        self.assertContains(resposta, "Unidade / Planta Fabril")
        self.assertContains(resposta, "Unidade fabril sul")
        self.assertContains(resposta, "Esta OS ainda não possui máquinas vinculadas.")
        self.assertNotContains(resposta, self.principal.numero_serie)

    def test_prontuario_abre_principal_e_rejeita_maquina_fora_da_os(self):
        entrada = self.client.get(url_secao("prontuarios", self.os_a.pk), follow=True)
        self.assertEqual(entrada.redirect_chain, [(url_prontuario(self.os_a, self.principal), 302)])
        self.assertContains(entrada, 'data-projetos-seletor')
        self.assertContains(entrada, url_prontuario(self.os_a, self.secundaria))
        aba = self.client.get(reverse("maquinas:estator", args=[self.secundaria.pk]), {"projeto_os": self.os_a.pk})
        self.assertContains(aba, 'data-projetos-seletor')
        self.assertEqual(self.client.get(url_prontuario(self.os_b, self.principal)).status_code, 404)
        self.assertEqual(self.client.post(url_prontuario(self.os_b, self.principal)).status_code, 404)
        self.assertNotContains(self.client.get(reverse("maquinas:home", args=[self.principal.pk])), "data-projetos-seletor")

    def test_fotos_globais_abrem_a_galeria_dentro_do_projeto(self):
        resposta = self.client.get(url_secao("fotos"))
        self.assertContains(resposta, 'id="fotos-lista-root"')
        api = resposta.context["initial_data"]["api_os"]
        resultados = self.client.get(f"{api}&q={self.os_a.numero}").json()["results"]
        self.assertEqual([item["url_galeria"] for item in resultados], [url_secao("fotos", self.os_a.pk)])

    def test_ensaios_filtram_no_servidor_e_protegem_o_detalhe_de_outra_os(self):
        globais = self.client.get(url_secao("ensaios")).context["initial_data"]["ensaios"]
        self.assertEqual({item["id"] for item in globais}, {self.ensaio_a.pk, self.ensaio_b.pk})
        resposta = self.client.get(url_secao("ensaios", self.os_a.pk))
        dados = resposta.context["initial_data"]
        self.assertEqual([item["id"] for item in dados["ensaios"]], [self.ensaio_a.pk])
        self.assertContains(self.client.get(dados["ensaios"][0]["detalhe_url"]), "data-projetos-seletor")
        self.assertContains(self.client.get(dados["urls"]["novo_ensaio"]), "data-proteger-edicao")
        resposta = self.client.get(reverse("ensaios:detalhe", args=[self.ensaio_b.pk]), {"projeto_os": self.os_a.pk})
        self.assertEqual(resposta.status_code, 404)

    @patch("organizador.views.documentos._sincronizar_pasta_documento")
    def test_gerenciamento_documental_preserva_os_do_acervo(self, _sincronizar):
        url = reverse("organizador:gerenciar_documento_arquivos", args=[self.documento.pk])
        resposta = self.client.get(url, {"projeto_os": self.os_a.pk})
        self.assertContains(resposta, "data-projetos-seletor")
        self.assertEqual(resposta.context["initial_data"]["urls"]["voltar_os"], url_secao("documentos", self.os_a.pk))
        self.assertEqual(self.client.get(url, {"projeto_os": self.os_b.pk}).status_code, 404)

    @patch("solidworks.views.medidas_do_projeto", return_value={})
    def test_modelagem_usa_os_explicita_e_maquina_principal(self, _medidas):
        url = url_secao("modelos-3d", self.os_a.pk)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.usuario.user_permissions.add(Permission.objects.get(codename="change_maquina", content_type__app_label="cadastros"))
        for maquina in (self.principal, self.secundaria):
            DadosEstator.objects.update_or_create(
                maquina=maquina, defaults={"tipo_bobina": "barra_roebel", "tipo_bobinado": "ondulado"},
            )
        visao = self.client.get(url_secao("visao-geral", self.os_a.pk))
        self.assertContains(visao, 'aria-label="Abrir Modelos 3D em janela"')
        self.assertContains(visao, url_secao("modelos-3d", self.os_a.pk, janela=1))
        self.assertNotContains(visao, f'href="{url}"')
        resposta = self.client.get(url, {"projeto": 999})
        self.assertContains(resposta, "data-projetos-seletor")
        self.assertNotContains(resposta, 'data-projetos-abrir-janela')
        self.assertEqual(resposta.context["piloto"].maquina, self.principal)
        self.assertEqual(self.client.get(url, {"maquina": self.secundaria.pk}).context["piloto"].maquina, self.secundaria)
        self.assertIsNone(self.client.get(url, {"maquina": 999}).context["piloto"])

        janela = url_secao("modelos-3d", self.os_a.pk, janela=1, maquina=self.secundaria.pk)
        avulsa = self.client.get(janela)
        self.assertEqual(avulsa.context["piloto"].maquina, self.secundaria)
        self.assertNotContains(avulsa, 'data-projetos-seletor')
        self.assertNotContains(avulsa, 'id="sg-floating-dock"')
        self.assertContains(avulsa, '<input type="hidden" name="janela" value="1">')

    def test_calculos_em_janela_preserva_escopo_e_exige_login(self):
        url = url_secao("calculos", self.os_a.pk, maquina=self.secundaria.pk, secao="bobinagem")
        normal = self.client.get(url)
        self.assertNotContains(normal, "data-projetos-abrir-janela")
        janela = url_secao("calculos", self.os_a.pk, janela=1, maquina=self.secundaria.pk, secao="bobinagem")
        avulsa = self.client.get(janela)
        dados = avulsa.context["initial_data"]
        self.assertTrue(dados["em_janela"])
        self.assertEqual(dados["maquina"]["id"], self.secundaria.pk)
        self.assertEqual(dados["secao_inicial"], "bobinagem")
        self.assertEqual(dados["urls"]["api_compilar"], normal.context["initial_data"]["urls"]["api_compilar"])
        self.assertContains(avulsa, url_secao("calculos", self.os_a.pk, maquina=self.principal.pk, secao="bobinagem", janela=1).replace("&", "&amp;"))
        self.assertNotContains(avulsa, 'data-projetos-seletor')
        self.assertNotContains(avulsa, 'id="sg-floating-dock"')
        self.client.logout()
        resposta = self.client.get(janela)
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(resposta.url).query)["next"], [janela])

    def test_visao_geral_concentra_acoes_das_ferramentas_da_os(self):
        visao_url = url_secao("visao-geral", self.os_a.pk)
        calculos_url = url_secao("calculos", self.os_a.pk)
        visao = self.client.get(visao_url)
        self.assertContains(visao, 'aria-label="Ferramentas da OS"')
        self.assertContains(visao, 'aria-label="Abrir Cálculos em janela"')
        self.assertContains(visao, url_secao("calculos", self.os_a.pk, janela=1))
        self.assertNotContains(visao, f'href="{calculos_url}"')
        self.assertNotContains(visao, 'aria-label="Abrir Modelos 3D em janela"')

        documentos = self.client.get(url_secao("documentos"))
        self.assertNotContains(documentos, 'data-projetos-abrir-janela')
        self.assertNotContains(documentos, f'href="{url_secao("calculos")}"')
        self.assertEqual(self.client.get(reverse("portal:projetos:buscar_ordens"), {"secao": "calculos"}).status_code, 404)
        self.assertRedirects(self.client.get(reverse("maquinas:ir_calculos", args=[self.principal.pk])), visao_url)

    def test_menu_global_sem_seletor_e_entrada_autenticada(self):
        resposta = self.client.get(reverse("portal:home"))
        self.assertContains(resposta, reverse("portal:projetos:entrada"))
        self.assertNotContains(resposta, "data-projetos-seletor")
        resposta = self.client.get(reverse("maquinas:lista"))
        self.assertNotContains(resposta, "data-projetos-seletor")

        self.client.logout()
        self.assertEqual(self.client.get(reverse("portal:projetos:entrada")).status_code, 302)
        self.assertEqual(self.client.get(reverse("portal:projetos:buscar_ordens")).status_code, 401)
