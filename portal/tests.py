from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class AutenticacaoSistemaTests(TestCase):
    def setUp(self):
        self.user_comum = User.objects.create_user(
            username="usuario_comum",
            password="User@2026",
            is_staff=False,
            is_superuser=False,
        )

    def test_paginas_html_redirecionam_anonimo_para_login(self):
        rotas_html = [
            "/",
            "/organizador/",
            "/maquinas/",
            "/usinas/",
            "/materiais/",
            "/listagem/",
            "/calculos/",
            "/ensaios/",
            "/orcamento/",
            "/operacao/",
        ]
        for rota in rotas_html:
            resp = self.client.get(rota)
            self.assertEqual(resp.status_code, 302, f"Rota {rota} não redirecionou anônimo.")
            self.assertTrue(
                resp["Location"].startswith("/accounts/login/?next="),
                f"Rota {rota} redirecionou para destino inesperado: {resp['Location']}",
            )

    def test_endpoints_json_retornam_401_para_anonimo(self):
        rotas_json = [
            "/usinas/api/clientes/novo/",
            "/maquinas/api/clientes/novo/",
            "/organizador/buscar-materiais-catalogo/",
            "/organizador/documento/1/editavel/desanexar/",
        ]
        for rota in rotas_json:
            resp = self.client.post(
                rota,
                HTTP_ACCEPT="application/json",
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )
            self.assertEqual(resp.status_code, 401, f"Endpoint {rota} não retornou 401.")
            data = resp.json()
            self.assertIn("error", data)

    def test_rotas_publicas_de_autenticacao_acessiveis_sem_login(self):
        for rota in ("/accounts/login/", "/accounts/password_reset/", "/admin/login/"):
            resp = self.client.get(rota)
            self.assertEqual(resp.status_code, 200, f"Rota pública {rota} falhou.")

    def test_usuario_autenticado_acessa_sistema_e_mantem_restricoes_de_permissao(self):
        self.client.force_login(self.user_comum)

        # Acessa páginas normais
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/organizador/").status_code, 200)
        self.assertEqual(self.client.get("/maquinas/").status_code, 200)
        self.assertEqual(self.client.get("/usinas/").status_code, 200)

        # Permissão existente preservada: usuário não-superuser continua recebendo 403 em admin/configurações
        resp_admin = self.client.get("/admin/")
        self.assertEqual(resp_admin.status_code, 302)
        self.assertIn("/admin/login/", resp_admin["Location"])

    def test_barra_flutuante_exibida_uma_vez_e_respeita_permissoes(self):
        # Não aparece na tela de login para anônimo
        resp_login = self.client.get("/accounts/login/")
        self.assertEqual(resp_login.status_code, 200)
        self.assertNotContains(resp_login, 'id="sg-floating-dock"')

        # Usuário comum autenticado: vê barra, vê placeholder de perfil, NÃO vê link /admin/
        self.client.force_login(self.user_comum)
        for rota in ("/", "/organizador/", "/maquinas/"):
            resp = self.client.get(rota)
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertEqual(html.count('id="sg-floating-dock"'), 1)
            self.assertIn('data-sg-perfil-config="placeholder"', html)
            self.assertNotIn("Painel Admin Django", html)

        # Usuário staff autenticado: vê link do Painel Admin Django
        user_staff = User.objects.create_user(
            username="usuario_staff",
            password="Staff@2026",
            is_staff=True,
        )
        self.client.force_login(user_staff)
        resp_staff = self.client.get("/")
        self.assertEqual(resp_staff.status_code, 200)
        self.assertContains(resp_staff, "Painel Admin Django")
