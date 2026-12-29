"""Consultas sem efeitos de escrita para o acervo documental."""

from django.db.models import Case, CharField, F, Func, Prefetch, Q, Value, When
from django.db.models.functions import Coalesce, Concat, Length, StrIndex, Substr, Trim

from organizador.models import Conjunto, DocumentoItem, Item, OrdemServico, Subconjunto


_PROJETO = "item__subconjunto__conjunto__os"
_MODELO_2 = Q(**{f"{_PROJETO}__modelo_codigo": OrdemServico.MODELO_2})


class _SomenteDigitos(Func):
    output_field = CharField()

    def as_postgresql(self, compiler, connection, **extra_context):
        return self.as_sql(
            compiler, connection, template="REGEXP_REPLACE(%(expressions)s, '[^0-9]', '', 'g')",
            **extra_context,
        )

    def as_sqlite(self, compiler, connection, **extra_context):
        sql, params = compiler.compile(self.source_expressions[0])
        return f"""(
            WITH RECURSIVE caracteres(resto, digitos) AS (
                SELECT {sql}, ''
                UNION ALL
                SELECT SUBSTR(resto, 2),
                       digitos || CASE WHEN SUBSTR(resto, 1, 1) GLOB '[0-9]'
                                      THEN SUBSTR(resto, 1, 1) ELSE '' END
                FROM caracteres WHERE resto <> ''
            )
            SELECT digitos FROM caracteres WHERE resto = ''
        )""", params


def _campos_busca_documental(documentos):
    numero = Coalesce(F(f"{_PROJETO}__ordem_cadastros__numero"), Value(""))
    # O cadastro extrai os primeiros quatro dígitos e usa o trecho antes do ponto como fallback.
    digitos = _SomenteDigitos(numero)
    antes_do_ponto = Case(
        When(busca_posicao_ponto__gt=0, then=Substr(numero, 1, F("busca_posicao_ponto") - 1)),
        default=numero,
    )
    documentos = documentos.alias(
        busca_posicao_ponto=StrIndex(numero, Value(".")),
        busca_total_digitos=Length(digitos),
    ).alias(
        busca_os=Case(
            When(busca_total_digitos__gte=4, then=Substr(digitos, 1, 4)),
            default=Substr(antes_do_ponto, 1, 4),
        ),
        busca_subcodigo=Case(
            When(_MODELO_2, then=Value("")),
            default=Concat(Trim("item__subconjunto__acronimo_uu"), Value(".")),
        ),
    )
    codigo = Concat(
        F("tipo_documento"), Value("."), F("busca_os"), Value("."),
        Trim("item__subconjunto__conjunto__acronimo_vv"), Value("."),
        F("busca_subcodigo"), Trim("item__acronimo_tt"),
        output_field=CharField(),
    )
    tipo = Case(*[
        When(tipo_documento=valor, then=Value(rotulo))
        for valor, rotulo in DocumentoItem._meta.get_field("tipo_documento").choices
    ], default=F("tipo_documento"))
    tipo_maiusculo = Case(*[
        When(tipo_documento=valor, then=Value(rotulo.upper()))
        for valor, rotulo in DocumentoItem._meta.get_field("tipo_documento").choices
    ], default=F("tipo_documento"))
    return documentos.alias(
        busca_codigo=codigo,
        busca_codigo_revisao=Concat(codigo, Value("-"), F("revisao"), output_field=CharField()),
        busca_tipo=tipo,
        busca_tipo_maiusculo=tipo_maiusculo,
    )


def consultar_documentos(*, termo="", filtros=None):
    documentos = DocumentoItem.objects.all()
    filtros = filtros or {}
    if filtros.get("os"):
        documentos = documentos.filter(**{f"{_PROJETO}__ordem_cadastros_id": filtros["os"]})
    if filtros.get("sem_os"):
        documentos = documentos.filter(**{f"{_PROJETO}__ordem_cadastros__isnull": True})
    for campo in ("tipo_documento", "disciplina", "revisao", "status"):
        if valor := filtros.get(campo):
            documentos = documentos.filter(**{campo: valor})

    palavras = [parte for parte in termo.split() if parte not in {"-", "—", "–"}]
    if palavras:
        documentos = _campos_busca_documental(documentos)
        for palavra in palavras[:12]:
            documentos = documentos.filter(
                Q(busca_codigo__icontains=palavra)
                | Q(busca_codigo_revisao__icontains=palavra)
                | Q(busca_tipo__icontains=palavra)
                | Q(busca_tipo_maiusculo__contains=palavra.upper())
                | Q(**{f"{_PROJETO}__ordem_cadastros__numero__icontains": palavra})
                | Q(**{f"{_PROJETO}__descricao__icontains": palavra})
                | Q(**{f"{_PROJETO}__ordem_cadastros__nome__icontains": palavra})
                | Q(**{f"{_PROJETO}__ordem_cadastros__cliente__nome__icontains": palavra})
                | Q(**{f"{_PROJETO}__usina__nome__icontains": palavra})
                | Q(titulo_2_custom__icontains=palavra, esconder_titulo_2=False)
                | Q(titulo_3_custom__icontains=palavra, esconder_titulo_3=False)
                | Q(item__subconjunto__conjunto__titulo_1__icontains=palavra, esconder_titulo_2=False)
                | (~_MODELO_2 & Q(item__subconjunto__titulo_2__icontains=palavra, esconder_titulo_2=False))
                | Q(item__titulo_3__icontains=palavra, esconder_titulo_3=False)
            )
    return documentos


def documentos_para_lista(documentos):
    return documentos.select_related(f"{_PROJETO}__ordem_cadastros").order_by(
        F(f"{_PROJETO}__ordem_cadastros__numero").desc(nulls_last=True),
        f"{_PROJETO}__pk", "item__subconjunto__conjunto__acronimo_vv",
        "item__subconjunto__acronimo_uu", "item__acronimo_tt", "tipo_documento", "pk",
    )


def conjuntos_para_arvore(acervo, documentos, *, filtrado):
    docs = documentos.filter(**{_PROJETO: acervo}).order_by("tipo_documento", "pk")
    itens = Item.objects.order_by("acronimo_tt", "pk")
    subconjuntos = Subconjunto.objects.order_by("acronimo_uu", "pk")
    conjuntos = acervo.conjuntos.order_by("acronimo_vv", "pk")

    if filtrado:
        itens = itens.filter(pk__in=docs.values("item_id"))
        subconjuntos = subconjuntos.filter(pk__in=itens.values("subconjunto_id"))
        conjuntos = conjuntos.filter(pk__in=subconjuntos.values("conjunto_id"))

    itens = itens.prefetch_related(Prefetch("documentos", queryset=docs, to_attr="documentos_consulta"))
    subconjuntos = subconjuntos.prefetch_related(Prefetch("itens", queryset=itens, to_attr="itens_consulta"))
    return conjuntos.prefetch_related(Prefetch("subconjuntos", queryset=subconjuntos, to_attr="subconjuntos_consulta"))
