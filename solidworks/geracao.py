"""Cria os arquivos do modelo em uma pasta nova ou já existente da OS."""

from dataclasses import dataclass
from pathlib import Path
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from threading import Lock

from django.core.exceptions import ValidationError
from django.utils.text import slugify

from .equacoes import gerar_texto
from .modelos_cad import modelos_disponiveis


logger = logging.getLogger(__name__)
SCRIPT_CAD = Path(__file__).parent / "scripts" / "gerar_roebel.ps1"
_TRAVA_CAD = Lock()


class GeracaoIncompleta(ValueError):
    pass


@dataclass(frozen=True)
class ModeloGerado:
    pecas: tuple[Path, ...]
    equacoes: tuple[Path, ...]


def _executar_cad(modelo, *argumentos):
    if os.name != "nt":
        raise GeracaoIncompleta("Abra o piloto em uma estação Windows com SolidWorks.")
    try:
        resultado = subprocess.run(
            [
                "powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-File", str(SCRIPT_CAD),
                "-Modelo", modelo.chave, "-ArquivoTemplate", modelo.arquivo_template, *argumentos,
            ],
            check=False, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
        )
    except subprocess.TimeoutExpired as exc:
        raise GeracaoIncompleta("O SolidWorks demorou a responder. Confira se há uma janela aguardando atenção.") from exc
    if resultado.returncode != 0:
        logger.warning("Falha do SolidWorks: %s", resultado.stderr.strip())
        mensagem = resultado.stderr.strip().splitlines()
        detalhe = mensagem[-1] if mensagem else "O SolidWorks não gerou a peça."
        raise GeracaoIncompleta(f"{modelo.titulo} — {detalhe}")


    return resultado.stdout.strip()


def configuracoes_do_template(modelo):
    with _TRAVA_CAD:
        resposta = _executar_cad(modelo, "-ListarConfiguracoes")
    try:
        resultado = json.loads(resposta)
        nomes = resultado["configuracoes"]
        if not isinstance(nomes, list) or not nomes or not all(isinstance(nome, str) and nome for nome in nomes):
            raise ValueError
    except (ValueError, TypeError, KeyError) as exc:
        raise GeracaoIncompleta(f"{modelo.titulo} — não foi possível identificar as configurações do template.") from exc
    return tuple(nomes)


def _gerar_peca(equacoes, peca, modelo, propriedades=None):
    argumentos = ["-Equacoes", str(equacoes), "-Peca", str(peca)]
    if propriedades:
        # O arquivo auxiliar é mantido na pasta temporária da peça.
        manifesto = peca.with_suffix(".propriedades.json")
        manifesto.write_text(json.dumps(propriedades, ensure_ascii=False), encoding="utf-8")
        argumentos.extend(("-Propriedades", str(manifesto)))
    _executar_cad(modelo, *argumentos)
    if not peca.is_file():
        raise GeracaoIncompleta(f"{modelo.titulo} — o SolidWorks não gerou a peça.")


def nome_peca_seguro(nome):
    if nome.lower().endswith(".sldprt"):
        nome = nome[:-7].strip()
    if (
        not nome or nome.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]', nome)
        or nome.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", *(
            f"{prefixo}{n}" for prefixo in ("COM", "LPT") for n in "123456789¹²³"
        )}
    ):
        raise ValidationError("Informe um nome de arquivo válido para o Windows.")
    return nome + ".SLDPRT"


def nomes_dos_arquivos(nome_usina, modelos, numero_os=""):
    sufixo = slugify(nome_usina or numero_os).replace("-", "_")
    if not sufixo:
        raise GeracaoIncompleta("A usina da OS precisa ter um nome para identificar os arquivos.")
    return tuple(f"{item.prefixo_peca}_{sufixo}.SLDPRT" for item in modelos)


def gerar_modelo(pasta_os, nome_usina, valores, *, modelo, modelos, barras_iguais=False,
                 pecas=None, ao_gravar=None, numero_os=""):
    disponiveis = modelos_disponiveis(modelo, barras_iguais=barras_iguais)
    if not modelos or any(item not in disponiveis for item in modelos):
        raise GeracaoIncompleta("Selecione modelos compatíveis com a máquina.")
    nomes_pecas = nomes_dos_arquivos(nome_usina, modelos, numero_os)
    if pecas is not None:
        if tuple(pecas) != tuple(modelos):
            raise GeracaoIncompleta("A seleção de arquivos foi alterada. Revise os modelos.")
        nomes_pecas = tuple(nome_peca_seguro(pecas[item].nome) for item in modelos)
        if len({nome.casefold() for nome in nomes_pecas}) != len(nomes_pecas):
            raise GeracaoIncompleta("Escolha nomes diferentes para os arquivos desta geração.")
    pasta_os = pasta_os.resolve(strict=True)
    pasta = pasta_os / "Modelos SW"
    if pasta.resolve().parent != pasta_os or pasta.resolve().name != "Modelos SW":
        raise GeracaoIncompleta("O diretório Modelos SW deve estar dentro da pasta oficial da OS.")

    caminhos = tuple(pasta / nome for nome in nomes_pecas)
    resultado = ModeloGerado(caminhos, tuple(c.with_name(f"variaveis_{c.stem}.txt") for c in caminhos))
    textos = tuple(gerar_texto(valores, item).encode("ascii") for item in modelos)
    with _TRAVA_CAD:
        _gravar_modelos(pasta, resultado, modelos, textos, pecas, ao_gravar)
    return resultado


def _gravar_modelos(pasta, resultado, modelos, textos, pecas, ao_gravar):
    pasta.mkdir(exist_ok=True)
    for caminho in resultado.pecas:
        if caminho.exists() or caminho.is_symlink():
            raise GeracaoIncompleta(f"Já existe um arquivo chamado {caminho.name}.")

    criados = []
    try:
        for equacoes, texto in zip(resultado.equacoes, textos, strict=True):
            try:
                with equacoes.open("xb") as arquivo:
                    criados.append(equacoes)
                    arquivo.write(texto)
            except FileExistsError:
                if equacoes.is_symlink() or not equacoes.is_file() or equacoes.read_bytes() != texto:
                    raise GeracaoIncompleta(f"O arquivo {equacoes.name} já existe com outras equações.")
        with tempfile.TemporaryDirectory(prefix="solidworks-", dir=pasta) as temporaria:
            for item, caminho, equacoes in zip(modelos, resultado.pecas, resultado.equacoes, strict=True):
                caminho_temporario = Path(temporaria) / caminho.name
                if pecas is None:
                    _gerar_peca(equacoes, caminho_temporario, item)
                else:
                    propriedades = {config.nome: config.propriedades for config in pecas[item].configuracoes}
                    _gerar_peca(equacoes, caminho_temporario, item, propriedades)
            for caminho in resultado.pecas:
                with (Path(temporaria) / caminho.name).open("rb") as origem, caminho.open("xb") as destino:
                    criados.append(caminho)
                    shutil.copyfileobj(origem, destino)
            if ao_gravar is not None:
                ao_gravar(resultado)
    except Exception:
        for caminho in reversed(criados):
            caminho.unlink(missing_ok=True)
        raise
