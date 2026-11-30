import csv
import io
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cadastros.models import Cliente, Usinas


class Command(BaseCommand):
    help = "Importa Clientes (operadoras) e Usinas Hidrelétricas (UHE/PCH/CGH) do CSV oficial do SIGA/ANEEL."

    def add_arguments(self, parser):
        parser.add_argument(
            "arquivo",
            type=str,
            help="Caminho do arquivo siga-empreendimentos-geracao.csv baixado da ANEEL.",
        )
        parser.add_argument(
            "--tipos",
            nargs="+",
            default=["UHE", "PCH"],
            choices=["UHE", "PCH", "CGH"],
            help="Tipos de empreendimento a importar (padrão: UHE PCH).",
        )
        parser.add_argument(
            "--incluir-construcao",
            action="store_true",
            help="Inclui também usinas em construção ou não iniciadas (padrão: apenas Operação).",
        )
        parser.add_argument(
            "--fp",
            type=str,
            default="0.95",
            help="Fator de potência padrão para converter Potência Outorgada (kW) em kVA (padrão: 0.95).",
        )
        parser.add_argument(
            "--sobrescrever",
            action="store_true",
            help="Sobrescreve campos já preenchidos nas usinas existentes.",
        )

    @staticmethod
    def _parse_decimal(valor_str: str) -> Decimal | None:
        if not valor_str:
            return None
        limpo = str(valor_str).strip().replace(".", "").replace(",", ".")
        if limpo in ("", "."):
            return None
        try:
            return Decimal(limpo)
        except InvalidOperation:
            return None

    @staticmethod
    def _extrair_operadora_principal(dsc_proprietario: str) -> str:
        """
        No SIGA/ANEEL, DscPropriRegimePariticipacao vem no formato:
        '100% para ENEL GREEN POWER VOLTA GRANDE S.A. (SP)' ou
        '50% para EMPRESA A (REG), 50% para EMPRESA B (REG)'.
        """
        if not dsc_proprietario:
            return ""
        # Separa múltiplos sócios por ';' ou ', <numero>%'
        primeiro_bloco = re.split(r";|,\s*(?=\d)", dsc_proprietario)[0].strip()
        sem_pct = re.sub(r"^\d+[,.]?\d*\s*%\s*para\s+", "", primeiro_bloco, flags=re.IGNORECASE).strip()
        limpo = re.sub(r"\s*\((PIE|SP|APE|REG)\)\s*$", "", sem_pct, flags=re.IGNORECASE).strip()
        return limpo[:200]

    @staticmethod
    def _limpar_municipios(dsc_munic: str) -> str:
        if not dsc_munic:
            return ""
        partes = [re.sub(r"\s*-\s*[A-Z]{2}$", "", p.strip()) for p in dsc_munic.split(",")]
        return " / ".join(dict.fromkeys(p for p in partes if p))[:200]

    @transaction.atomic
    def handle(self, *args, **options):
        caminho = Path(options["arquivo"])
        if not caminho.exists():
            raise CommandError(f"Arquivo não encontrado: {caminho.resolve()}")

        conteudo = caminho.read_bytes().decode("utf-8-sig", errors="replace")
        tipos_alvo = {t.upper() for t in options["tipos"]}
        incluir_construcao = options["incluir_construcao"]
        sobrescrever = options["sobrescrever"]
        fp = self._parse_decimal(options["fp"]) or Decimal("0.95")

        leitor = csv.DictReader(io.StringIO(conteudo), delimiter=";")

        mapa_clientes = {
            c.nome.strip().lower(): c
            for c in Cliente.objects.all()
            if c.nome
        }

        clientes_criados = 0
        usinas_criadas = 0
        usinas_atualizadas = 0
        linhas_lidas = 0

        for row in leitor:
            linhas_lidas += 1
            tipo_ger = (row.get("SigTipoGeracao") or "").strip().upper()
            if tipo_ger not in tipos_alvo:
                continue

            fase = (row.get("DscFaseUsina") or "").strip()
            if not incluir_construcao and fase.lower() != "operação":
                continue

            nome_base = (row.get("NomEmpreendimento") or "").strip()
            codigo_ceg = (row.get("CodCEG") or "").strip()
            if not nome_base:
                continue

            # 1. Cliente / Operadora (registrado antes da usina)
            raw_prop = (
                row.get("DscPropriRegimePariticipacao")
                or row.get("DscPropriRegimeExploracao")
                or ""
            )
            nome_operadora = self._extrair_operadora_principal(raw_prop)
            operadora_obj = None
            if nome_operadora:
                chave_op = nome_operadora.lower()
                operadora_obj = mapa_clientes.get(chave_op)
                if not operadora_obj:
                    operadora_obj = Cliente.objects.create(nome=nome_operadora)
                    mapa_clientes[chave_op] = operadora_obj
                    clientes_criados += 1

            # 2. Potência Outorgada (kW -> kVA via FP)
            pot_kw = self._parse_decimal(row.get("MdaPotenciaOutorgadaKw") or "")
            pot_kva = (pot_kw / fp).quantize(Decimal("0.01")) if pot_kw and fp > 0 else None

            uf = (row.get("SigUFPrincipal") or "").strip().upper()[:2]
            municipios = self._limpar_municipios(
                row.get("DscMuninicpios") or row.get("DscMunicipios") or ""
            )
            sub_bacia = (row.get("DscSubBacia") or "").strip()
            data_op = (row.get("DatEntradaOperacao") or "").strip()

            obs_partes = []
            if sub_bacia:
                obs_partes.append(f"Sub-bacia: {sub_bacia}")
            if data_op and data_op != "1900-01-03":
                obs_partes.append(f"Entrada em operação: {data_op}")
            if pot_kw:
                obs_partes.append(f"Potência outorgada ANEEL: {pot_kw} kW")

            nome_formatado = f"{tipo_ger} {nome_base}"
            defaults = {
                "codigo_ceg": codigo_ceg,
                "tipo": tipo_ger,
                "localizacao": municipios,
                "estado": uf,
                "operadora": operadora_obj,
                "potencia_total": pot_kva,
                "observacoes": " | ".join(obs_partes),
            }

            # Localiza por Código CEG, nome exato ou "UHE/PCH <Nome>" para não duplicar registros existentes
            usina_existente = None
            if codigo_ceg:
                usina_existente = Usinas.objects.filter(codigo_ceg__iexact=codigo_ceg).first()
            if not usina_existente:
                usina_existente = (
                    Usinas.objects.filter(nome__iexact=nome_formatado).first()
                    or Usinas.objects.filter(nome__iexact=nome_base).first()
                )

            if not usina_existente:
                Usinas.objects.create(nome=nome_formatado, **defaults)
                usinas_criadas += 1
            else:
                alterou = False
                for campo, valor in defaults.items():
                    if valor in (None, ""):
                        continue
                    atual = getattr(usina_existente, campo)
                    if sobrescrever or atual in (None, ""):
                        if atual != valor:
                            setattr(usina_existente, campo, valor)
                            alterou = True
                if alterou:
                    usina_existente.save()
                    usinas_atualizadas += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Concluído ({linhas_lidas} linhas processadas): "
                f"{clientes_criados} cliente(s) criado(s), "
                f"{usinas_criadas} usina(s) criada(s), "
                f"{usinas_atualizadas} usina(s) atualizada(s)."
            )
        )