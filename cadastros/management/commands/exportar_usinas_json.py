import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db.models import Q

from cadastros.models import Cliente, Usinas


class Command(BaseCommand):
    help = "Exporta Clientes e Usinas registradas para JSON, destacando as que possuem campos pendentes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--saida",
            type=str,
            default="arquivos_auxiliares/dados/usinas_registradas.json",
            help="Caminho do arquivo JSON de saída (padrão: arquivos_auxiliares/dados/usinas_registradas.json).",
        )
        parser.add_argument(
            "--apenas-sem-potencia",
            action="store_true",
            help="Exporta somente as usinas cujo campo potencia_total está nulo ou zerado.",
        )

    def handle(self, *args, **options):
        caminho_saida = Path(options["saida"])
        apenas_sem_potencia = options["apenas_sem_potencia"]

        usinas_qs = Usinas.objects.select_related("operadora").order_by("tipo", "nome")
        if apenas_sem_potencia:
            usinas_qs = usinas_qs.filter(Q(potencia_total__isnull=True) | Q(potencia_total__lte=0))

        clientes_qs = Cliente.objects.all().order_by("nome")

        usinas_lista = []
        sem_potencia = []

        for u in usinas_qs:
            pot_str = str(u.potencia_total) if u.potencia_total is not None else None
            registro = {
                "id": u.id,
                "nome": u.nome,
                "codigo_ceg": u.codigo_ceg or "",
                "tipo": u.tipo,
                "localizacao": u.localizacao or "",
                "estado": u.estado or "",
                "n_maquinas": u.n_maquinas,
                "operadora": u.operadora.nome if u.operadora else "",
                "potencia_total": pot_str,
                "observacoes": u.observacoes or "",
            }
            usinas_lista.append(registro)

            if u.potencia_total is None or u.potencia_total <= 0:
                sem_potencia.append({
                    "id": u.id,
                    "nome": u.nome,
                    "codigo_ceg": u.codigo_ceg or "",
                    "tipo": u.tipo,
                    "estado": u.estado or "",
                    "operadora": u.operadora.nome if u.operadora else "",
                })

        payload = {
            "resumo": {
                "total_clientes": clientes_qs.count(),
                "total_usinas_exportadas": len(usinas_lista),
                "total_usinas_sem_potencia": len(sem_potencia),
            },
            "clientes": [{"id": c.id, "nome": c.nome} for c in clientes_qs],
            "usinas": usinas_lista,
            "usinas_sem_potencia": sem_potencia,
        }

        caminho_saida.parent.mkdir(parents=True, exist_ok=True)
        caminho_saida.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Exportação concluída em '{caminho_saida}': "
                f"{len(usinas_lista)} usina(s) exportada(s) "
                f"({len(sem_potencia)} sem potência total)."
            )
        )