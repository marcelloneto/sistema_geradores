from __future__ import annotations

import io
import os
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from unittest.mock import PropertyMock, patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from cadastros.models import Cliente, OrdemServico, Usinas
from fotos.models import FotoOS, ServicoFotosOS
from fotos.services.fotografos_service import listar_fotografos
from fotos.services.galeria_service import serializar_galeria_os
from fotos.services.imagem_service import processar_imagem
from fotos.services.storage_service import (
    adicionar_foto,
    caminho_contido,
    criar_servico,
    fazer_backup_fotos,
    garantir_pasta_servico,
    sincronizar_pasta_servico,
    renomear_pasta_servico,
    resolver_caminho_os,
)
from fotos.services.zip_service import zip_os, zip_servico
from organizador.models.estrutura import OrdemServico as OrdemServicoOrganizador
from pcp.models.funcionarios import Funcionario


class FotosAppTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        override = override_settings(CAMINHO_BASE_PROJETOS=self.temp.name)
        override.enable()
        self.addCleanup(override.disable)
        self.usuario = get_user_model().objects.create_user(username="fotografo", password="teste")
        self.cliente = Cliente.objects.create(nome="Cliente Teste")
        self.os = OrdemServico.objects.create(numero="OS-100", nome="Gerador Teste", cliente=self.cliente)
        self.client.force_login(self.usuario)

    def criar_servico(self, nome="Reforma do Estator"):
        return criar_servico(self.os, nome, criado_por=self.usuario)

    def imagem(self, cor=(40, 80, 120), nome="foto.png", exif=None):
        imagem = Image.new("RGB", (80, 40), color=cor)
        buffer = io.BytesIO()
        imagem.save(buffer, format="PNG", exif=exif or b"")
        return SimpleUploadedFile(nome, buffer.getvalue(), content_type="image/png")

    def processada(self, cor=(40, 80, 120), nome="foto.png", exif=None):
        return processar_imagem(self.imagem(cor=cor, nome=nome, exif=exif), nome)

    def adicionar(self, servico, cor, data_ref=date(2026, 12, 10)):
        return adicionar_foto(servico, self.processada(cor=cor), data_ref, FotoOS.OrigemData.MANUAL, usuario=self.usuario)[0]

    def test_servico_normaliza_nome_e_impede_duplicata_case_accent(self):
        resposta = self.client.post(
            "/fotos/api/os/{}/servicos/".format(self.os.pk),
            data='{"nome":"Reforma do Estator"}',
            content_type="application/json",
        )
        self.assertEqual(resposta.status_code, 201)
        segunda = self.client.post(
            "/fotos/api/os/{}/servicos/".format(self.os.pk),
            data='{"nome":"REFORMA DO ESTÁTOR"}',
            content_type="application/json",
        )
        self.assertEqual(segunda.status_code, 409)
        servico = ServicoFotosOS.objects.get()
        self.assertEqual(servico.nome_pasta, "Reforma do Estator")
        self.assertEqual(servico.nome_normalizado, "reforma do estator")
        self.assertTrue(Path(servico.nome_pasta and self.temp.name, "CLIENTE TESTE", "OS-100 - Gerador Teste", "Fotos", servico.nome_pasta).is_dir())

    def test_path_derivado_e_reutiliza_caminho_do_organizador(self):
        pasta, cliente = resolver_caminho_os(self.os)
        self.assertIn("CLIENTE TESTE", pasta)
        self.assertIn("OS-100 - Gerador Teste", pasta)
        self.assertIn(Path(self.temp.name).name.casefold(), Path(pasta).as_posix().casefold())
        self.assertIn(Path(self.temp.name).name.casefold(), Path(cliente).as_posix().casefold())
        registro = OrdemServicoOrganizador.objects.create(ordem_cadastros=self.os)
        pasta_especial = str(Path(self.temp.name) / "caminho-gerenciado" / "ordem")
        cliente_especial = str(Path(self.temp.name) / "caminho-gerenciado")
        with patch.object(OrdemServicoOrganizador, "caminho_pasta", new_callable=PropertyMock, return_value=pasta_especial), patch.object(
            OrdemServicoOrganizador, "caminho_cliente_pasta", new_callable=PropertyMock, return_value=cliente_especial
        ):
            resolvida = resolver_caminho_os(self.os)
        self.assertEqual(resolvida, (str(Path(pasta_especial).resolve()), str(Path(cliente_especial).resolve())))
        self.assertIsNotNone(registro.pk)

    def test_upload_extrai_exif_aplica_orientacao_e_nomeia_com_data(self):
        exif = Image.Exif()
        exif[36867] = "2024:06:15 13:45:10"
        exif[274] = 6
        arquivo = self.imagem(nome="camera.png", exif=exif.tobytes())
        resposta = self.client.post(
            "/fotos/api/os/{}/servicos/".format(self.os.pk),
            data='{"nome":"Inspeção"}',
            content_type="application/json",
        )
        self.assertEqual(resposta.status_code, 201)
        servico_id = resposta.json()["servico"]["id"]
        envio = self.client.post(
            f"/fotos/api/servicos/{servico_id}/upload/",
            {"arquivos[]": [arquivo], "etapa": "antes", "fotografo_key": ""},
        )
        self.assertEqual(envio.status_code, 200, envio.content)
        foto = FotoOS.objects.get()
        self.assertEqual(foto.data_referencia, date(2024, 6, 15))
        self.assertEqual(foto.origem_data, FotoOS.OrigemData.EXIF)
        self.assertEqual(foto.nome_arquivo, "2024-06-15-001.png")
        self.assertEqual((foto.largura_px, foto.altura_px), (40, 80))
        self.assertTrue(Path(foto.caminho_thumb).is_file())
        self.assertEqual(Path(foto.caminho_thumb).suffix, ".webp")

    def test_data_manual_tem_precedencia_e_fallback_upload(self):
        servico = self.criar_servico()
        foto = self.processada(cor=(10, 20, 30))
        manual = date(2025, 3, 4)
        criada, duplicada = adicionar_foto(servico, foto, manual, FotoOS.OrigemData.MANUAL, usuario=self.usuario)
        self.assertFalse(duplicada)
        self.assertEqual(criada.data_referencia, manual)
        self.assertEqual(criada.origem_data, FotoOS.OrigemData.MANUAL)
        fallback = self.processada(cor=(60, 30, 10))
        criada, _ = adicionar_foto(servico, fallback, date(2026, 12, 10), FotoOS.OrigemData.UPLOAD, usuario=self.usuario)
        self.assertEqual(criada.origem_data, FotoOS.OrigemData.UPLOAD)

    def test_sequencial_nao_reutiliza_numero_de_foto_removida(self):
        servico = self.criar_servico()
        primeira = self.adicionar(servico, (1, 2, 3))
        segunda = self.adicionar(servico, (4, 5, 6))
        terceira = self.adicionar(servico, (7, 8, 9))
        self.assertEqual([primeira.sequencial_dia, segunda.sequencial_dia, terceira.sequencial_dia], [1, 2, 3])
        fazer_backup_fotos(servico, [segunda])
        segunda.delete()
        quarta = self.adicionar(servico, (10, 11, 12))
        self.assertEqual(quarta.sequencial_dia, 4)
        self.assertTrue(quarta.nome_arquivo.endswith("-004.png"))

    def test_hash_impede_duplicacao_no_mesmo_servico(self):
        servico = self.criar_servico()
        processada = self.processada()
        foto, repetida = adicionar_foto(servico, processada, date(2026, 12, 10), FotoOS.OrigemData.UPLOAD)
        self.assertIsNotNone(foto)
        segunda, repetida = adicionar_foto(servico, processada, date(2026, 12, 10), FotoOS.OrigemData.UPLOAD)
        self.assertIsNone(segunda)
        self.assertTrue(repetida)
        self.assertEqual(servico.fotos.count(), 1)

    def test_renomear_servico_move_pasta_e_atualiza_caminhos(self):
        servico = self.criar_servico()
        foto = self.adicionar(servico, (30, 20, 10))
        caminho_antigo = foto.caminho_arquivo
        renomear_pasta_servico(servico, "Reparo Elétrico")
        foto.refresh_from_db()
        self.assertFalse(Path(caminho_antigo).exists())
        self.assertTrue(Path(foto.caminho_arquivo).is_file())
        self.assertIn("Reparo Elétrico", foto.caminho_arquivo)
        self.assertTrue(Path(foto.caminho_thumb).is_file())

    def test_backup_exclui_thumb_e_zip_contem_somente_originais(self):
        servico = self.criar_servico()
        foto = self.adicionar(servico, (120, 110, 100))
        spool, nome = zip_servico(servico)
        with zipfile.ZipFile(spool) as arquivo_zip:
            self.assertEqual(arquivo_zip.namelist(), [foto.nome_arquivo])
        spool.close()
        self.assertTrue(nome.endswith(".zip"))
        caminho_thumb = foto.caminho_thumb
        pasta_backup = fazer_backup_fotos(servico, [foto])
        self.assertTrue(Path(pasta_backup, "Fotos", servico.nome_pasta, foto.nome_arquivo).is_file())
        self.assertFalse(Path(caminho_thumb).exists())

    def test_path_traversal_e_bloqueado(self):
        fora = Path(self.temp.name).parent / "fora-do-projeto.jpg"
        with self.assertRaises(ValidationError):
            caminho_contido(fora)

    def test_fotografos_deduplica_usuario_e_funcionario_vinculados(self):
        Funcionario.objects.create(nome="Fotógrafo", cargo="Técnico", usuario_sistema=self.usuario)
        opcoes = listar_fotografos()
        ligadas = [opcao for opcao in opcoes if opcao["usuario_id"] == self.usuario.pk]
        self.assertEqual(len(ligadas), 1)
        self.assertIsNotNone(ligadas[0]["funcionario_id"])
        self.assertTrue(ligadas[0]["key"].startswith("pessoa:"))

    def test_api_rejeita_paginacao_invalida_com_400(self):
        resposta = self.client.get("/fotos/api/os/?page=abc")
        self.assertEqual(resposta.status_code, 400)

    def test_upload_rejeita_arquivo_que_nao_e_imagem(self):
        servico = self.criar_servico()
        arquivo = SimpleUploadedFile("foto.jpg", b"conteudo falso", content_type="image/jpeg")
        resposta = self.client.post(f"/fotos/api/servicos/{servico.pk}/upload/", {"arquivos[]": [arquivo]})
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(FotoOS.objects.count(), 0)
    def test_thumbnail_exige_login_e_original_fica_dispensado_ate_clique(self):
        servico = self.criar_servico()
        foto = self.adicionar(servico, (9, 18, 27))
        url = f"/fotos/arquivo/{foto.pk}/thumb/"
        anonimo = get_user_model().objects
        from django.test import Client as DjangoClient
        resposta_anonima = DjangoClient().get(url)
        self.assertIn(resposta_anonima.status_code, (302, 301))
        resposta = self.client.get(url)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Cache-Control"], "private, max-age=3600")
        self.assertTrue(resposta["ETag"])
        for fechar in resposta._resource_closers:
            fechar()

    def test_lista_fotografos_preserva_funcionario_sem_login_e_usuario_sem_funcionario(self):
        Funcionario.objects.create(nome="Operador sem conta", cargo="Bobinador")
        usuario_isolado = get_user_model().objects.create_user(username="engenheiro", first_name="Engenheiro")
        opcoes = listar_fotografos()
        chaves = {item["key"] for item in opcoes}
        self.assertIn(f"funcionario:{Funcionario.objects.get(nome='Operador sem conta').pk}", chaves)
        self.assertIn(f"usuario:{usuario_isolado.pk}", chaves)

    def test_acoes_em_lote_atualizam_e_movem_foto_com_nome_novo(self):
        origem = self.criar_servico("Inspeção")
        destino = self.criar_servico("Reparo")
        foto = self.adicionar(origem, (35, 45, 55))
        caminho_antigo = foto.caminho_arquivo
        resposta_etapa = self.client.post(
            "/fotos/api/fotos/acao-lote/",
            data='{"foto_ids":[%d],"os_id":%d,"acao":"definir_etapa","etapa":"durante"}' % (foto.pk, self.os.pk),
            content_type="application/json",
        )
        self.assertEqual(resposta_etapa.status_code, 200, resposta_etapa.content)
        foto.refresh_from_db()
        self.assertEqual(foto.etapa, "durante")
        resposta_mover = self.client.post(
            "/fotos/api/fotos/acao-lote/",
            data='{"foto_ids":[%d],"os_id":%d,"acao":"mover_servico","servico_destino_id":%d}' % (foto.pk, self.os.pk, destino.pk),
            content_type="application/json",
        )
        self.assertEqual(resposta_mover.status_code, 200, resposta_mover.content)
        foto.refresh_from_db()
        self.assertEqual(foto.servico_id, destino.pk)
        self.assertNotEqual(foto.caminho_arquivo, caminho_antigo)
        self.assertFalse(Path(caminho_antigo).exists())
        self.assertTrue(Path(foto.caminho_arquivo).is_file())

    def test_galeria_calcula_datas_e_limita_previa_a_cinco(self):
        servico = self.criar_servico("Ensaios")
        for indice in range(6):
            self.adicionar(servico, (indice + 1, indice + 20, indice + 40))
        payload = serializar_galeria_os(self.os)
        bloco = next(item for item in payload["servicos"] if item["id"] == servico.pk)
        self.assertEqual(bloco["total_fotos"], 6)
        self.assertEqual(len(bloco["fotos_preview"]), 5)
        self.assertLessEqual(bloco["primeira_alteracao_em"], bloco["ultima_alteracao_em"])

    def test_exclusao_servico_move_arquivos_para_backup(self):
        servico = self.criar_servico("Montagem")
        foto = self.adicionar(servico, (70, 80, 90))
        caminho_original = Path(foto.caminho_arquivo)
        resposta = self.client.delete(f"/fotos/api/servicos/{servico.pk}/")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertFalse(ServicoFotosOS.objects.filter(pk=servico.pk).exists())
        self.assertTrue(caminho_original.exists() is False)
        backups = list(Path(self.temp.name).glob("**/backups/backup-OS-100-*/Fotos/Montagem/*.png"))
        self.assertEqual(len(backups), 1)

    def test_sincronizacao_indexa_arquivo_copiado_manualmente(self):
        servico = self.criar_servico("Inspeção")
        pasta, _ = garantir_pasta_servico(servico)
        entrada = Path(pasta) / "foto-copiada.png"
        entrada.write_bytes(self.imagem(cor=(90, 80, 70)).read())
        resumo = sincronizar_pasta_servico(servico, self.usuario)
        self.assertEqual(resumo["adicionadas"], 1)
        self.assertFalse(entrada.exists())
        foto = servico.fotos.get()
        self.assertEqual(foto.nome_arquivo, f"{foto.data_referencia:%Y-%m-%d}-001.png")
        self.assertTrue(Path(foto.caminho_thumb).is_file())

    def test_zip_da_os_preserva_subpastas_de_servico_e_valida_ids(self):
        primeiro = self.criar_servico("Inspeção")
        segundo = self.criar_servico("Montagem")
        foto_a = self.adicionar(primeiro, (15, 30, 45))
        foto_b = self.adicionar(segundo, (60, 75, 90))
        spool, nome = zip_os(self.os)
        with zipfile.ZipFile(spool) as arquivo_zip:
            self.assertEqual(set(arquivo_zip.namelist()), {f"Inspeção/{foto_a.nome_arquivo}", f"Montagem/{foto_b.nome_arquivo}"})
        spool.close()
        self.assertTrue(nome.startswith("fotos_OS_OS-100"))
    def test_busca_os_encontra_usina(self):
        usina = Usinas.objects.create(nome="Usina Norte")
        self.os.usinas.add(usina)
        resposta = self.client.get("/fotos/api/os/?q=Norte")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["count"], 1)