import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cadastros.models import Cliente, Usinas


class Command(BaseCommand):
    help = "Importa em lote Clientes (operadoras) e Usinas conectadas a partir de um arquivo JSON."

    def add_arguments(self, parser):
        parser.add_argument(
            "arquivo_json",
            nargs="?",
            default="arquivos_auxiliares/dados/dados_usinas_brasil.json",
            help="Caminho para o arquivo .json (padrão: arquivos_auxiliares/dados/dados_usinas_brasil.json)",
        )
        parser.add_argument(
            "--sobrescrever",
            action="store_true",
            help="Atualiza os dados das usinas já cadastradas com os valores do JSON.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        caminho = Path(options["arquivo_json"])
        if not caminho.exists():
            raise CommandError(f"Arquivo não encontrado: {caminho.resolve()}")

        with caminho.open("r", encoding="utf-8") as f:
            payload = json.load(f)

        clientes_criados = 0
        usinas_criadas = 0
        usinas_atualizadas = 0

        # ------------------------------------------------------------------
        # ETAPA 1: Registrar Clientes (operadoras) antes das Usinas
        # ------------------------------------------------------------------
        nomes_clientes = set()
        for item in payload.get("clientes", []):
            nome = (item.get("nome") or "").strip() if isinstance(item, dict) else str(item).strip()
            if nome:
                nomes_clientes.add(nome)

        # Garante que toda operadora referenciada nas usinas também seja cadastrada
        for usina_item in payload.get("usinas", []):
            op = (usina_item.get("operadora") or "").strip()
            if op:
                nomes_clientes.add(op)

        mapa_clientes = {}
        for nome in sorted(nomes_clientes):
            cliente_existente = Cliente.objects.filter(nome__iexact=nome).first()
            if cliente_existente:
                mapa_clientes[nome.lower()] = cliente_existente
            else:
                novo_cliente = Cliente.objects.create(nome=nome)
                mapa_clientes[nome.lower()] = novo_cliente
                clientes_criados += 1

        # ------------------------------------------------------------------
        # ETAPA 2: Registrar Usinas conectadas às operadoras
        # ------------------------------------------------------------------
        sobrescrever = options["sobrescrever"]

        for item in payload.get("usinas", []):
            nome_usina = (item.get("nome") or "").strip()
            if not nome_usina:
                continue

            codigo_ceg = (item.get("codigo_ceg") or "").strip()
            nome_operadora = (item.get("operadora") or "").strip()
            operadora_obj = mapa_clientes.get(nome_operadora.lower()) if nome_operadora else None

            potencia_raw = item.get("potencia_total")
            potencia_dec = Decimal(str(potencia_raw)) if potencia_raw not in (None, "") else None

            defaults = {
                "codigo_ceg": codigo_ceg,
                "tipo": item.get("tipo") or Usinas.TipoUsina.UHE,
                "localizacao": (item.get("localizacao") or "").strip(),
                "estado": (item.get("estado") or "").strip().upper()[:2],
                "n_maquinas": item.get("n_maquinas"),
                "operadora": operadora_obj,
                "potencia_total": potencia_dec,
                "observacoes": (item.get("observacoes") or "").strip(),
            }

            # Localiza por código CEG (se existir) ou pelo nome (case-insensitive)
            usina_existente = None
            if codigo_ceg:
                usina_existente = Usinas.objects.filter(codigo_ceg__iexact=codigo_ceg).first()
            if not usina_existente:
                usina_existente = Usinas.objects.filter(nome__iexact=nome_usina).first()

            if not usina_existente:
                Usinas.objects.create(nome=nome_usina, **defaults)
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
                f"Importação concluída: {clientes_criados} cliente(s) criado(s), "
                f"{usinas_criadas} usina(s) criada(s), {usinas_atualizadas} usina(s) atualizada(s)."
            )
        )