from django.core.management.base import BaseCommand
from materiais.sankhya_import import aplicar_precos_cotacao_referencia, importar_planilha_sankhya


class Command(BaseCommand):
    help = "Importa e vincula materiais relevantes da planilha de produtos Sankhya (.xls)."

    def add_arguments(self, parser):
        parser.add_argument("caminho_xls", nargs="?", type=str, help="Caminho completo do arquivo .xls do Sankhya")
        parser.add_argument("--dry-run", action="store_true", help="Simula a importação sem gravar no banco")
        parser.add_argument("--aplicar-precos", action="store_true", help="Aplica a tabela de preços de referência aos itens cadastrados")

    def handle(self, *args, **options):
        if options.get("caminho_xls"):
            resumo = importar_planilha_sankhya(
                options["caminho_xls"],
                dry_run=options["dry_run"],
            )
            modo = "[SIMULAÇÃO DRY-RUN] " if options["dry_run"] else ""
            self.stdout.write(self.style.SUCCESS(f"{modo}Importação Sankhya concluída:"))
            self.stdout.write(f"  Total de produtos lidos na planilha: {resumo['total_planilha']}")
            self.stdout.write(f"  Materiais legados vinculados ao código Sankhya: {resumo['legados_vinculados']}")
            self.stdout.write(f"  Novos materiais cadastrados: {resumo['criados']}")
            self.stdout.write(f"  Materiais existentes atualizados: {resumo['atualizados']}")
            self.stdout.write(f"  Sistemas bicomponentes vinculados (Parte A + B): {resumo['sistemas_vinculados']}")

        if options.get("aplicar_precos") and not options.get("dry_run"):
            itens_preco = aplicar_precos_cotacao_referencia()
            self.stdout.write(self.style.SUCCESS(f"Preços aplicados em {len(itens_preco)} materiais:"))
            for row in itens_preco:
                self.stdout.write(f"  [{row['codigo']}] {row['nome']} -> R$ {row['preco']:.2f} / {row['unidade']}")
