from decimal import Decimal, InvalidOperation

from django.http import Http404

from cadastros.services.processo_impregnacao import (
    obter_tipo_fita_exigido,
    resolver_politica_impregnacao,
    validar_processo_para_tensao,
)
from calculos.calculos.compilador import CompiladorCalculos
from calculos.calculos.rolos_fita import POLITICA_ROLOS_PERDA_FIXA
from calculos.services.escopo_projeto import contexto_projeto
from calculos.services.simulacao_sessao import SimulacaoSessao
from materiais.models import Condutor, Fita, Isolacao, MaterialSolda, ResinaVerniz, Termorretratil
from materiais.services.selecao_service import (
    queryset_elegivel_contexto,
    validar_material_para_contexto,
)
from operacao.services.ordem_service import OrdemService


class CalculosMaquinaService:
    """
    Service central do app `calculos`.
    Coordena a OS selecionada, simulações temporárias na sessão e formatação
    dos resultados do `CompiladorCalculos` para os templates em grade de 3 colunas.
    """

    def __init__(self, request, secao: str, *, ordem_projeto=None):
        self.request = request
        self.secao = secao
        ordem, self.maquinas_projeto, maquina = contexto_projeto(request, ordem_projeto)
        self.em_projeto = ordem is not None
        if self.em_projeto:
            self.ordens = ()
            self.ordem_selecionada = ordem
            self.maquina = maquina
        else:
            if "maquina" in request.GET:
                raise Http404("Informe a OS do projeto para selecionar uma máquina.")
            ordem_service = OrdemService("calculos")
            self.ordens = ordem_service.listar_ordens()
            if request.GET.get("os") == "":
                request.session.pop("os", None)
                self.ordem_selecionada = None
            else:
                self.ordem_selecionada = ordem_service.obter_ordem_selecionada(request)
            self.maquina = getattr(self.ordem_selecionada, "maquina", None)
        self.simulacao = SimulacaoSessao(request.session, self.ordem_selecionada, self.maquina)

    def processar_post(self):
        if self.request.method != "POST" or not self.request.POST:
            return
        sim = self.simulacao.ler().copy()
        for chave, valor in self.request.POST.items():
            if chave != "csrfmiddlewaretoken":
                sim[chave] = valor
        self.simulacao.salvar(sim)

    def _obter_obj_ou_padrao(self, model_cls, chave_sessao: str, obj_padrao):
        sim = self.simulacao.ler()
        if chave_sessao in sim:
            val = sim[chave_sessao]
            if val in ("", "-1", None):
                return None
            return model_cls.objects.filter(pk=val).first()
        return obj_padrao

    def _obter_materiais_por_posicao(self):
        if not self.maquina:
            return None, None, None
        estator = getattr(self.maquina, "dados_estator", None)
        eh_multiespiras = bool(estator and estator.tipo_bobina == "multiespiras")
        qs = self.maquina.materiais_bobinagem.all()
        if eh_multiespiras:
            mat_unica = qs.filter(posicao="unica").first() or getattr(self.maquina, "dados_bobinagem_roebel", None)
            return mat_unica, mat_unica, mat_unica
        mat_topo = qs.filter(posicao="topo").first() or getattr(self.maquina, "dados_bobinagem_roebel", None)
        mat_fundo = qs.filter(posicao="fundo").first() or mat_topo
        return mat_topo, mat_fundo, (mat_topo or mat_fundo)

    def eh_multiespiras(self) -> bool:
        if not self.maquina:
            return False
        estator = getattr(self.maquina, "dados_estator", None)
        return bool(estator and estator.tipo_bobina == "multiespiras")

    def obter_definicao_lote_maquina(self) -> dict | None:
        if not self.maquina:
            return None
        estator = getattr(self.maquina, "dados_estator", None)
        if not estator:
            return None
        if estator.tipo_bobina == "barra_roebel":
            return {"tipo": "roebel"}
        if estator.tipo_bobina == "multiespiras":
            if getattr(estator, "possui_varios_tamanhos_bobina", False):
                ids = list(estator.variacoes_bobinas.values_list("id", flat=True))
                return {"tipo": "variacoes", "ids": ids}
            return {"tipo": "bobinas"}
        return None

    @staticmethod
    def _parse_int_lote(valor) -> int | None:
        if isinstance(valor, bool) or not isinstance(valor, int):
            return None
        if valor < 0 or valor > 1_000_000:
            return None
        return valor

    def validar_lote(self, lote_raw) -> tuple[dict | None, dict[str, str]]:
        """Valida a estrutura JSON de `lote` contra a máquina selecionada."""
        if lote_raw is None:
            return None, {}
        definicao = self.obter_definicao_lote_maquina()
        if not definicao:
            return None, {"lote": "A OS selecionada não possui máquina com dados do estator válidos."}
        if not isinstance(lote_raw, dict):
            return None, {"lote": "Formato inválido para a quantidade do lote."}

        tipo_esperado = definicao["tipo"]
        tipo_enviado = lote_raw.get("tipo")
        if tipo_enviado != tipo_esperado:
            return None, {"lote": f"Tipo de lote incompatível com a máquina selecionada (esperado '{tipo_esperado}')."}

        if tipo_esperado == "bobinas":
            if "quantidade" not in lote_raw:
                return None, {"lote.quantidade": "Informe a quantidade de bobinas."}
            qtd = self._parse_int_lote(lote_raw.get("quantidade"))
            if qtd is None or qtd < 1:
                return None, {"lote.quantidade": "Informe um número inteiro maior ou igual a 1 para bobinas."}
            return {"tipo": "bobinas", "quantidade": qtd}, {}

        if tipo_esperado == "roebel":
            erros: dict[str, str] = {}
            if "fundo" not in lote_raw:
                erros["lote.fundo"] = "Informe a quantidade de barras de fundo."
            if "topo" not in lote_raw:
                erros["lote.topo"] = "Informe a quantidade de barras de topo."
            fundo = self._parse_int_lote(lote_raw.get("fundo")) if "fundo" in lote_raw else None
            topo = self._parse_int_lote(lote_raw.get("topo")) if "topo" in lote_raw else None
            if "fundo" in lote_raw and fundo is None:
                erros["lote.fundo"] = "Barras de fundo deve ser um inteiro maior ou igual a zero."
            if "topo" in lote_raw and topo is None:
                erros["lote.topo"] = "Barras de topo deve ser um inteiro maior ou igual a zero."
            if not erros and (fundo + topo) <= 0:
                erros["lote"] = "Informe pelo menos uma barra entre fundo e topo."
            if erros:
                return None, erros
            return {"tipo": "roebel", "fundo": fundo, "topo": topo}, {}

        # tipo_esperado == "variacoes"
        ids_maquina = list(definicao.get("ids") or [])
        if not ids_maquina:
            return None, {"lote": "A máquina não possui variações de bobina cadastradas."}
        grupos_raw = lote_raw.get("grupos")
        if not isinstance(grupos_raw, list) or not grupos_raw:
            return None, {"lote.grupos": "Informe as quantidades de todas as variações da máquina."}

        erros_g: dict[str, str] = {}
        ids_vistos: set[int] = set()
        grupos_norm: list[dict[str, int]] = []
        set_maquina = set(ids_maquina)

        for indice, item in enumerate(grupos_raw):
            if not isinstance(item, dict):
                erros_g[f"lote.grupos.{indice}"] = "Cada variação deve informar id e quantidade."
                continue
            if "id" not in item or "quantidade" not in item:
                erros_g[f"lote.grupos.{indice}"] = "Informe id e quantidade para cada variação."
                continue
            gid = self._parse_int_lote(item.get("id"))
            gqtd = self._parse_int_lote(item.get("quantidade"))
            if gid is None or gid <= 0:
                erros_g[f"lote.grupos.{indice}"] = "ID da variação inválido."
                continue
            if gid not in set_maquina:
                erros_g[f"lote.grupos.{gid}"] = f"A variação {gid} não pertence à máquina desta OS."
                continue
            if gid in ids_vistos:
                erros_g[f"lote.grupos.{gid}"] = f"A variação {gid} foi informada mais de uma vez."
                continue
            if gqtd is None:
                erros_g[f"lote.grupos.{gid}"] = "A quantidade da variação deve ser um inteiro maior ou igual a zero."
                continue
            ids_vistos.add(gid)
            grupos_norm.append({"id": gid, "quantidade": gqtd})

        faltantes = set_maquina - ids_vistos
        if faltantes:
            erros_g["lote.grupos"] = "Envie todas as variações cadastradas na máquina, inclusive as zeradas."

        if not erros_g and sum(g["quantidade"] for g in grupos_norm) <= 0:
            erros_g["lote"] = "Informe quantidade maior que zero em pelo menos um tamanho de bobina."

        if erros_g:
            return None, erros_g

        ordem_ids = {gid: pos for pos, gid in enumerate(ids_maquina)}
        grupos_norm.sort(key=lambda g: ordem_ids.get(g["id"], 0))
        return {"tipo": "variacoes", "grupos": grupos_norm}, {}

    def _spec_isolacao_secundaria(self) -> tuple[str, str, str]:
        """
        Retorna (chave_sessao, contexto_selecao, nome_campo_tecnico) conforme
        o tipo de bobina da máquina carregada.
        """
        if self.eh_multiespiras():
            return ("iso_panqueca_id", "isolacao", "isolacao_panqueca")
        return ("iso_condutores_id", "isolacao", "isolacao_condutores")

    def validar_dados_simulacao(self, dados: dict) -> dict[str, str]:
        """
        Valida IDs de materiais enviados por POST antes de gravar ou usar na sessão.
        Verifica tipo concreto, existência, status ativo (preservando o registro inativo já
        vinculado na máquina) e requisitos técnicos explícitos (ex.: sem adesivo), sem
        restringir por finalidade cadastrada.
        """
        erros: dict[str, str] = {}
        mat_topo, mat_fundo, mat = self._obter_materiais_por_posicao()
        tensao_v = getattr(self.maquina, "tensao_v", None) if self.maquina else None
        estator = getattr(self.maquina, "dados_estator", None) if self.maquina else None
        sim = self.simulacao.ler()

        if "processo_impregnacao" in dados:
            proc_enviado = str(dados.get("processo_impregnacao") or "").strip()
            _, erro_proc = validar_processo_para_tensao(
                proc_enviado,
                tensao_v,
                permitir_vazio=(proc_enviado == ""),
            )
            if erro_proc:
                erros["processo_impregnacao"] = erro_proc

        if "processo_impregnacao" in dados and "processo_impregnacao" not in erros:
            proc_base = str(dados.get("processo_impregnacao") or "").strip()
        elif "processo_impregnacao" in sim:
            proc_base = str(sim.get("processo_impregnacao") or "").strip()
        else:
            proc_base = str(getattr(estator, "processo_impregnacao", "") or "").strip()

        politica_sim = resolver_politica_impregnacao(tensao_v, processo_salvo=proc_base)
        proc_efetivo_sim = politica_sim.get("processo_efetivo") or ""
        tipo_fita_principal = obter_tipo_fita_exigido(proc_efetivo_sim) or None
        fam_sim = getattr(estator, "tipo_bobina", "") or ""
        from materiais.services.aptidoes_tecnicas import obter_aplicacao_por_campo

        mapa_campo_sim = {
            "iso_principal_id": "isolacao_principal",
            "iso_condutores_id": "isolacao_condutores",
            "iso_panqueca_id": "isolacao_panqueca",
            "iso_espiras_id": "isolacao_condutores",
            "armalon_adesivado_id": "isolacao_antiaderente",
            "protecao_forma_sem_adesivo_id": "protecao_forma_sem_adesivo",
            "fita_condutiva_id": "fita_condutiva",
            "fita_semicondutiva_id": "fita_semicondutiva",
            "fita_fibra_vidro_id": "cadarco_fibra_vidro",
            "verniz_condutivo_id": "verniz_condutivo",
            "consolidacao_condutores_id": "consolidacao_condutores",
            "resina_cy_id": "resina_impregnacao",
            "resina_f_id": "resina_acabamento",
            "tinta_acabamento_id": "tinta_acabamento",
            "massa_condutiva_id": "massa_condutiva",
            "termoretratil_id": "termorretratil",
        }

        verificacoes = [
            ("condutor_fundo_id", "condutor", "Condutor (Fundo)", getattr(mat_fundo, "condutor_id", None)),
            (
                "condutor_topo_id",
                "condutor",
                "Condutor (Topo)",
                getattr(mat_topo, "condutor_id", None) or getattr(mat_topo, "condutor_topo_id", None),
            ),
            ("iso_principal_id", "isolacao", "Isolação principal", getattr(mat, "isolacao_principal_id", None)),
            ("iso_condutores_id", "isolacao", "Isolação da transposição", getattr(mat, "isolacao_condutores_id", None)),
            ("iso_panqueca_id", "isolacao", "Isolação da panqueca", getattr(mat, "isolacao_panqueca_id", None)),
            ("iso_espiras_id", "isolacao", "Isolação entre espiras", getattr(mat, "isolacao_condutores_id", None)),
            ("armalon_adesivado_id", "isolacao", "Armalon adesivado", getattr(mat, "isolacao_antiaderente_id", None)),
            (
                "protecao_forma_sem_adesivo_id",
                "isolacao_sem_adesivo",
                "Armalon sem adesivo",
                getattr(mat, "protecao_forma_sem_adesivo_id", None),
            ),
            ("fita_condutiva_id", "fita", "Fita condutiva", getattr(mat, "fita_condutiva_id", None)),
            ("fita_semicondutiva_id", "fita", "Fita semicondutiva", getattr(mat, "fita_semicondutiva_id", None)),
            (
                "fita_fibra_vidro_id",
                "fita",
                "Cadarço / Fita de fibra de vidro",
                getattr(mat, "cadarco_fibra_vidro_id", None) or getattr(mat, "fita_acabamento_id", None),
            ),
            ("verniz_condutivo_id", "resina_verniz", "Verniz condutivo", getattr(mat, "verniz_condutivo_id", None)),
            (
                "consolidacao_condutores_id",
                "resina_verniz",
                "Resina para consolidação",
                getattr(mat, "consolidacao_condutores_id", None),
            ),
            ("resina_cy_id", "resina_verniz", "Resina de impregnação", getattr(mat, "resina_impregnacao_id", None)),
            ("resina_f_id", "resina_verniz", "Resina de acabamento", getattr(mat, "resina_acabamento_id", None)),
            ("tinta_acabamento_id", "resina_verniz", "Tinta", getattr(mat, "tinta_acabamento_id", None)),
            ("massa_condutiva_id", "resina_verniz", "Massa condutiva", getattr(mat, "massa_condutiva_id", None)),
            ("termoretratil_id", "termorretratil", "Termorretrátil", getattr(mat, "termorretratil_id", None)),
            ("silfoscoper_id", "solda", "Vareta de solda", getattr(mat, "material_solda_id", None)),
        ]

        for chave_post, contexto, rotulo, atual_id in verificacoes:
            if chave_post not in dados:
                continue
            val = dados.get(chave_post)
            if val in ("", "-1", None):
                continue
            campo_tec = mapa_campo_sim.get(chave_post, "")
            app_sim = obter_aplicacao_por_campo(campo_tec, familia_construtiva=fam_sim) if campo_tec else ""
            _, erro_mat = validar_material_para_contexto(
                val,
                contexto,
                atual_id=atual_id,
                rotulo_campo=rotulo,
                tipo_fita_isolante=tipo_fita_principal if chave_post == "iso_principal_id" else None,
                aplicacao=app_sim or None,
                processo=proc_efetivo_sim,
            )
            if erro_mat:
                erros[chave_post] = erro_mat

        if "lote" in dados:
            _, erros_lote = self.validar_lote(dados.get("lote"))
            erros.update(erros_lote)

        return erros

    def _obter_isolacao_validada(
        self,
        chave_sessao: str,
        obj_padrao,
        sem_adesivo_obrigatorio: bool,
        selecoes_legadas: dict,
    ):
        """
        Resolve o objeto de isolação da sessão ou do cadastro da máquina por tipo concreto,
        sem rejeição por finalidade. Preserva aviso legado apenas se um registro salvo
        violar requisito técnico explícito (ex.: adesivado em proteção sem adesivo).
        """
        sim = self.simulacao.ler()
        if chave_sessao in sim:
            val = sim[chave_sessao]
            if val in ("", "-1", None):
                return None
            try:
                pk = int(str(val).strip())
            except (TypeError, ValueError):
                return None
            obj = Isolacao.objects.filter(pk=pk).first()
        else:
            obj = obj_padrao

        if obj is None:
            return None

        if sem_adesivo_obrigatorio and getattr(obj, "adesivado", None) is True:
            selecoes_legadas[chave_sessao] = {
                "id": obj.id,
                "codigo": getattr(obj, "codigo_material", "") or "",
                "nome": obj.nome,
                "finalidades": [],
                "mensagem": "Armalon sem adesivo: o material salvo atualmente está marcado como adesivado e precisa ser substituído.",
            }
            return None

        return obj

    def _montar_overrides(self) -> tuple[dict, dict]:
        if not self.maquina:
            return {}, {}

        mat_topo, mat_fundo, mat = self._obter_materiais_por_posicao()
        geom = getattr(self.maquina, "dados_geometricos", None)
        sim = self.simulacao.ler()
        cond_fundo = self._obter_obj_ou_padrao(Condutor, "condutor_fundo_id", getattr(mat_fundo, "condutor", None))
        cond_topo = self._obter_obj_ou_padrao(
            Condutor,
            "condutor_topo_id",
            getattr(mat_topo, "condutor", None) or getattr(mat_topo, "condutor_topo", None) or cond_fundo,
        )

        selecoes_legadas: dict = {}
        iso_principal = self._obter_isolacao_validada(
            "iso_principal_id",
            getattr(mat, "isolacao_principal", None),
            False,
            selecoes_legadas,
        )
        if self.eh_multiespiras():
            iso_panqueca = self._obter_isolacao_validada(
                "iso_panqueca_id",
                getattr(mat, "isolacao_panqueca", None),
                False,
                selecoes_legadas,
            )
            iso_espiras = self._obter_isolacao_validada(
                "iso_espiras_id",
                getattr(mat, "isolacao_condutores", None),
                False,
                selecoes_legadas,
            )
            iso_condutores = None
        else:
            if "iso_condutores_id" in sim:
                iso_condutores = self._obter_isolacao_validada(
                    "iso_condutores_id",
                    getattr(mat, "isolacao_condutores", None),
                    False,
                    selecoes_legadas,
                )
                definir_override_iso_condutores = True
            else:
                mat_topo_iso = getattr(mat_topo, "isolacao_condutores", None) if mat_topo is not None else None
                mat_fundo_iso = getattr(mat_fundo, "isolacao_condutores", None) if mat_fundo is not None else None
                if (
                    mat_topo_iso is not None
                    and mat_fundo_iso is not None
                    and getattr(mat_topo_iso, "pk", None) != getattr(mat_fundo_iso, "pk", None)
                ):
                    iso_condutores = self._obter_isolacao_validada(
                        "iso_condutores_id",
                        mat_topo_iso,
                        False,
                        selecoes_legadas,
                    )
                    # Preserva materiais distintos de fundo e topo quando não há simulação ativa
                    definir_override_iso_condutores = False
                else:
                    iso_condutores = self._obter_isolacao_validada(
                        "iso_condutores_id",
                        getattr(mat, "isolacao_condutores", None),
                        False,
                        selecoes_legadas,
                    )
                    definir_override_iso_condutores = True
            iso_panqueca = None
            iso_espiras = None

        armalon_adesivado = self._obter_isolacao_validada(
            "armalon_adesivado_id",
            getattr(mat, "isolacao_antiaderente", None),
            False,
            selecoes_legadas,
        )
        protecao_sem_adesivo = self._obter_isolacao_validada(
            "protecao_forma_sem_adesivo_id",
            getattr(mat, "protecao_forma_sem_adesivo", None),
            True,
            selecoes_legadas,
        )

        overrides = {
            "condutor_fundo": cond_fundo,
            "condutor_topo": cond_topo,
            "iso_panqueca": iso_panqueca,
            "iso_espiras": iso_espiras,
            **({"iso_condutores": iso_condutores} if (self.eh_multiespiras() or definir_override_iso_condutores) else {}),
            "iso_principal": iso_principal,
            "armalon_adesivado": armalon_adesivado,
            "protecao_forma_sem_adesivo": protecao_sem_adesivo,
            "fita_condutiva": self._obter_obj_ou_padrao(Fita, "fita_condutiva_id", getattr(mat, "fita_condutiva", None)),
            "fita_semicondutiva": self._obter_obj_ou_padrao(Fita, "fita_semicondutiva_id", getattr(mat, "fita_semicondutiva", None)),
            "fita_fibra_vidro": self._obter_obj_ou_padrao(
                Fita,
                "fita_fibra_vidro_id",
                getattr(mat, "cadarco_fibra_vidro", None) or getattr(mat, "fita_acabamento", None),
            ),
            "verniz_condutivo": self._obter_obj_ou_padrao(ResinaVerniz, "verniz_condutivo_id", getattr(mat, "verniz_condutivo", None)),
            "consolidacao_condutores": self._obter_obj_ou_padrao(ResinaVerniz, "consolidacao_condutores_id", getattr(mat, "consolidacao_condutores", None)),
            "resina_cy": self._obter_obj_ou_padrao(ResinaVerniz, "resina_cy_id", getattr(mat, "resina_impregnacao", None)),
            "resina_f": self._obter_obj_ou_padrao(ResinaVerniz, "resina_f_id", getattr(mat, "resina_acabamento", None)),
            "tinta_acabamento": self._obter_obj_ou_padrao(ResinaVerniz, "tinta_acabamento_id", getattr(mat, "tinta_acabamento", None)),
            "massa_condutiva": self._obter_obj_ou_padrao(ResinaVerniz, "massa_condutiva_id", getattr(mat, "massa_condutiva", None)),
            "termoretratil": self._obter_obj_ou_padrao(Termorretratil, "termoretratil_id", getattr(mat, "termorretratil", None)),
            "silfoscoper": self._obter_obj_ou_padrao(MaterialSolda, "silfoscoper_id", getattr(mat, "material_solda", None)),
        }

        folga_sim = self._parse_decimal(sim.get("folga_ranhura_mm"))
        if folga_sim is not None:
            overrides["folga_ranhura_mm"] = folga_sim
        elif geom and geom.folga_ranhura is not None:
            overrides["folga_ranhura_mm"] = geom.folga_ranhura

        for chave_param in (
            "coeficiente_seguranca",
            "sobreposicao_iso_principal_pct",
            "sobreposicao_iso_panqueca_pct",
            "sobreposicao_semicondutiva_pct",
            "comprimento_semicondutiva_cabeceira_mm",
            "sobreposicao_fibra_vidro_pct",
        ):
            val_param = self._parse_decimal(sim.get(chave_param))
            if val_param is not None:
                overrides[chave_param] = val_param

        if "processo_impregnacao" in sim:
            overrides["processo_impregnacao"] = str(sim.get("processo_impregnacao") or "").strip()

        return overrides, selecoes_legadas

    def compilar(self, overrides: dict | None = None) -> dict | None:
        if not self.maquina:
            return None
        if overrides is None:
            overrides, _ = self._montar_overrides()
        sim = self.simulacao.ler()
        lote_sessao = sim.get("lote") if isinstance(sim.get("lote"), dict) else None
        return CompiladorCalculos(
            maquina=self.maquina,
            overrides=overrides,
            politica_rolos_fita=POLITICA_ROLOS_PERDA_FIXA,
            lote=lote_sessao,
        ).executar()

    def contexto_base(self) -> dict:
        overrides, selecoes_legadas = self._montar_overrides()
        calculos = self.compilar(overrides=overrides)
        _, _, mat = self._obter_materiais_por_posicao()

        isolacoes_ativas = list(queryset_elegivel_contexto("isolacao"))
        fitas_ativas = list(queryset_elegivel_contexto("fita"))
        opcoes_isolacao_principal = isolacoes_ativas
        opcoes_isolacao_secundaria = isolacoes_ativas
        opcoes_isolacao_espiras = isolacoes_ativas
        opcoes_armalon_adesivado = isolacoes_ativas
        opcoes_armalon_sem_adesivo = [
            iso for iso in isolacoes_ativas if getattr(iso, "adesivado", None) is not True
        ]
        opcoes_fita_condutiva = fitas_ativas
        opcoes_fita_semicondutiva = fitas_ativas
        opcoes_fita_fibra_vidro = fitas_ativas

        sim_sessao = self.simulacao.ler()
        tem_simulacao_ativa = bool(sim_sessao)
        estator = getattr(self.maquina, "dados_estator", None) if self.maquina else None
        barras_iguais_estator = bool(getattr(estator, "barras_topo_fundo_iguais", True))
        processo_impregnacao_atual = (
            str(overrides["processo_impregnacao"])
            if "processo_impregnacao" in overrides
            else str(getattr(estator, "processo_impregnacao", "") or "")
        )
        impregnacao_politica = (
            calculos.get("impregnacao")
            if isinstance(calculos, dict) and isinstance(calculos.get("impregnacao"), dict)
            else resolver_politica_impregnacao(
                getattr(self.maquina, "tensao_v", None) if self.maquina else None,
                processo_salvo=processo_impregnacao_atual,
            )
        )

        return {
            "ordens": self.ordens,
            "ordem_selecionada": self.ordem_selecionada,
            "maquina": self.maquina,
            "secao": self.secao,
            "calculos": calculos,
            "impregnacao": impregnacao_politica,
            "processo_impregnacao": processo_impregnacao_atual,
            "overrides": overrides,
            "selecoes_legadas": selecoes_legadas,
            "eh_multiespiras": self.eh_multiespiras(),
            "tem_simulacao_ativa": tem_simulacao_ativa,
            "barras_iguais_estator": barras_iguais_estator,
            "coeficiente_seguranca": overrides.get("coeficiente_seguranca") or getattr(mat, "coeficiente_seguranca_bobinas", Decimal("1.10")),
            "folga_ran": overrides.get("folga_ranhura_mm", Decimal("0")),
            "sobreposicao": overrides.get("sobreposicao_iso_principal_pct") or getattr(mat, "sobreposicao_iso_principal", Decimal("50")),
            "sobreposicao_panqueca": overrides.get("sobreposicao_iso_panqueca_pct") or getattr(mat, "sobreposicao_iso_panqueca", Decimal("50")),
            "sobreposicao_semicondutiva": overrides.get("sobreposicao_semicondutiva_pct") or getattr(mat, "sobreposicao_semicondutiva", Decimal("50")),
            "comp_semicondutiva_cab": overrides.get("comprimento_semicondutiva_cabeceira_mm") or getattr(mat, "comprimento_semicondutiva_cabeceira_mm", Decimal("200")),
            "sobreposicao_fibra_vidro": overrides.get("sobreposicao_fibra_vidro_pct") or getattr(mat, "sobreposicao_fibra_vidro", Decimal("30")),
            # Catálogos para os selects de simulação (filtrados por tipo concreto e requisitos técnicos)
            "opcoes_condutor": list(queryset_elegivel_contexto("condutor")),
            "opcoes_isolacao_principal": opcoes_isolacao_principal,
            "opcoes_isolacao_secundaria": opcoes_isolacao_secundaria,
            "opcoes_isolacao_espiras": opcoes_isolacao_espiras,
            "opcoes_armalon_adesivado": opcoes_armalon_adesivado,
            "opcoes_armalon_sem_adesivo": opcoes_armalon_sem_adesivo,
            "opcoes_fita_condutiva": opcoes_fita_condutiva,
            "opcoes_fita_semicondutiva": opcoes_fita_semicondutiva,
            "opcoes_fita_fibra_vidro": opcoes_fita_fibra_vidro,
            "opcoes_vernizes": list(queryset_elegivel_contexto("resina_verniz")),
            "opcoes_termoretratil": list(queryset_elegivel_contexto("termorretratil")),
            "opcoes_solda": list(queryset_elegivel_contexto("solda")),
        }

    @staticmethod
    def _parse_decimal(valor, default=None):
        if valor is None:
            return default
        texto = str(valor).strip().replace(",", ".")
        if texto == "":
            return default
        try:
            return Decimal(texto)
        except InvalidOperation:
            return default