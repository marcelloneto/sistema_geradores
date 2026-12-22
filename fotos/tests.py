from __future__ import annotations

import io
import os
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import PropertyMock, patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from cadastros.models import Cliente, OrdemServico, PerfilUsuario, Usinas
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
        PerfilUsuario.objects.create(usuario=self.usuario, nivel_acesso=PerfilUsuario.NivelAcesso.GESTAO)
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

    def test_permissoes_leitura_e_operacao(self):
        servico = self.criar_servico("Reforma")
        foto = self.adicionar(servico, (12, 24, 36))

        user_leitura = get_user_model().objects.create_user(username="leitor", password="teste")
        PerfilUsuario.objects.create(usuario=user_leitura, nivel_acesso=PerfilUsuario.NivelAcesso.LEITURA)
        self.client.force_login(user_leitura)

        galeria = self.client.get(f"/fotos/api/os/{self.os.pk}/galeria/")
        self.assertEqual(galeria.status_code, 200)
        self.assertFalse(galeria.json()["permissoes"]["criar_servico"])
        self.assertFalse(galeria.json()["permissoes"]["enviar_midia"])
        self.assertFalse(galeria.json()["permissoes"]["excluir_midia"])

        self.assertEqual(
            self.client.post(f"/fotos/api/os/{self.os.pk}/servicos/", data='{"nome":"Outro"}', content_type="application/json").status_code,
            403,
        )
        self.assertEqual(
            self.client.post(f"/fotos/api/servicos/{servico.pk}/upload/", {"arquivos[]": [self.imagem()]}).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(f"/fotos/api/fotos/{foto.pk}/", data='{"legenda":"x"}', content_type="application/json").status_code,
            403,
        )
        self.assertEqual(self.client.delete(f"/fotos/api/servicos/{servico.pk}/").status_code, 403)

        user_operacao = get_user_model().objects.create_user(username="operador", password="teste")
        PerfilUsuario.objects.create(usuario=user_operacao, nivel_acesso=PerfilUsuario.NivelAcesso.OPERACAO)
        self.client.force_login(user_operacao)

        self.assertEqual(
            self.client.patch(f"/fotos/api/fotos/{foto.pk}/", data='{"legenda":"ok"}', content_type="application/json").status_code,
            200,
        )
        self.assertEqual(self.client.delete(f"/fotos/api/servicos/{servico.pk}/").status_code, 403)
        self.assertEqual(
            self.client.post(
                "/fotos/api/fotos/acao-lote/",
                data='{"foto_ids":[%d],"os_id":%d,"acao":"excluir"}' % (foto.pk, self.os.pk),
                content_type="application/json",
            ).status_code,
            403,
        )

    def test_sincronizacao_ignora_arquivos_ja_cadastrados_sem_reprocessar(self):
        servico = self.criar_servico("Inspeção")
        self.adicionar(servico, (25, 50, 75))
        with patch("fotos.services.midia_service.processar_midia_caminho") as mock_proc:
            resumo = sincronizar_pasta_servico(servico, self.usuario)
        mock_proc.assert_not_called()
        self.assertEqual(resumo["adicionadas"], 0)
        self.assertEqual(resumo["ignoradas_cadastradas"], 1)

    def test_definir_fotografo_em_lote_atualiza_atualizado_em(self):
        servico = self.criar_servico("Bobinas")
        foto = self.adicionar(servico, (11, 22, 33))
        antigo = timezone.now() - timedelta(hours=2)
        FotoOS.objects.filter(pk=foto.pk).update(atualizado_em=antigo)
        func = Funcionario.objects.create(nome="Técnico Campo", cargo="Bobinador")
        resp = self.client.post(
            "/fotos/api/fotos/acao-lote/",
            data='{"foto_ids":[%d],"os_id":%d,"acao":"definir_fotografo","fotografo_key":"funcionario:%d"}'
            % (foto.pk, self.os.pk, func.pk),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        foto.refresh_from_db()
        self.assertEqual(foto.fotografo_nome, "Técnico Campo")
        self.assertGreater(foto.atualizado_em, antigo)

    def test_miniatura_mantem_proporcao_sem_barras_brancas(self):
        processada = self.processada(cor=(10, 120, 200))
        with Image.open(io.BytesIO(processada.conteudo_thumb)) as thumb:
            self.assertEqual(thumb.size, (80, 40))

    def test_zip_usa_stored_para_imagens_e_rejeita_vazio(self):
        vazio = self.criar_servico("Vazio")
        with self.assertRaises(ValidationError):
            zip_servico(vazio)
        with self.assertRaises(ValidationError):
            zip_os(self.os)

        foto = self.adicionar(vazio, (40, 50, 60))
        spool, _ = zip_servico(vazio)
        with zipfile.ZipFile(spool) as arquivo_zip:
            info = arquivo_zip.getinfo(foto.nome_arquivo)
            self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
        spool.close()

    def test_colisao_nome_arquivo_em_integrity_error_tenta_proximo_sequencial(self):
        servico = self.criar_servico("Concorrencia")
        processada = self.processada(cor=(77, 88, 99))
        save_original = FotoOS.save
        chamadas = {"n": 0}

        def save_com_colisao(instancia, *args, **kwargs):
            chamadas["n"] += 1
            if chamadas["n"] == 1:
                raise IntegrityError("UNIQUE constraint failed: fotos_fotoos.servico_id, fotos_fotoos.nome_arquivo")
            return save_original(instancia, *args, **kwargs)

        with patch.object(FotoOS, "save", save_com_colisao):
            criada, duplicada = adicionar_foto(servico, processada, date(2026, 12, 11), FotoOS.OrigemData.MANUAL)
        self.assertFalse(duplicada)
        self.assertIsNotNone(criada)
        self.assertEqual(criada.sequencial_dia, 2)
        self.assertTrue(Path(criada.caminho_arquivo).is_file())

    def test_relatorio_pdf_rascunho_gera_pdf_e_filtra_destaques(self):
        vazio_resp = self.client.get(f"/fotos/os/{self.os.pk}/relatorio-pdf/")
        self.assertEqual(vazio_resp.status_code, 400)

        servico = self.criar_servico("Inspeção Final")
        foto1 = self.adicionar(servico, (100, 40, 40))
        foto2 = self.adicionar(servico, (40, 100, 40))
        foto2.destaque_relatorio = True
        foto2.legenda = "Detalhe da bobina"
        foto2.save(update_fields=["destaque_relatorio", "legenda"])

        resp_todas = self.client.get(f"/fotos/os/{self.os.pk}/relatorio-pdf/")
        self.assertEqual(resp_todas.status_code, 200)
        self.assertEqual(resp_todas["Content-Type"], "application/pdf")
        conteudo_pdf = b"".join(resp_todas.streaming_content)
        self.assertTrue(conteudo_pdf.startswith(b"%PDF"))

        resp_destaques = self.client.get(f"/fotos/os/{self.os.pk}/relatorio-pdf/?apenas_destaques=1")
        self.assertEqual(resp_destaques.status_code, 200)
        conteudo_dest = b"".join(resp_destaques.streaming_content)
        self.assertTrue(conteudo_dest.startswith(b"%PDF"))
        self.assertIsNotNone(foto1.pk)


class EdicaoImagemTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        override = override_settings(CAMINHO_BASE_PROJETOS=self.temp.name)
        override.enable()
        self.addCleanup(override.disable)
        self.usuario = get_user_model().objects.create_user(username="editor_gestao", password="teste")
        PerfilUsuario.objects.create(usuario=self.usuario, nivel_acesso=PerfilUsuario.NivelAcesso.GESTAO)
        self.cliente = Cliente.objects.create(nome="Cliente Edicao")
        self.os = OrdemServico.objects.create(numero="OS-200", nome="Gerador Edicao", cliente=self.cliente)
        self.servico = criar_servico(self.os, "Inspeção Bobinas", criado_por=self.usuario)
        self.client.force_login(self.usuario)

    def _imagem_quadrantes(self, largura=80, altura=40, formato="PNG", modo="RGB", exif=None):
        img = Image.new(modo, (largura, altura))
        px = img.load()
        meio_x = largura // 2
        meio_y = altura // 2
        for y in range(altura):
            for x in range(largura):
                if modo == "RGBA":
                    if x < meio_x and y < meio_y:
                        px[x, y] = (255, 0, 0, 255)  # topo-esq vermelho opaco
                    elif x >= meio_x and y < meio_y:
                        px[x, y] = (0, 255, 0, 128)  # topo-dir verde semitransparente
                    elif x < meio_x and y >= meio_y:
                        px[x, y] = (0, 0, 255, 255)  # base-esq azul
                    else:
                        px[x, y] = (255, 255, 0, 0)  # base-dir transparente
                else:
                    if x < meio_x and y < meio_y:
                        px[x, y] = (255, 0, 0)  # topo-esq vermelho
                    elif x >= meio_x and y < meio_y:
                        px[x, y] = (0, 255, 0)  # topo-dir verde
                    elif x < meio_x and y >= meio_y:
                        px[x, y] = (0, 0, 255)  # base-esq azul
                    else:
                        px[x, y] = (255, 255, 0)  # base-dir amarelo
        buf = io.BytesIO()
        kwargs = {"format": formato}
        if exif is not None:
            kwargs["exif"] = exif
        if formato == "WEBP":
            kwargs["lossless"] = True
        img.save(buf, **kwargs)
        return buf.getvalue()

    def _criar_foto(self, conteudo: bytes, nome: str = "teste.png", **extras) -> FotoOS:
        upload = SimpleUploadedFile(nome, conteudo)
        processada = processar_imagem(upload, nome)
        foto, duplicada = adicionar_foto(
            self.servico,
            processada,
            extras.get("data_ref", date(2026, 12, 15)),
            extras.get("origem_data", FotoOS.OrigemData.MANUAL),
            usuario=extras.get("usuario", self.usuario),
            fotografo=extras.get("fotografo"),
            legenda=extras.get("legenda", "Legenda original"),
            etapa=extras.get("etapa", "antes"),
            destaque=extras.get("destaque", True),
        )
        self.assertFalse(duplicada)
        assert foto is not None
        return foto

    def _url_edicao(self, foto_id: int) -> str:
        return f"/fotos/api/fotos/{foto_id}/edicao-imagem/"

    def test_recorte_com_exif_rotacionado_preserva_origem_e_herda_metadados(self):
        # Imagem 40x80 com Orientation=6 (90° horário) -> orientada fica 80x40
        exif = Image.Exif()
        exif[274] = 6
        exif[36867] = "2026:11:20 14:30:00"
        conteudo_jpeg = self._imagem_quadrantes(largura=40, altura=80, formato="JPEG", exif=exif.tobytes())
        func = Funcionario.objects.create(nome="Carlos Inspetor", cargo="Inspetor", ativo=True)
        from fotos.services.fotografos_service import FotografoResolvido

        foto = self._criar_foto(
            conteudo_jpeg,
            nome="exif.jpg",
            fotografo=FotografoResolvido(None, func, func.nome),
            legenda="Bobina superior",
            etapa="durante",
            destaque=True,
        )
        bytes_origem_antes = Path(foto.caminho_arquivo).read_bytes()
        hash_origem_antes = foto.hash_sha256

        # Outro usuário (com permissão enviar_midia) cria a cópia
        outro = get_user_model().objects.create_user(username="operador_copia", password="teste")
        PerfilUsuario.objects.create(usuario=outro, nivel_acesso=PerfilUsuario.NivelAcesso.OPERACAO)
        self.client.force_login(outro)

        previa = self.client.get(self._url_edicao(foto.pk))
        self.assertEqual(previa.status_code, 200)
        self.assertEqual(previa["Content-Type"], "image/png")
        self.assertEqual(previa["Cache-Control"], "private, no-store")
        self.assertEqual(previa["X-Foto-Largura"], "80")
        self.assertEqual(previa["X-Foto-Altura"], "40")
        versao = previa["X-Foto-Versao"]
        self.assertTrue(versao)

        # Recorta quadrante superior esquerdo da imagem já orientada (40x20)
        payload = {
            "operacao": "recortar",
            "destino": "nova",
            "versao": versao,
            "retangulo": {"x": 0, "y": 0, "largura": 40, "altura": 20},
        }
        resp = self.client.post(self._url_edicao(foto.pk), data=payload, content_type="application/json")
        self.assertEqual(resp.status_code, 201, resp.content)
        dados = resp.json()
        self.assertEqual(dados["destino"], "nova")
        nova = FotoOS.objects.get(pk=dados["foto"]["id"])
        self.assertNotEqual(nova.pk, foto.pk)
        self.assertEqual((nova.largura_px, nova.altura_px), (40, 20))
        self.assertEqual(nova.data_referencia, foto.data_referencia)
        self.assertEqual(nova.origem_data, foto.origem_data)
        self.assertEqual(nova.data_captura_exif, foto.data_captura_exif)
        self.assertEqual(nova.fotografo_funcionario_id, func.pk)
        self.assertEqual(nova.fotografo_nome, func.nome)
        self.assertEqual(nova.etapa, "durante")
        self.assertEqual(nova.legenda, "Bobina superior")
        self.assertEqual(nova.enviado_por_id, outro.pk)
        self.assertFalse(nova.destaque_relatorio)
        self.assertIn(f"?v={nova.hash_sha256}", dados["foto"]["original_url"])
        self.assertIn(f"?v={nova.hash_sha256}", dados["foto"]["thumb_url"])

        # Origem intocada
        foto.refresh_from_db()
        self.assertEqual(foto.hash_sha256, hash_origem_antes)
        self.assertEqual(Path(foto.caminho_arquivo).read_bytes(), bytes_origem_antes)

        # Reenvio idêntico retorna 409 duplicada sem criar segunda cópia
        duplicado = self.client.post(self._url_edicao(foto.pk), data=payload, content_type="application/json")
        self.assertEqual(duplicado.status_code, 409)
        self.assertEqual(duplicado.json()["codigo"], "duplicada")
        self.assertEqual(self.servico.fotos.count(), 2)

    def test_rotacao_substituir_arquivo_gera_backup_atualiza_pixels_e_versiona_url(self):
        conteudo = self._imagem_quadrantes(largura=80, altura=40, formato="PNG")
        foto = self._criar_foto(conteudo, nome="assimetrica.png")
        caminho_original = Path(foto.caminho_arquivo)
        bytes_antes = caminho_original.read_bytes()
        hash_antes = foto.hash_sha256

        # 90° à direita (horário): topo-esq vermelho (255,0,0) vai para topo-dir (30, 5)
        versao = self.client.get(self._url_edicao(foto.pk))["X-Foto-Versao"]
        resp90 = self.client.post(
            self._url_edicao(foto.pk),
            data={"operacao": "girar", "destino": "arquivo", "versao": versao, "graus": 90},
            content_type="application/json",
        )
        self.assertEqual(resp90.status_code, 200, resp90.content)
        foto.refresh_from_db()
        self.assertEqual((foto.largura_px, foto.altura_px), (40, 80))
        self.assertNotEqual(foto.hash_sha256, hash_antes)
        self.assertEqual(self.servico.fotos.count(), 1)
        self.assertIn(f"?v={foto.hash_sha256}", resp90.json()["foto"]["original_url"])

        with Image.open(foto.caminho_arquivo) as rot90:
            self.assertEqual(rot90.size, (40, 80))
            self.assertEqual(rot90.getpixel((35, 5)), (255, 0, 0))  # antigo topo-esq -> topo-dir
            self.assertEqual(rot90.getpixel((5, 5)), (0, 0, 255))  # antigo base-esq -> topo-esq

        # Backup criado com os bytes originais anteriores e fora da pasta ativa
        backups = list(Path(self.temp.name).rglob(f"foto-{foto.pk}-{foto.nome_arquivo}"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), bytes_antes)
        self.assertIn("EdicaoImagem", backups[0].parts)

        # Sincronização da pasta não importa temporários nem o backup
        resumo_sync = sincronizar_pasta_servico(self.servico, self.usuario)
        self.assertEqual(resumo_sync["adicionadas"], 0)

        # Download preservando ?v=<hash>&download=1
        dl = self.client.get(f"{resp90.json()['foto']['original_url']}&download=1")
        self.assertEqual(dl.status_code, 200)
        self.assertIn("attachment", dl["Content-Disposition"])
        dl.close()

        # 270° (90° à esquerda) traz de volta para 80x40 com vermelho no topo-esq
        versao2 = self.client.get(self._url_edicao(foto.pk))["X-Foto-Versao"]
        resp270 = self.client.post(
            self._url_edicao(foto.pk),
            data={"operacao": "girar", "destino": "nova", "versao": versao2, "graus": 270},
            content_type="application/json",
        )
        self.assertEqual(resp270.status_code, 201, resp270.content)
        copia = FotoOS.objects.get(pk=resp270.json()["foto"]["id"])
        with Image.open(copia.caminho_arquivo) as volta:
            self.assertEqual(volta.size, (80, 40))
            self.assertEqual(volta.getpixel((5, 5)), (255, 0, 0))

    def test_formatos_alfa_bmp_tiff_video_multipagina_e_corrompida(self):
        # PNG com transparência preserva canal alfa
        png_alfa = self._imagem_quadrantes(largura=60, altura=40, formato="PNG", modo="RGBA")
        foto_png = self._criar_foto(png_alfa, nome="alfa.png")
        v_png = self.client.get(self._url_edicao(foto_png.pk))["X-Foto-Versao"]
        r_png = self.client.post(
            self._url_edicao(foto_png.pk),
            data={"operacao": "girar", "destino": "arquivo", "versao": v_png, "graus": 180},
            content_type="application/json",
        )
        self.assertEqual(r_png.status_code, 200)
        with Image.open(foto_png.caminho_arquivo) as img_out:
            self.assertEqual(img_out.mode, "RGBA")
            self.assertEqual(img_out.getpixel((5, 5))[3], 0)  # antigo base-dir transparente -> topo-esq

        # BMP estático funciona via prévia PNG
        bmp = self._imagem_quadrantes(largura=40, altura=20, formato="BMP")
        foto_bmp = self._criar_foto(bmp, nome="foto.bmp")
        previa_bmp = self.client.get(self._url_edicao(foto_bmp.pk))
        self.assertEqual(previa_bmp.status_code, 200)
        self.assertEqual(previa_bmp["Content-Type"], "image/png")
        r_bmp = self.client.post(
            self._url_edicao(foto_bmp.pk),
            data={"operacao": "girar", "destino": "arquivo", "versao": previa_bmp["X-Foto-Versao"], "graus": 90},
            content_type="application/json",
        )
        self.assertEqual(r_bmp.status_code, 200)
        foto_bmp.refresh_from_db()
        self.assertEqual((foto_bmp.largura_px, foto_bmp.altura_px), (20, 40))

        # TIFF multipágina é rejeitado na edição mas continua baixável
        buf_tiff = io.BytesIO()
        p1 = Image.new("RGB", (30, 20), (10, 20, 30))
        p2 = Image.new("RGB", (30, 20), (40, 50, 60))
        p1.save(buf_tiff, format="TIFF", save_all=True, append_images=[p2])
        foto_tiff = self._criar_foto(buf_tiff.getvalue(), nome="multi.tiff")
        r_tiff = self.client.get(self._url_edicao(foto_tiff.pk))
        self.assertEqual(r_tiff.status_code, 400)
        dl_tiff = self.client.get(f"/fotos/arquivo/{foto_tiff.pk}/original/?download=1")
        self.assertEqual(dl_tiff.status_code, 200)
        dl_tiff.close()

        # Vídeo MP4 é rejeitado na edição
        pasta, _ = garantir_pasta_servico(self.servico)
        caminho_vid = Path(pasta) / "2026-12-15-900.mp4"
        caminho_vid.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isom")
        video = FotoOS.objects.create(
            servico=self.servico,
            nome_arquivo="2026-12-15-900.mp4",
            nome_original="clip.mp4",
            tipo_midia="video",
            caminho_arquivo=str(caminho_vid),
            hash_sha256="abc123video",
            data_referencia=date(2026, 12, 15),
            sequencial_dia=900,
        )
        self.assertEqual(self.client.get(self._url_edicao(video.pk)).status_code, 400)

        # Imagem corrompida no disco retorna 400
        foto_corr = self._criar_foto(self._imagem_quadrantes(20, 20, "PNG"), nome="corrompida.png")
        Path(foto_corr.caminho_arquivo).write_bytes(b"nao-e-uma-imagem")
        self.assertEqual(self.client.get(self._url_edicao(foto_corr.pk)).status_code, 400)

    def test_permissoes_contrato_e_conflito_versao(self):
        from django.contrib.auth.models import Permission

        foto = self._criar_foto(self._imagem_quadrantes(60, 40, "PNG"), nome="perm.png")
        # Também valida registro legado sem hash no banco
        foto.hash_sha256 = ""
        foto.save(update_fields=["hash_sha256"])

        # Usuário leitura: 403 em GET e POST
        leitor = get_user_model().objects.create_user(username="leitor_ed", password="teste")
        PerfilUsuario.objects.create(usuario=leitor, nivel_acesso=PerfilUsuario.NivelAcesso.LEITURA)
        self.client.force_login(leitor)
        self.assertEqual(self.client.get(self._url_edicao(foto.pk)).status_code, 403)
        self.assertEqual(
            self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "arquivo", "versao": "x", "graus": 90},
                content_type="application/json",
            ).status_code,
            403,
        )

        # Usuário somente editar_midia (change_fotoos): pode arquivo, não pode nova
        so_editar = get_user_model().objects.create_user(username="so_editar", password="teste")
        so_editar.user_permissions.add(Permission.objects.get(codename="change_fotoos"))
        self.client.force_login(so_editar)
        previa_ed = self.client.get(self._url_edicao(foto.pk))
        self.assertEqual(previa_ed.status_code, 200)
        versao = previa_ed["X-Foto-Versao"]
        self.assertEqual(
            self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "nova", "versao": versao, "graus": 90},
                content_type="application/json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "arquivo", "versao": versao, "graus": 90},
                content_type="application/json",
            ).status_code,
            200,
        )

        # Versão antiga agora gera 409 imagem_alterada
        conflito = self.client.post(
            self._url_edicao(foto.pk),
            data={"operacao": "girar", "destino": "arquivo", "versao": versao, "graus": 90},
            content_type="application/json",
        )
        self.assertEqual(conflito.status_code, 409)
        self.assertEqual(conflito.json()["codigo"], "imagem_alterada")

        # Usuário somente enviar_midia (add_fotoos): pode nova, não pode arquivo
        so_enviar = get_user_model().objects.create_user(username="so_enviar", password="teste")
        so_enviar.user_permissions.add(Permission.objects.get(codename="add_fotoos"))
        self.client.force_login(so_enviar)
        v_env = self.client.get(self._url_edicao(foto.pk))["X-Foto-Versao"]
        self.assertEqual(
            self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "arquivo", "versao": v_env, "graus": 90},
                content_type="application/json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                self._url_edicao(foto.pk),
                data={
                    "operacao": "recortar",
                    "destino": "nova",
                    "versao": v_env,
                    "retangulo": {"x": 0, "y": 0, "largura": 20, "altura": 20},
                },
                content_type="application/json",
            ).status_code,
            201,
        )

        # Contrato inválido (bool, graus 0, recorte igual foto inteira, recorte no arquivo, fora dos limites)
        self.client.force_login(self.usuario)
        v_ok = self.client.get(self._url_edicao(foto.pk))["X-Foto-Versao"]
        invalidos = [
            {"operacao": "girar", "destino": "arquivo", "versao": v_ok, "graus": True},
            {"operacao": "girar", "destino": "arquivo", "versao": v_ok, "graus": 0},
            {"operacao": "recortar", "destino": "arquivo", "versao": v_ok, "retangulo": {"x": 0, "y": 0, "largura": 10, "altura": 10}},
            {"operacao": "recortar", "destino": "nova", "versao": v_ok, "retangulo": {"x": 0, "y": 0, "largura": 40, "altura": 60}},
            {"operacao": "recortar", "destino": "nova", "versao": v_ok, "retangulo": {"x": 35, "y": 0, "largura": 10, "altura": 10}},
            {"operacao": "recortar", "destino": "nova", "versao": v_ok, "retangulo": {"x": False, "y": 0, "largura": 10, "altura": 10}},
        ]
        for body in invalidos:
            with self.subTest(body=body):
                r = self.client.post(self._url_edicao(foto.pk), data=body, content_type="application/json")
                self.assertEqual(r.status_code, 400)

    def test_falhas_backup_thumb_e_db_restauram_arquivos_e_retornam_erro_limpo(self):
        foto = self._criar_foto(self._imagem_quadrantes(60, 40, "PNG"), nome="rollback.png")
        bytes_orig = Path(foto.caminho_arquivo).read_bytes()
        bytes_thumb = Path(foto.caminho_thumb).read_bytes()
        hash_orig = foto.hash_sha256
        versao = self.client.get(self._url_edicao(foto.pk))["X-Foto-Versao"]

        # 1) Falha transitória (PermissionError) no backup -> 503 sem expor caminho e sem alterar arquivo
        with patch("fotos.services.storage_service.copiar_para_backup_edicao", side_effect=PermissionError("locked")):
            r_bkp = self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "arquivo", "versao": versao, "graus": 90},
                content_type="application/json",
            )
        self.assertEqual(r_bkp.status_code, 503)
        self.assertEqual(r_bkp.json()["codigo"], "armazenamento_indisponivel")
        self.assertNotIn(self.temp.name, r_bkp.json()["erro"])
        self.assertEqual(Path(foto.caminho_arquivo).read_bytes(), bytes_orig)

        # 2) Falha ao salvar no banco após trocar arquivos -> restaura original e miniatura anteriores
        with patch.object(FotoOS, "save", side_effect=OSError("falha db")):
            r_db = self.client.post(
                self._url_edicao(foto.pk),
                data={"operacao": "girar", "destino": "arquivo", "versao": versao, "graus": 90},
                content_type="application/json",
            )
        self.assertIn(r_db.status_code, (500, 503))
        foto.refresh_from_db()
        self.assertEqual(foto.hash_sha256, hash_orig)
        self.assertEqual(Path(foto.caminho_arquivo).read_bytes(), bytes_orig)
        self.assertEqual(Path(foto.caminho_thumb).read_bytes(), bytes_thumb)

        # Nenhum arquivo temporário .edit-* órfão na pasta do serviço ou .thumbs
        pasta_serv = Path(foto.caminho_arquivo).parent
        orfaos = [p for p in pasta_serv.rglob(".edit-*")]
        self.assertEqual(orfaos, [])

    def test_bloqueio_edicao_nao_faz_outer_join_compativel_com_postgresql(self):
        from django.db import connection, transaction
        from django.test.utils import CaptureQueriesContext
        from fotos.services.edicao_imagem_service import _bloquear_servico_e_foto

        foto = self._criar_foto(self._imagem_quadrantes(40, 30, "PNG"), nome="lock_pg.png")
        with CaptureQueriesContext(connection) as ctx:
            with transaction.atomic():
                servico_lock, foto_lock = _bloquear_servico_e_foto(foto.pk)
        self.assertEqual(servico_lock.pk, self.servico.pk)
        self.assertEqual(foto_lock.pk, foto.pk)
        for query in ctx.captured_queries:
            self.assertNotIn("JOIN", query["sql"].upper(), f"select_for_update não deve usar JOIN: {query['sql']}")
