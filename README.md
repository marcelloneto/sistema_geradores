# Sistema de Geradores

Aplicação web em Django voltada para engenharia, manutenção eletromecânica, dimensionamento e orçamentação de geradores elétricos (barras Roebel e bobinas multiespiras).

## Principais Módulos

* **Portal:** painel inicial com indicadores e acesso rápido aos módulos.
* **Usinas:** cadastro e consulta de usinas (UHE, PCH, CGH, UTE), códigos CEG (ANEEL) e unidades geradoras.
* **Máquinas:** prontuário técnico de geradores (estator, geometria de ranhuras, periféricos, construtivos e materiais Roebel).
* **Materiais:** catálogo técnico de matérias-primas (condutores, isolações, fitas, resinas/vernizes, termorretráteis, sensores, etc.).
* **Cálculos:** motor de cálculo de condutores, isolamento, pintura e consolidado (integrado a máquinas e orçamentos).
* **Orçamentos:** elaboração e controle de propostas de barras Roebel e bobinas multiespiras.
* **Ensaios:** registro de ensaios elétricos/mecânicos (Hipot, Surge Test, Bump Test, Loop Test) e laudos em PDF.
* **Organizador (GED):** controle documental por Ordem de Serviço, revisões e estrutura de pastas.
* **Operação & Listagem:** abertura de Ordens de Serviço e consulta ao histórico de projetos.

## Tecnologias

* Python 3.14
* Django 6.0
* SQLite (desenvolvimento) / PostgreSQL (`psycopg 3`)
* Docker & Gunicorn

## Como Executar Localmente

1. **Crie e ative o ambiente virtual:**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Linux/macOS
   source .venv/bin/activate
   ```

2. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure as variáveis de ambiente:**
   Copie o arquivo `.env.example` para `.env` e ajuste os valores conforme o seu ambiente:
   ```bash
   cp .env.example .env
   ```

4. **Aplique as migrações e crie um superusuário (opcional):**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. **Inicie o servidor de desenvolvimento:**
   ```bash
   python manage.py runserver
   ```
   Acesse em `http://127.0.0.1:8000/`.

## Variáveis de Ambiente

Todas as variáveis estão documentadas em `.env.example`. As principais são:

| Variável | Descrição |
| :--- | :--- |
| `SECRET_KEY` | Chave secreta do Django. |
| `DEBUG` | `True` em desenvolvimento local, `False` em produção. |
| `ALLOWED_HOSTS` | Domínios/IPs permitidos separados por vírgula. |
| `CSRF_TRUSTED_ORIGINS` | Origens HTTPS confiáveis separadas por vírgula. |
| `CSRF_COOKIE_SECURE` / `SESSION_COOKIE_SECURE` | `False` em HTTP local, `True` em produção com HTTPS. |
| `USE_POSTGRES` | `True` para PostgreSQL (`DB_*`) ou `False` para SQLite. |
| `CAMINHO_BASE_PROJETOS` | Pasta raiz usada pelo módulo `organizador` (padrão: `<BASE_DIR>/projetos`). |

## Comandos Úteis

* **Importar usinas do CSV oficial do SIGA/ANEEL:**
  ```bash
  python manage.py importar_siga_aneel caminho/para/siga-empreendimentos-geracao.csv
  ```

* **Executar com Docker:**
  ```bash
  docker build -t sistema-geradores .
  docker run --env-file .env -p 8000:8000 sistema-geradores
  ```
