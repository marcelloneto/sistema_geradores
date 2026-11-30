import json
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import errors, types

BASE_DIR = Path(__file__).resolve().parents[2]
PASTA_EXEMPLOS = Path(__file__).resolve().parents[1] / "exemplos"
load_dotenv(BASE_DIR / ".env")


class DadosBrutosTransposicao(BaseModel):
    L: Optional[float] = Field(
        None,
        description=(
            "Comprimento total da região de transposição indicado na cota superior central "
            "(normalmente após o sinal de '=' junto à indicação dos espaços de transposição)."
        ),
    )
    ponta_esquerda: Optional[float] = Field(
        None,
        description=(
            "Valor numérico da cota superior à esquerda da região de transposição "
            "(trecho entre a extremidade esquerda e o início da transposição)."
        ),
    )
    ponta_direita: Optional[float] = Field(
        None,
        description=(
            "Valor numérico da cota superior à direita da região de transposição "
            "(trecho entre o fim da transposição e a extremidade direita)."
        ),
    )
    raspagem_esquerda: Optional[float] = Field(
        None,
        description=(
            "Valor da raspagem do isolamento na extremidade esquerda, se indicado explicitamente. "
            "Se houver apenas uma cota geral de raspagem do isolamento para a peça, preencha aqui também."
        ),
    )
    raspagem_direita: Optional[float] = Field(
        None,
        description=(
            "Valor da raspagem do isolamento na extremidade direita (geralmente indicado na cota "
            "de 'RASPAGEM DO ISOLAMENTO' à direita, ou cota equivalente da extremidade)."
        ),
    )
    condutor_nu_largura_mm: Optional[float] = Field(
        None,
        description="Primeira dimensão (em mm) informada em 'DIMENSÃO DO CONDUTOR NU' nas notas.",
    )
    condutor_nu_espessura_mm: Optional[float] = Field(
        None,
        description="Segunda dimensão (em mm) informada em 'DIMENSÃO DO CONDUTOR NU' nas notas.",
    )
    condutor_isolado_largura_mm: Optional[float] = Field(
        None,
        description="Primeira dimensão (em mm) informada em 'DIMENSÃO DO CONDUTOR ISOLADO' nas notas.",
    )
    condutor_isolado_espessura_mm: Optional[float] = Field(
        None,
        description="Segunda dimensão (em mm) informada em 'DIMENSÃO DO CONDUTOR ISOLADO' nas notas.",
    )
    numero_condutores: Optional[int] = Field(
        None,
        description="Quantidade inteira informada em 'NÚMERO DE CONDUTORES' nas notas.",
    )


def _detectar_mime_type(caminho: Path) -> str:
    ext = caminho.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


def extrair_dados_roebel(caminho_imagem: str | Path) -> dict:
    caminho = Path(caminho_imagem)
    if not caminho.exists():
        raise FileNotFoundError(f"Imagem não encontrada: {caminho}")

    mime_type = _detectar_mime_type(caminho)
    image_bytes = caminho.read_bytes()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Variável de ambiente GEMINI_API_KEY não configurada.")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )

    prompt = (
        "Você está analisando um desenho técnico de barra Roebel / transposição com layout padronizado "
        "(cotas superiores de ponta esquerda, região de transposição e ponta direita, cota de raspagem "
        "do isolamento e bloco de NOTAS na parte inferior). "
        "Extraia os valores numéricos correspondentes a cada campo do schema. "
        "Converta vírgulas decimais para ponto (ex.: '9,54' -> 9.54). "
        "Quando houver apenas uma cota geral de raspagem do isolamento, aplique o mesmo valor a C e D, "
        "a menos que existam cotas distintas para cada lado. "
        "Se algum campo não estiver presente ou estiver ilegível na imagem, retorne null; nunca invente valores."
    )

    modelos = [
        "gemma-4-26b-a4b-it",
        "gemini-3.1-flash-lite",
        "gemma-4-31b-it",
        
        "gemini-4-hydrogen",
    ]

    brutos: Optional[DadosBrutosTransposicao] = None
    for modelo in modelos:
        try:
            response = client.models.generate_content(
                model=modelo,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DadosBrutosTransposicao,
                    temperature=0.0,
                ),
            )
            brutos = response.parsed
            break
        except errors.APIError as e:
            if e.code in (503, 429):
                print(f"[{modelo}] indisponível ({e.code}), tentando próximo...")
                continue
            raise

    if brutos is None:
        raise RuntimeError("Nenhum modelo conseguiu processar a imagem no momento.")

    # Se apenas um dos lados da raspagem foi lido, assume o mesmo valor para o outro
    c = brutos.raspagem_esquerda if brutos.raspagem_esquerda is not None else brutos.raspagem_direita
    d = brutos.raspagem_direita if brutos.raspagem_direita is not None else brutos.raspagem_esquerda

    a = (
        round(brutos.ponta_esquerda - c, 3)
        if brutos.ponta_esquerda is not None and c is not None
        else None
    )
    b = (
        round(brutos.ponta_direita - d, 3)
        if brutos.ponta_direita is not None and d is not None
        else None
    )

    comprimento_total_mm = (
        round(brutos.L + a + b + c + d, 3)
        if None not in (brutos.L, a, b, c, d)
        else None
    )

    peso_cobre_nu_kg = calcular_peso_cobre_kg(
        comprimento_total_mm=comprimento_total_mm,
        largura_mm=brutos.condutor_nu_largura_mm,
        espessura_mm=brutos.condutor_nu_espessura_mm,
        numero_condutores=brutos.numero_condutores,
    )

    brutos: Optional[DadosBrutosTransposicao] = None
    modelo_usado: Optional[str] = None
    uso_tokens: dict = {
        "input_tokens": None,
        "output_tokens": None,
        "thinking_tokens": None,
        "total_tokens": None,
    }

    for modelo in modelos:
        try:
            config_kwargs = {
                "response_mime_type": "application/json",
                "response_schema": DadosBrutosTransposicao,
                "temperature": 0.0,
            }
            if modelo == "gemini-4-hydrogen":
                config_kwargs["thinking_config"] = types.ThinkingConfig(
                    thinking_level="LOW"
                )

            response = client.models.generate_content(
                model=modelo,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ],
                config=types.GenerateContentConfig(**config_kwargs),
            )

            if response.parsed is not None:
                brutos = response.parsed
            elif response.text:
                brutos = DadosBrutosTransposicao.model_validate_json(response.text)

            if brutos is not None:
                modelo_usado = modelo
                uso_tokens = _extrair_uso_tokens(response)
                break

            print(f"[{modelo}] resposta vazia/sem estrutura válida, tentando próximo...")

        except errors.APIError as e:
            print(f"[{modelo}] erro da API ({e.code}): {e.message}")
            if e.code in (503, 429, 400, 404):
                continue
            raise
        except Exception as e:
            print(f"[{modelo}] falha ao processar resposta ({type(e).__name__}): {e}")
            continue

    return {
        "arquivo": caminho.name,
        "L": brutos.L,
        "A": a,
        "B": b,
        "C": c,
        "D": d,
        "condutor_nu": {
            "largura_mm": brutos.condutor_nu_largura_mm,
            "espessura_mm": brutos.condutor_nu_espessura_mm,
        },
        "condutor_isolado": {
            "largura_mm": brutos.condutor_isolado_largura_mm,
            "espessura_mm": brutos.condutor_isolado_espessura_mm,
        },
        "numero_condutores": brutos.numero_condutores,
        "comprimento_total_mm": comprimento_total_mm,
        "peso_cobre_estimado_kg": peso_cobre_nu_kg,
        "metadados": {
            "ferramenta_utilizada": modelo_usado,
            "tokens": uso_tokens,
        },
    }


def processar_pasta(pasta_imagens: str | Path) -> list[dict]:
    pasta = Path(pasta_imagens)
    extensoes = {".png", ".jpg", ".jpeg", ".webp"}
    resultados = []

    for arquivo in sorted(pasta.iterdir()):
        if arquivo.is_file() and arquivo.suffix.lower() in extensoes:
            resultados.append(extrair_dados_roebel(arquivo))

    return resultados

DENSIDADE_COBRE_G_CM3 = 8.89  # kg/dm³ ou g/mm³ * 1000


def calcular_peso_cobre_kg(
    comprimento_total_mm: float | None,
    largura_mm: float | None,
    espessura_mm: float | None,
    numero_condutores: int | None,
    densidade_g_cm3: float = DENSIDADE_COBRE_G_CM3,
) -> float | None:
    if None in (comprimento_total_mm, largura_mm, espessura_mm, numero_condutores):
        return None

    area_secao_mm2 = largura_mm * espessura_mm
    volume_mm3 = comprimento_total_mm * area_secao_mm2 * numero_condutores
    # 1 cm³ = 1000 mm³ -> (volume_mm3 / 1000) * densidade_g_cm3 dá gramas -> / 1000 dá kg
    peso_kg = (volume_mm3 * densidade_g_cm3) / 1_000_000
    return round(peso_kg, 4)

def _extrair_uso_tokens(response) -> dict:
    usage = getattr(response, "usage_metadata", None)
    if not usage:
        return {
            "input_tokens": None,
            "output_tokens": None,
            "thinking_tokens": None,
            "total_tokens": None,
        }

    return {
        "input_tokens": getattr(usage, "prompt_token_count", None),
        "output_tokens": getattr(usage, "candidates_token_count", None),
        "thinking_tokens": getattr(usage, "thoughts_token_count", None),
        "total_tokens": getattr(usage, "total_token_count", None),
    }

if __name__ == "__main__":
    # Uso para uma única imagem:
    dados = extrair_dados_roebel(PASTA_EXEMPLOS / "exemplo_desenho1.png")
    print(json.dumps(dados, indent=2, ensure_ascii=False))

    # Ou para processar várias imagens de uma pasta de uma vez:
    # lote = processar_pasta(PASTA_EXEMPLOS)
    # print(json.dumps(lote, indent=2, ensure_ascii=False))

