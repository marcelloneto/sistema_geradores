"""Comando controlado de prévia e carga da revisão do catálogo técnico de materiais.

Modo padrão: prévia somente leitura (0 escritas no banco).
Use `--aplicar` apenas após revisar os lotes, divergências e cobertura de candidatos.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from materiais.services.revisao_catalogo_service import (
    ErroPlanilhaRevisao,
    LOTES_VALIDOS,
    analisar_planilha_revisao,
    aplicar_revisao_catalogo,
)


def _parse_aprovados_ids(raw: str | None) -> set[int]:
    if not raw:
        return set()
    ids: set[int] = set()
    for parte in str(raw).split(","):
        p = parte.strip()
        if not p:
            continue
        try:
            ids.add(int(p))
        except ValueError as exc:
            raise CommandError(f"ID inválido em --aprovados-ids: '{p}'.") from exc
    return ids


class Command(BaseCommand):
    help = (
        "Executa prévia somente leitura (padrão) ou carga transacional controlada da planilha "
        "catalogo_materiais_revisado_atualizacao.xlsx por lotes."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--arquivo",
            default=None,
            help="Caminho da planilha revisada (padrão: ../outputs/revisao-materiais-impregnacao/catalogo_materiais_revisado_atualizacao.xlsx).",
        )
        parser.add_argument(
            "--original",
            default=None,
            help="Caminho opcional da planilha original revisao_catalogo_materiais.xlsx para auditoria de IDs.",
        )
        parser.add_argument(
            "--lote",
            default="todos",
            choices=LOTES_VALIDOS,
            help="Lote a analisar/aplicar: categoria_familia, ficha_dimensional, classificacao_fita, aptidao, integridade_mistura ou todos.",
        )
        parser.add_argument(
            "--aprovados-ids",
            default="",
            help="Lista separada por vírgulas de IDs explicitamente autorizados para divergências de ficha ou remoção de autorreferência.",
        )
        parser.add_argument(
            "--aplicar",
            action="store_true",
            help="Aplica as alterações elegíveis em transação única (padrão sem esta flag: prévia somente leitura).",
        )
        parser.add_argument(
            "--responsavel",
            default="revisar_catalogo_materiais",
            help="Identificação do responsável registrada nas decisões de aptidão ao aplicar.",
        )

    def handle(self, *args, **options):
        aprovados_ids = _parse_aprovados_ids(options.get("aprovados_ids"))
        lote = options["lote"]
        aplicar = bool(options["aplicar"])

        try:
            if aplicar:
                rel = aplicar_revisao_catalogo(
                    caminho_arquivo=options["arquivo"],
                    caminho_original=options["original"],
                    lote=lote,
                    aprovados_ids=aprovados_ids,
                    responsavel=options["responsavel"],
                )
            else:
                rel = analisar_planilha_revisao(
                    caminho_arquivo=options["arquivo"],
                    caminho_original=options["original"],
                    lote=lote,
                    aprovados_ids=aprovados_ids,
                )
        except (ErroPlanilhaRevisao, ValueError) as exc:
            raise CommandError(str(exc)) from exc

        modo = "APLICAÇÃO EXECUTADA" if aplicar else "PRÉVIA SOMENTE LEITURA (0 escritas)"
        self.stdout.write(self.style.MIGRATE_HEADING(f"=== Revisão do Catálogo Técnico — {modo} ==="))
        self.stdout.write(f"Arquivo: {rel['arquivo']}")
        self.stdout.write(f"Lote selecionado: {rel['lote']}")
        ll = rel["linhas_lidas"]
        self.stdout.write(
            f"Linhas lidas: Fitas/Isolantes={ll['fitas_isolantes']} | "
            f"Resinas/Vernizes/Tintas={ll['resinas_vernizes_tintas']} | "
            f"Componentes={ll['componentes_misturas']} | "
            f"Pendências aux.={ll['pendencias_auxiliares']}"
        )

        self.stdout.write("\n--- Resumo por lote ---")
        for nome_lote, info in rel["contagem_por_lote"].items():
            self.stdout.write(
                f"  - {nome_lote}: total={info['total']} | aplicáveis={info['aplicaveis']} | "
                f"aguardando aprovação explícita={info['aguardando_aprovacao']}"
            )

        if aplicar:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\nAlterações aplicadas: {rel['acoes_aplicadas']} | "
                    f"Ações mantidas fora da aplicação: {rel['acoes_ignoradas']}"
                )
            )

        self.stdout.write("\n--- Diagnósticos e bloqueios ---")
        self.stdout.write(f"  Erros de vínculo (ID/modelo): {len(rel['erros_vinculo'])}")
        for item in rel["erros_vinculo"][:15]:
            self.stdout.write(f"    [{item['aba']} L{item['linha']}] ID={item['id']} ({item['modelo']}): {item['motivo']}")

        self.stdout.write(f"  Lacunas de taxonomia (sem coerção): {len(rel['lacunas_taxonomia'])}")
        for item in rel["lacunas_taxonomia"][:15]:
            self.stdout.write(f"    [{item['aba']} L{item['linha']}] ID={item['id']} {item['material']}: '{item['categoria_sugerida']}' — {item['motivo']}")

        self.stdout.write(f"  Edições concorrentes detectadas: {len(rel['edicoes_concorrentes'])}")
        for item in rel["edicoes_concorrentes"][:15]:
            self.stdout.write(f"    [{item['aba']} L{item['linha']}] ID={item['id']} campo={item['campo']}: banco='{item['banco']}' vs snapshot='{item['snapshot_planilha']}' -> '{item['proposto']}'")

        self.stdout.write(f"  Divergências banco × ficha (exigem --aprovados-ids): {len(rel['divergencias_ficha'])}")
        for item in rel["divergencias_ficha"][:15]:
            self.stdout.write(f"    [{item['aba']} L{item['linha']}] ID={item['id']} {item['material']} ({item['campo']}): banco={item['banco']} vs ficha={item['ficha']}")

        self.stdout.write(f"  Registros sem código (revisão nominal): {len(rel['revisoes_nominais_sem_codigo'])}")
        self.stdout.write(f"  Itens em pendência/revisão (não aplicados): {len(rel['pendencias_revisao'])}")
        self.stdout.write(f"  Erros de integridade de misturas: {len(rel['erros_mistura'])}")
        for item in rel["erros_mistura"][:15]:
            self.stdout.write(f"    [{item['aba']} L{item['linha']}] sistema={item['sistema_id']} comp={item['componente_id']}: {item['motivo']}")

        self.stdout.write("\n--- Cobertura de candidatos APTO (ativos) por contexto ---")
        for ctx in rel["cobertura_contextos"]:
            alerta = " [SEM COBERTURA — NÃO ATIVAR FILTRO ESTRITO]" if ctx["sem_cobertura_projetada"] else ""
            self.stdout.write(
                f"  - {ctx['rotulo']} ({ctx['aplicacao']}:{ctx['processo']}): "
                f"atual={ctx['aprovados_atual']} | projetado={ctx['aprovados_projetado']}{alerta}"
            )
