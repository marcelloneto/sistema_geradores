# Sistema de Geradores

Aplicação web em Django + React voltada para engenharia, manutenção eletromecânica, dimensionamento, orçamentação e gestão documental (GED/BOM) de geradores elétricos e projetos mecânicos.

## Principais Módulos

* **Portal:** painel inicial com indicadores e acesso rápido aos módulos.
* **Usinas & Instalações:** cadastro e consulta de usinas (UHE, PCH, CGH, UTE), plantas fabris (`IND`), códigos CEG (ANEEL) e unidades geradoras.
* **Máquinas:** prontuário técnico de geradores (estator, geometria de ranhuras, periféricos, construtivos e materiais Roebel).
* **Materiais:** catálogo técnico unificado de matérias-primas elétricas e mecânicas (condutores, isolações, fitas, resinas/vernizes, termorretráteis, sensores, chapas, barras chatas, cantoneiras, tubos/perfis, fixadores e transmissão), com múltiplos preços/cotações por fornecedor (`PrecoFornecedorMaterial`), criação rápida (`+`) de ligas/bitolas/normas/opções, sugestão automática de códigos e modal de configurações técnicas (edição restrita a superusuários).
* **Cálculos:** motor de cálculo de condutores, isolamento, pintura e consolidado (integrado a máquinas e orçamentos).
* **Orçamentos:** elaboração e controle de propostas de barras Roebel e bobinas multiespiras com precificação automática a partir da cotação vigente de cada material.
* **Ensaios:** registro de ensaios elétricos/mecânicos (Hipot, Surge Test, Bump Test, Loop Test) e laudos em PDF.
* **Organizador (GED & BOM):** controle documental por Ordem de Serviço (Modelos 1 e 2), disciplina por documento, revisões, sincronização de pastas físicas, integração SolidWorks (3D/2D), extração de Lista de Materiais (LM) de PDFs via IA e explosão recursiva multinível de submontagens (BOM).
* **Operação & Listagem:** abertura de Ordens de Serviço e consulta ao histórico de projetos.

## Tecnologias

* **Back-end:** Python 3.14, Django 6.0, PostgreSQL (`psycopg 3`) / SQLite
* **Front-end:** React 19, TypeScript, Vite, Tailwind CSS + Bootstrap 5 (templates híbridos)
* **IA (Extração de LM):** Google Gemini API (`GEMINI_API_KEY`)
* **Infraestrutura:** Docker & Gunicorn

## Como Executar Localmente

1. **Crie e ative o ambiente virtual:**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Linux/macOS
   source .venv/bin/activate
   ```

2. **Instale as dependências Python:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Instale e compile o frontend React (Vite):**
   ```bash
   cd frontend
   npm install
   npm run build
   cd ..
   ```

4. **Configure as variáveis de ambiente:**
   Copie o arquivo `.env.example` para `.env` e ajuste os valores conforme o seu ambiente:
   ```bash
   cp .env.example .env
   ```

5. **Aplique as migrações e crie um superusuário (opcional):**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Inicie o servidor de desenvolvimento:**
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
| `GEMINI_API_KEY` | Chave da API Gemini utilizada na extração automática de Listas de Materiais (PDF). |

## Comandos Úteis

* **Validar TypeScript e gerar build de produção do frontend:**
  ```bash
  npm --prefix frontend run typecheck
  npm --prefix frontend run build
  ```

* **Importar usinas do CSV oficial do SIGA/ANEEL:**
  ```bash
  python manage.py importar_siga_aneel caminho/para/siga-empreendimentos-geracao.csv
  ```

* **Executar com Docker:**
  ```bash
  docker build -t sistema-geradores .
  docker run --env-file .env -p 8000:8000 sistema-geradores
  ```
