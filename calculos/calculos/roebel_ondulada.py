from decimal import Decimal, ROUND_CEILING
import math

from .armalon import calcular_manta_antiaderente
from .isolacao_entre_colunas import calcular_isolacao_entre_colunas
from .isolacao_principal import calcular_aplicacao_isolacao_principal
from .isolacao_transposicao import calcular_isolacao_transposicao
from .massa_isolacao import anexar_massa_isolacao, obter_metros_por_kg_isolacao
from .pendencias_material import referencia_cadastro_material
from .quimicos import (
    explodir_componentes_quimico,
    explodir_componentes_quimico_detalhado,
)
from .rolos_fita import (
    POLITICA_ROLOS_PADRAO,
    POLITICA_ROLOS_PERDA_FIXA,
    calcular_rolos_fita_com_perda,
    chave_material_fita,
)


class BarraRoebelOndulada:
    """
    Cálculo completo de dimensionamento geométrico e lista de materiais (BOM)
    para Barra Roebel Ondulada (2 colunas fixas), com validação de pré-requisitos
    e rastreamento de informações faltantes por item.
    """

    COLUNAS_FIXAS = 2

    def __init__(
        self,
        dados_estator: dict,
        dados_geometricos: dict,
        dados_croqui: dict,
        condutor,
        iso_condutores=None,
        iso_principal=None,
        consolidacao_condutores=None,  # Ex.: ResinaVerniz
        fita_condutiva=None,
        fita_semicondutiva=None,
        fita_fibra_vidro=None,
        armalon_adesivado=None,
        termoretratil=None,
        verniz_condutivo=None,
        resina_cy=None,
        resina_f=None,
        silfoscoper=None,
        massa_condutiva=None,
        isolacao_entre_colunas=None,
        tipo_construcao: str = "simples",
        comprimento_transposicao_mm=None,
        n_transposicao=None,
        parametros: dict | None = None,
        protecao_forma_sem_adesivo=None,
        tinta_acabamento=None,
        lamina_solda=None,
        altura_feixe_entre_colunas_mm=None,
        fonte_altura_entre_colunas: str = "geometria_roebel",
        processo_impregnacao: str = "",
        tensao_v=None,
        politica_impregnacao: dict | None = None,
        iso_principal_cabeceira=None,
    ):
        self.dados_estator = dados_estator or {}
        self.dados_geometricos = dados_geometricos or {}
        self.dados_croqui = dados_croqui or {}
        self.parametros = parametros or {}
        self.politica_rolos_fita = str(self.parametros.get("politica_rolos_fita") or POLITICA_ROLOS_PADRAO)
        self.processo_impregnacao = str(processo_impregnacao or "").strip()
        self.tensao_v = tensao_v
        self.politica_impregnacao = politica_impregnacao

        # Lista estruturada de alertas/pendências para exibição na tela
        self.pendencias: list[dict] = []

        # Materiais selecionados (aceita Model Django ou dict)
        self.condutor = condutor
        self.iso_condutores = iso_condutores
        self.iso_entre_colunas = isolacao_entre_colunas
        self._altura_feixe_entre_colunas_override = altura_feixe_entre_colunas_mm
        self._fonte_altura_entre_colunas = fonte_altura_entre_colunas or "geometria_roebel"
        self.tipo_construcao = tipo_construcao or "simples"
        self._comprimento_transposicao_mm_origem = comprimento_transposicao_mm
        self._n_transposicao_origem = n_transposicao
        self.comprimento_transposicao_mm = None
        self.n_transposicao = None
        self._transposicao_valida = True
        self.iso_principal = iso_principal
        self.iso_principal_cabeceira = (
            iso_principal_cabeceira
            if iso_principal_cabeceira is not None
            and chave_material_fita(iso_principal_cabeceira) != chave_material_fita(iso_principal)
            else None
        )
        self.consolidacao_condutores = consolidacao_condutores
        self.fita_condutiva = fita_condutiva
        self.fita_semicondutiva = fita_semicondutiva
        self.fita_fibra_vidro = fita_fibra_vidro
        self.armalon_adesivado = armalon_adesivado
        self.protecao_forma_sem_adesivo = protecao_forma_sem_adesivo
        self.tinta_acabamento = tinta_acabamento
        self.lamina_solda = lamina_solda
        self.termoretratil = termoretratil
        self.verniz_condutivo = verniz_condutivo
        self.resina_cy = resina_cy
        self.resina_f = resina_f
        self.silfoscoper = silfoscoper
        self.massa_condutiva = massa_condutiva

        # 1. Parâmetros gerais e margem de segurança
        self.n_barras = int(
            self.dados_estator.get("numero_barras")
            or self.dados_estator.get("numero_bobinas")
            or 0
        )
        self.n_condutores = int(
            self.dados_estator.get("numero_condutores_barra")
            or self.dados_estator.get("numero_condutores_por_espira")
            or 0
        )
        self.ranhura_largura_mm = self._dec(self.dados_geometricos.get("ranhura_b"))
        self.ranhura_altura_mm = self._dec(self.dados_geometricos.get("ranhura_c"))
        self.folga_ranhura_mm = self._dec(self.parametros.get("folga_ranhura_mm", "0"))

        margem_pct = self._dec(self.parametros.get("margem_seguranca_pct", "10"))
        self.fator_margem = Decimal("1") + (margem_pct / Decimal("100"))

        # 2. Cotas do croqui (mm)
        self.L = self._dec(self.dados_croqui.get("L") or self.dados_croqui.get("croqui_k"))
        self.A = self._dec(self.dados_croqui.get("A") or self.dados_croqui.get("croqui_j"))
        self.B = self._dec(self.dados_croqui.get("B") or self.dados_croqui.get("croqui_l"))
        self.C = self._dec(self.dados_croqui.get("C") or self.dados_croqui.get("croqui_ponta_a", 0))
        self.D = self._dec(self.dados_croqui.get("D") or self.dados_croqui.get("croqui_ponta_b", 0))

        self.comprimento_parte_reta_mm = self.L
        self.comprimento_cabeceiras_mm = self.A + self.B
        self.comprimento_isolado_mm = self.L + self.A + self.B
        self.comprimento_total_cobre_mm = self.L + self.A + self.B + self.C + self.D

        # Executa todos os cálculos com verificação de dependências
        self._calcular_cobre()
        self._calcular_geometria_barra()
        self._calcular_isolacao_entre_colunas()
        self._calcular_isolacao_transposicao()
        self._calcular_isolacao_principal()
        self._calcular_fita_condutiva()
        self._calcular_fita_semicondutiva()
        self._calcular_fita_fibra_vidro()
        self._calcular_armalon()
        self._calcular_protecao_forma_sem_adesivo()
        self._calcular_termoretratil()
        self._calcular_quimicos_e_solda()

    # ==========================================================================
    # HELPERS E VALIDAÇÃO DE DADOS
    # ==========================================================================
    @staticmethod
    def _dec(valor, default="0") -> Decimal:
        if valor is None or valor == "":
            return Decimal(default)
        if isinstance(valor, Decimal):
            return valor
        return Decimal(str(valor))

    @classmethod
    def _get_attr(cls, obj, campo: str, default=None):
        if obj is None:
            return default
        if isinstance(obj, dict):
            return obj.get(campo, default)
        return getattr(obj, campo, default)

    @staticmethod
    def _ceil_int(valor: Decimal) -> int:
        if valor <= 0:
            return 0
        return int(valor.to_integral_value(rounding=ROUND_CEILING))

    def _com_margem(self, valor: Decimal) -> Decimal:
        return valor * self.fator_margem

    def _registrar_pendencia(
        self,
        item: str,
        motivo: str,
        tipo: str = "erro",
        cadastro_material: dict | None = None,
    ):
        """
        Registra uma pendência técnica para exibir ao usuário.
        tipo: 'erro' (impede o cálculo do item) | 'aviso' (cálculo parcial, ex.: sem rolos)
        """
        pendencia: dict = {
            "item": item,
            "motivo": motivo,
            "tipo": tipo,
        }
        if cadastro_material:
            pendencia["cadastro_material"] = cadastro_material
        self.pendencias.append(pendencia)

    def _validar_material_e_campos(
        self,
        nome_item: str,
        material,
        campos_obrigatorios: list[tuple[str, str]],
        campos_opcionais_aviso: list[tuple[str, str]] | None = None,
    ) -> tuple[bool, str | None]:
        """
        Verifica se o material foi selecionado e se os atributos técnicos obrigatórios
        são maiores que zero. Retorna (valido, mensagem_erro).
        """
        if material is None:
            msg = f"Material não selecionado no orçamento. Não é possível calcular {nome_item}."
            self._registrar_pendencia(nome_item, msg, tipo="erro")
            return False, msg

        faltantes_pares = []
        for campo, rotulo in campos_obrigatorios:
            val = self._dec(self._get_attr(material, campo))
            if val <= 0:
                faltantes_pares.append((campo, rotulo))

        if faltantes_pares:
            nome_mat = self._get_attr(material, "nome", nome_item)
            rotulos = [rotulo for _, rotulo in faltantes_pares]
            msg = (
                f"O material '{nome_mat}' não possui {', '.join(rotulos)} cadastrado(s). "
                f"Não é possível calcular {nome_item}."
            )
            self._registrar_pendencia(
                nome_item,
                msg,
                tipo="erro",
                cadastro_material=referencia_cadastro_material(
                    material, [campo for campo, _ in faltantes_pares]
                ),
            )
            return False, msg

        if campos_opcionais_aviso:
            avisos_pares = []
            for campo, rotulo in campos_opcionais_aviso:
                val = self._dec(self._get_attr(material, campo))
                if val <= 0:
                    avisos_pares.append((campo, rotulo))
            if avisos_pares:
                nome_mat = self._get_attr(material, "nome", nome_item)
                rotulos = [rotulo for _, rotulo in avisos_pares]
                self._registrar_pendencia(
                    nome_item,
                    f"'{nome_mat}' está sem {', '.join(rotulos)} no cadastro (quantidade de rolos/embalagens não calculada).",
                    tipo="aviso",
                    cadastro_material=referencia_cadastro_material(
                        material, [campo for campo, _ in avisos_pares]
                    ),
                )

        return True, None

    def _explodir_sistema_componentes(self, material_quimico, kg_total: Decimal, kg_total_margem: Decimal) -> list[dict]:
        return explodir_componentes_quimico(material_quimico, kg_total, kg_total_margem)

    def _explodir_sistema_componentes_detalhado(
        self,
        nome_item: str,
        material_quimico,
        kg_total: Decimal,
        kg_total_margem: Decimal,
    ) -> dict:
        det = explodir_componentes_quimico_detalhado(material_quimico, kg_total, kg_total_margem)
        if det.get("componentes_pendentes") and det.get("motivo_pendencia"):
            self._registrar_pendencia(nome_item, det["motivo_pendencia"], tipo="aviso")
        return det

    # ==========================================================================
    # 1. COBRE (Área, Comprimento e Peso)
    # ==========================================================================
    def _calcular_cobre(self):
        forma = self._get_attr(self.condutor, "forma", "retangular")
        if forma == "redondo":
            campos_req = [("diametro_mm", "Diâmetro cobre nu (mm)")]
        elif forma == "quadrado":
            campos_req = [("lado_mm", "Lado cobre nu (mm)")]
        else:
            campos_req = [
                ("largura_mm", "Largura cobre nu (mm)"),
                ("altura_mm", "Altura cobre nu (mm)"),
            ]

        valido, erro = self._validar_material_e_campos("Peso do Cobre", self.condutor, campos_req)
        if not valido or self.n_condutores <= 0 or self.comprimento_total_cobre_mm <= 0:
            if valido and (self.n_condutores <= 0 or self.comprimento_total_cobre_mm <= 0):
                erro = "Número de condutores ou cotas (L+A+B+C+D) não informados. Não é possível calcular o peso do cobre."
                self._registrar_pendencia("Peso do Cobre", erro, tipo="erro")
            self.area_condutor_mm2 = Decimal("0")
            self.area_total_cobre_barra_mm2 = Decimal("0")
            self.peso_cobre_barra_kg = Decimal("0")
            self.peso_cobre_barra_margem_kg = Decimal("0")
            self.peso_cobre_total_kg = Decimal("0")
            self.peso_cobre_total_margem_kg = Decimal("0")
            self.resultado_cobre = {"calculavel": False, "motivo_indisponivel": erro}
            return

        from calculos.services.parametros_service import obter_parametro_calculo
        dens_padrao = obter_parametro_calculo("densidade_cobre_padrao_kg_m3", Decimal("8960"))
        densidade = self._dec(self._get_attr(self.condutor, "densidade_kg_m3"), dens_padrao)
        if forma == "redondo":
            d = self._dec(self._get_attr(self.condutor, "diametro_mm"))
            area_cond_mm2 = Decimal(str(math.pi)) * ((d / Decimal("2")) ** 2)
        elif forma == "quadrado":
            lado = self._dec(self._get_attr(self.condutor, "lado_mm"))
            area_cond_mm2 = lado ** 2
        else:
            b = self._dec(self._get_attr(self.condutor, "largura_mm"))
            h = self._dec(self._get_attr(self.condutor, "altura_mm"))
            area_cond_mm2 = b * h

        self.area_condutor_mm2 = area_cond_mm2
        self.area_total_cobre_barra_mm2 = area_cond_mm2 * Decimal(self.n_condutores)

        volume_barra_m3 = self.area_total_cobre_barra_mm2 * self.comprimento_total_cobre_mm * Decimal("1e-9")
        self.peso_cobre_barra_kg = volume_barra_m3 * densidade
        self.peso_cobre_barra_margem_kg = self._com_margem(self.peso_cobre_barra_kg)

        self.peso_cobre_total_kg = self.peso_cobre_barra_kg * Decimal(self.n_barras)
        self.peso_cobre_total_margem_kg = self._com_margem(self.peso_cobre_total_kg)
        self.resultado_cobre = {
            "calculavel": True,
            "motivo_indisponivel": None,
            "area_condutor_mm2": self.area_condutor_mm2,
            "area_total_barra_mm2": self.area_total_cobre_barra_mm2,
            "peso_barra_kg": self.peso_cobre_barra_kg,
            "peso_barra_margem_kg": self.peso_cobre_barra_margem_kg,
            "peso_total_kg": self.peso_cobre_total_kg,
            "peso_total_margem_kg": self.peso_cobre_total_margem_kg,
        }

    # ==========================================================================
    # 2. GEOMETRIA DA BARRA (Pré-requisito para todas as fitas e Armalon)
    # ==========================================================================
    def _calcular_geometria_barra(self):
        self.geometria_valida = False
        self.motivo_geometria_invalida = None

        valido_cond, erro_cond = self._validar_material_e_campos(
            "Geometria da Barra / Isolação",
            self.condutor,
            [
                ("largura_isolacao_mm", "Largura com isolação (mm)"),
                ("altura_isolacao_mm", "Altura com isolação (mm)"),
            ],
        )

        # Verifica também se a Isolação de Condutores (transposição) foi informada
        if self.iso_condutores is None:
            self._registrar_pendencia(
                "Isolação Condutores (Transposição)",
                "Material 'Isolação Condutores' não selecionado (assumido 0 mm de espessura na transposição).",
                tipo="aviso",
            )
        elif self._dec(self._get_attr(self.iso_condutores, "espessura_mm")) <= 0:
            self._registrar_pendencia(
                "Isolação Condutores (Transposição)",
                f"'{self._get_attr(self.iso_condutores, 'nome')}' está sem 'Espessura (mm)' cadastrada.",
                tipo="aviso",
                cadastro_material=referencia_cadastro_material(
                    self.iso_condutores, ["espessura_mm"]
                ),
            )

        esp_iso_transposicao = self._dec(self._get_attr(self.iso_condutores, "espessura_mm"))
        esp_iso_colunas = self._dec(self._get_attr(self.iso_entre_colunas, "espessura_mm"))
        transposicao_sem_espessura = self.iso_condutores is not None and esp_iso_transposicao <= 0
        colunas_sem_espessura = self.iso_entre_colunas is not None and esp_iso_colunas <= 0
        distribuicao_invalida = (
            self.n_condutores <= 0
            or self.n_condutores % 2 != 0
            or (self.tipo_construcao == "dupla" and self.n_condutores < 4)
            or self.tipo_construcao not in ("simples", "dupla")
        )
        if (
            not valido_cond
            or distribuicao_invalida
            or transposicao_sem_espessura
            or colunas_sem_espessura
            or self.ranhura_largura_mm <= 0
        ):
            self.motivo_geometria_invalida = (
                erro_cond
                or "Dados insuficientes da ranhura (Largura B) ou nº de condutores para calcular seção e perímetro da barra."
            )
            cadastro_geom = None
            if distribuicao_invalida:
                self.motivo_geometria_invalida = "A distribuicao Roebel exige N par; a variante dupla exige N >= 4."
            elif transposicao_sem_espessura:
                self.motivo_geometria_invalida = "O material de transposição selecionado precisa ter espessura positiva cadastrada."
            elif colunas_sem_espessura:
                self.motivo_geometria_invalida = "O material entre colunas selecionado precisa ter espessura positiva cadastrada."
                cadastro_geom = referencia_cadastro_material(
                    self.iso_entre_colunas, ["espessura_mm"]
                )
            if valido_cond:
                self._registrar_pendencia(
                    "Geometria da Barra",
                    self.motivo_geometria_invalida,
                    tipo="erro",
                    cadastro_material=cadastro_geom,
                )

            self.n_colunas = self.COLUNAS_FIXAS
            self.n_linhas_base = Decimal("0")
            self.largura_feixe_mm = Decimal("0")
            self.parede_isolacao_mm = Decimal("0")
            self.altura_feixe_cabeceira_mm = Decimal("0")
            self.altura_feixe_reta_mm = Decimal("0")
            self.largura_barra_isolada_mm = Decimal("0")
            self.altura_barra_isolada_cabeceira_mm = Decimal("0")
            self.altura_barra_isolada_reta_mm = Decimal("0")
            self.espaco_calco_ranhura_mm = Decimal("0")
            self.perimetro_int_cabeceira_mm = Decimal("0")
            self.perimetro_ext_cabeceira_mm = Decimal("0")
            self.perimetro_med_cabeceira_mm = Decimal("0")
            self.perimetro_int_reta_mm = Decimal("0")
            self.perimetro_ext_reta_mm = Decimal("0")
            self.perimetro_med_reta_mm = Decimal("0")
            self.largura_media_mm = Decimal("0")
            self.altura_media_cabeceira_mm = Decimal("0")
            self.altura_media_reta_mm = Decimal("0")
            return

        b_cond_iso = self._dec(self._get_attr(self.condutor, "largura_isolacao_mm"))
        h_cond_iso = self._dec(self._get_attr(self.condutor, "altura_isolacao_mm"))
        self.n_colunas = self.COLUNAS_FIXAS
        self.n_linhas_base = Decimal(self.n_condutores) / Decimal(self.n_colunas)
        self.largura_feixe_mm = (
            Decimal(self.n_colunas) * b_cond_iso + max(Decimal("0"), esp_iso_colunas)
        )

        self.parede_isolacao_mm = (
            self.ranhura_largura_mm - self.largura_feixe_mm - self.folga_ranhura_mm
        ) / Decimal("2")

        if self.parede_isolacao_mm <= 0:
            self.motivo_geometria_invalida = (
                f"Largura do feixe ({self.largura_feixe_mm} mm) + folga ({self.folga_ranhura_mm} mm) "
                f"excede a largura da ranhura ({self.ranhura_largura_mm} mm)."
            )
            self._registrar_pendencia("Parede de Isolação", self.motivo_geometria_invalida, tipo="erro")
            self.parede_isolacao_mm = Decimal("0")

        self.altura_feixe_cabeceira_mm = self.n_linhas_base * h_cond_iso
        self.espessura_transposicao_mm = esp_iso_transposicao
        self.espessura_entre_colunas_mm = max(Decimal("0"), esp_iso_colunas)
        self.largura_condutor_isolado_mm = b_cond_iso
        self.altura_condutor_isolado_mm = h_cond_iso
        self.altura_feixe_reta_simples_mm = (
            self.altura_feixe_cabeceira_mm
            + h_cond_iso
            + (Decimal("2") * esp_iso_transposicao)
        )
        self.altura_feixe_reta_mm = self.altura_feixe_reta_simples_mm
        if self.tipo_construcao == "dupla":
            self.altura_feixe_reta_mm += h_cond_iso + (Decimal("2") * esp_iso_transposicao)

        self.largura_barra_isolada_mm = self.largura_feixe_mm + (Decimal("2") * self.parede_isolacao_mm)
        self.altura_barra_isolada_cabeceira_mm = self.altura_feixe_cabeceira_mm + (Decimal("2") * self.parede_isolacao_mm)
        self.altura_barra_isolada_reta_mm = self.altura_feixe_reta_mm + (Decimal("2") * self.parede_isolacao_mm)
        self.largura_media_mm = (self.largura_feixe_mm + self.largura_barra_isolada_mm) / Decimal("2")
        self.altura_media_cabeceira_mm = (self.altura_feixe_cabeceira_mm + self.altura_barra_isolada_cabeceira_mm) / Decimal("2")
        self.altura_media_reta_mm = (self.altura_feixe_reta_mm + self.altura_barra_isolada_reta_mm) / Decimal("2")

        if self.ranhura_altura_mm > 0:
            self.espaco_calco_ranhura_mm = self.ranhura_altura_mm - (Decimal("2") * self.altura_barra_isolada_reta_mm)
        else:
            self.espaco_calco_ranhura_mm = Decimal("0")

        self.perimetro_int_cabeceira_mm = Decimal("2") * (self.altura_feixe_cabeceira_mm + self.largura_feixe_mm)
        self.perimetro_ext_cabeceira_mm = Decimal("2") * (self.altura_barra_isolada_cabeceira_mm + self.largura_barra_isolada_mm)
        self.perimetro_med_cabeceira_mm = (self.perimetro_int_cabeceira_mm + self.perimetro_ext_cabeceira_mm) / Decimal("2")

        self.perimetro_int_reta_mm = Decimal("2") * (self.altura_feixe_reta_mm + self.largura_feixe_mm)
        self.perimetro_ext_reta_mm = Decimal("2") * (self.altura_barra_isolada_reta_mm + self.largura_barra_isolada_mm)
        self.perimetro_med_reta_mm = (self.perimetro_int_reta_mm + self.perimetro_ext_reta_mm) / Decimal("2")

        self.geometria_valida = True

    # ==========================================================================
    # HELPER DE FITAS HELICOIDAIS COM VERIFICAÇÃO
    # ==========================================================================
    @staticmethod
    def _resultado_fita_indisponivel(motivo: str) -> dict:
        return {
            "calculavel": False,
            "motivo_indisponivel": motivo,
            "voltas_barra": 0,
            "camadas": Decimal("0"),
            "sobreposicao_pct": Decimal("0"),
            "metros_barra": Decimal("0"),
            "metros_barra_margem": Decimal("0"),
            "metros_total": Decimal("0"),
            "metros_total_margem": Decimal("0"),
            "rolos_barra": 0,
            "rolos_barra_margem": 0,
            "rolos_total": 0,
            "rolos_total_margem": 0,
        }

    def _calcular_aplicacao_fita(
        self,
        nome_item: str,
        fita,
        sobreposicao_pct: Decimal,
        n_camadas: Decimal,
        trechos: list[tuple[Decimal, Decimal]],
        exigir_espessura: bool = False,
    ) -> dict:
        if not self.geometria_valida:
            msg = f"Não é possível calcular {nome_item}: {self.motivo_geometria_invalida}"
            return self._resultado_fita_indisponivel(msg)

        campos_req = [("largura_mm", "Largura (mm)")]
        if exigir_espessura:
            campos_req.append(("espessura_mm", "Espessura (mm)"))

        usa_massa_kg = obter_metros_por_kg_isolacao(fita) is not None
        valido, erro = self._validar_material_e_campos(
            nome_item,
            fita,
            campos_obrigatorios=campos_req,
            campos_opcionais_aviso=None if usa_massa_kg else [("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        if not valido:
            return self._resultado_fita_indisponivel(erro)

        largura_fita_mm = self._dec(self._get_attr(fita, "largura_mm"))
        comprimento_rolo_m = self._dec(self._get_attr(fita, "comprimento_rolo_m"))
        sobreposicao = sobreposicao_pct / Decimal("100")
        passo_mm = (Decimal("1") - sobreposicao) * largura_fita_mm

        if passo_mm <= 0:
            msg = f"Sobreposição ({sobreposicao_pct}%) inválida para {nome_item}."
            self._registrar_pendencia(nome_item, msg, tipo="erro")
            return self._resultado_fita_indisponivel(msg)

        voltas_totais_exact = Decimal("0")
        comprimento_fita_mm = Decimal("0")

        for comp_trecho_mm, perimetro_mm in trechos:
            if comp_trecho_mm > 0 and perimetro_mm > 0:
                voltas_trecho = comp_trecho_mm / passo_mm
                voltas_totais_exact += voltas_trecho
                comprimento_fita_mm += voltas_trecho * perimetro_mm * n_camadas

        metros_barra = comprimento_fita_mm / Decimal("1000")
        metros_barra_margem = self._com_margem(metros_barra)
        metros_total = metros_barra * Decimal(self.n_barras)
        metros_total_margem = self._com_margem(metros_total)

        if comprimento_rolo_m > 0:
            rolos_barra = self._ceil_int(metros_barra / comprimento_rolo_m)
            rolos_barra_margem = self._ceil_int(metros_barra_margem / comprimento_rolo_m)
            rolos_total = self._ceil_int(metros_total / comprimento_rolo_m)
            rolos_total_margem = self._ceil_int(metros_total_margem / comprimento_rolo_m)
        else:
            rolos_barra = rolos_barra_margem = rolos_total = rolos_total_margem = 0

        campos_politica: dict = {}
        if self.politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA:
            calc_rolos = calcular_rolos_fita_com_perda(
                metros_total=metros_total,
                metros_total_margem=metros_total_margem,
                quantidade_pecas=self.n_barras,
                comprimento_rolo_m=comprimento_rolo_m,
            )
            rolos_total = calc_rolos["rolos_total"]
            rolos_total_margem = calc_rolos["rolos_total_margem"]
            campos_politica = {
                "politica_rolos": calc_rolos["politica_rolos"],
                "perda_por_peca_m": calc_rolos["perda_por_peca_m"],
                "quantidade_pecas": calc_rolos["quantidade_pecas"],
                "perda_metros": calc_rolos["perda_metros"],
                "rolos_disponiveis": calc_rolos["rolos_disponiveis"],
                "rolos_equivalentes_consumo": calc_rolos["rolos_equivalentes_consumo"],
                "rolos_equivalentes_consumo_margem": calc_rolos["rolos_equivalentes_consumo_margem"],
                "rolos_extras_perda": calc_rolos["rolos_extras_perda"],
                "rolos_equivalentes_total": calc_rolos["rolos_equivalentes_total"],
                "rolos_equivalentes_total_margem": calc_rolos["rolos_equivalentes_total_margem"],
            }

        aviso_rolo = (
            "Comprimento do rolo (m) não cadastrado no material — quantidade de rolos não calculada."
            if comprimento_rolo_m <= 0 and metros_total_margem > 0 and not usa_massa_kg
            else None
        )
        return anexar_massa_isolacao({
            "calculavel": True,
            "motivo_indisponivel": None,
            "aviso": aviso_rolo,
            "material": fita,
            "comprimento_rolo_m": comprimento_rolo_m,
            "voltas_barra": self._ceil_int(voltas_totais_exact),
            "camadas": n_camadas,
            "sobreposicao_pct": sobreposicao_pct,
            "base_calculo": {
                "largura_fita_mm": largura_fita_mm,
                "espessura_fita_mm": self._dec(self._get_attr(fita, "espessura_mm")),
                "comprimento_rolo_m": comprimento_rolo_m,
                "sobreposicao_pct": sobreposicao_pct,
                "passo_fita_mm": passo_mm,
                "camadas": n_camadas,
                "espessura_parede_mm": self.parede_isolacao_mm,
                "voltas_calculadas": voltas_totais_exact,
                "n_barras": self.n_barras,
                "trechos": [
                    {"comprimento_mm": comp_trecho_mm, "perimetro_mm": perimetro_mm}
                    for comp_trecho_mm, perimetro_mm in trechos
                ],
            },
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_barra": rolos_barra,
            "rolos_barra_margem": rolos_barra_margem,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
            **campos_politica,
        }, fita)

    # ==========================================================================
    # 3. ISOLAÇÃO ENTRE COLUNAS E TRANSPOSIÇÃO / FITA ISOLANTE PRINCIPAL
    # ==========================================================================
    def _calcular_isolacao_entre_colunas(self):
        if self._altura_feixe_entre_colunas_override is not None:
            altura_feixe = self._altura_feixe_entre_colunas_override
            fonte_altura = self._fonte_altura_entre_colunas
            motivo_alt = None
        elif self.geometria_valida:
            altura_feixe = self.altura_feixe_reta_mm
            fonte_altura = "geometria_roebel"
            motivo_alt = None
        else:
            altura_feixe = None
            fonte_altura = "geometria_roebel"
            motivo_alt = (
                f"Altura interna do feixe na parte reta indisponível: {self.motivo_geometria_invalida}"
                if self.motivo_geometria_invalida
                else None
            )

        resultado = calcular_isolacao_entre_colunas(
            material=self.iso_entre_colunas,
            altura_feixe_reta_mm=altura_feixe,
            comprimento_parte_reta_mm=self.L,
            n_barras=self.n_barras,
            fator_margem=self.fator_margem,
            fonte_altura=fonte_altura,
            motivo_altura_indisponivel=motivo_alt,
        )
        for pendencia in resultado.get("pendencias") or []:
            self._registrar_pendencia(
                pendencia["item"],
                pendencia["motivo"],
                tipo=pendencia.get("tipo", "erro"),
                cadastro_material=pendencia.get("cadastro_material"),
            )
        self.resultado_iso_entre_colunas = resultado

    def _calcular_isolacao_transposicao(self):
        resultado = calcular_isolacao_transposicao(
            material=self.iso_condutores,
            comprimento_transposicao_mm=self._comprimento_transposicao_mm_origem,
            n_transposicao=self._n_transposicao_origem,
            n_barras=self.n_barras,
            fator_margem=self.fator_margem,
        )
        self.comprimento_transposicao_mm = resultado["comprimento_transposicao_mm"]
        self.n_transposicao = resultado["n_transposicao"]
        self._transposicao_valida = resultado["calculavel"] or resultado["n_transposicao"] is not None
        for pendencia in resultado.get("pendencias") or []:
            self._registrar_pendencia(
                pendencia["item"],
                pendencia["motivo"],
                tipo=pendencia.get("tipo", "erro"),
                cadastro_material=pendencia.get("cadastro_material"),
            )
        self.resultado_iso_transposicao = resultado

    def _calcular_isolacao_principal(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_iso_principal_pct", "50"))
        aplicar_fita = self._calcular_aplicacao_fita
        trechos_reta = [(self.comprimento_parte_reta_mm, self.perimetro_med_reta_mm)]
        trechos_cabeceiras = [(self.comprimento_cabeceiras_mm, self.perimetro_med_cabeceira_mm)]
        trechos_unificados = trechos_reta + trechos_cabeceiras

        def calcular(material, trechos, trecho=""):
            return calcular_aplicacao_isolacao_principal(
                material=material,
                espessura_fita_mm=self._get_attr(material, "espessura_mm"),
                parede_projeto_mm=self.parede_isolacao_mm,
                sobreposicao_pct=sobreposicao_pct,
                processo_impregnacao=self.processo_impregnacao,
                tensao_v=self.tensao_v,
                politica=self.politica_impregnacao,
                aplicar_fita=aplicar_fita,
                registrar_pendencia=self._registrar_pendencia,
                trechos=trechos,
                trecho=trecho,
            )

        if self.iso_principal_cabeceira is None:
            self.resultado_iso_principal = calcular(self.iso_principal, trechos_unificados)
            self.resultado_iso_principal_cabeceira = None
            return

        self.resultado_iso_principal = calcular(self.iso_principal, trechos_reta, "Parte reta")
        self.resultado_iso_principal_cabeceira = calcular(
            self.iso_principal_cabeceira, trechos_cabeceiras, "Cabeceiras",
        )

    # ==========================================================================
    # 4. FITA CONDUTIVA E SEMICONDUTIVA
    # ==========================================================================
    def _calcular_fita_condutiva(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_fita_condutiva_pct", "50"))
        camadas = self._dec(self.parametros.get("camadas_condutiva", "1"))
        trechos = [
            (self.comprimento_parte_reta_mm, self.perimetro_ext_reta_mm),
        ]
        self.resultado_fita_condutiva = self._calcular_aplicacao_fita(
            nome_item="Fita Condutiva",
            fita=self.fita_condutiva,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=camadas,
            trechos=trechos,
            exigir_espessura=False,
        )

    def _calcular_fita_semicondutiva(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_semicondutiva_pct", "50"))
        camadas = self._dec(self.parametros.get("camadas_semicondutiva", "1"))
        comp_por_cabeceira_mm = self._dec(self.parametros.get("comprimento_semicondutiva_cabeceira_mm", "200"))
        comp_total_aplicacao_mm = Decimal("2") * comp_por_cabeceira_mm

        trechos = [
            (comp_total_aplicacao_mm, self.perimetro_ext_cabeceira_mm),
        ]

        self.resultado_fita_semicondutiva = self._calcular_aplicacao_fita(
            nome_item="Fita Semicondutiva",
            fita=self.fita_semicondutiva,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=camadas,
            trechos=trechos,
            exigir_espessura=False,
        )

    # ==========================================================================
    # 5. FITA DE FIBRA DE VIDRO
    # ==========================================================================
    def _calcular_fita_fibra_vidro(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_fibra_vidro_pct", "30"))
        camadas = self._dec(self.parametros.get("camadas_fibra_vidro", "1"))

        trechos = [
            (self.comprimento_cabeceiras_mm, self.perimetro_ext_cabeceira_mm),
        ]

        self.resultado_fita_fibra_vidro = self._calcular_aplicacao_fita(
            nome_item="Fita / Cadarço de Fibra de Vidro",
            fita=self.fita_fibra_vidro,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=camadas,
            trechos=trechos,
            exigir_espessura=False,
        )

    # ==========================================================================
    # 6. ARMALON ADESIVADO
    # ==========================================================================
    def _calcular_armalon(self):
        folga = self._dec(self.parametros.get("folga_tira_armalon_mm", "0"))
        if not self.geometria_valida:
            resultado = calcular_manta_antiaderente(
                material=self.armalon_adesivado,
                largura_rolo_mm=self._get_attr(self.armalon_adesivado, "largura_mm"),
                comprimento_rolo_m=self._get_attr(self.armalon_adesivado, "comprimento_rolo_m"),
                largura_secao_mm=0,
                altura_secao_mm=0,
                comprimento_tira_mm=0,
                n_pernas=1,
                n_pecas=self.n_barras,
                fator_margem=self.fator_margem,
                folga_tira_mm=folga,
            )
            resultado["motivo_indisponivel"] = (
                f"N\u00e3o \u00e9 poss\u00edvel calcular Armalon Adesivado: {self.motivo_geometria_invalida}"
            )
            self.resultado_armalon = resultado
            return

        usa_massa_armalon = obter_metros_por_kg_isolacao(self.armalon_adesivado) is not None
        valido, erro = self._validar_material_e_campos(
            "Isola\u00e7\u00e3o Antiaderente (Armalon)",
            self.armalon_adesivado,
            campos_obrigatorios=[("largura_mm", "Largura do rolo/manta (mm)")],
            campos_opcionais_aviso=None if usa_massa_armalon else [("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        resultado = calcular_manta_antiaderente(
            material=self.armalon_adesivado,
            largura_rolo_mm=self._get_attr(self.armalon_adesivado, "largura_mm"),
            comprimento_rolo_m=self._get_attr(self.armalon_adesivado, "comprimento_rolo_m"),
            largura_secao_mm=self.largura_barra_isolada_mm,
            altura_secao_mm=self.altura_barra_isolada_reta_mm,
            comprimento_tira_mm=self.comprimento_isolado_mm,
            n_pernas=1,
            n_pecas=self.n_barras,
            fator_margem=self.fator_margem,
            folga_tira_mm=folga,
        )
        resultado["base_calculo"] = {
            "formula_comprimento_tira": "parte reta + cabeceira A + cabeceira B",
            "parte_reta_mm": self.L,
            "cabeceira_a_mm": self.A,
            "cabeceira_b_mm": self.B,
            "comprimento_tira_mm": self.comprimento_isolado_mm,
        }
        if not valido:
            resultado["calculavel"] = False
            resultado["motivo_indisponivel"] = erro
        elif not resultado["calculavel"]:
            self._registrar_pendencia(
                "Isola\u00e7\u00e3o Antiaderente (Armalon)",
                resultado["motivo_indisponivel"],
                tipo="erro",
            )
        self.resultado_armalon = anexar_massa_isolacao(resultado, self.armalon_adesivado)

    def _calcular_protecao_forma_sem_adesivo(self):
        material = self.protecao_forma_sem_adesivo
        if not self.geometria_valida:
            resultado = calcular_manta_antiaderente(
                material=material,
                largura_rolo_mm=self._get_attr(material, "largura_mm"),
                comprimento_rolo_m=self._get_attr(material, "comprimento_rolo_m"),
                largura_secao_mm=0,
                altura_secao_mm=0,
                comprimento_tira_mm=0,
                n_pernas=1,
                n_pecas=self.n_barras,
                fator_margem=self.fator_margem,
            )
            resultado["motivo_indisponivel"] = "Geometria nua indisponivel para protecao de forma."
            self.resultado_protecao_forma_sem_adesivo = resultado
            return

        usa_massa_prot = obter_metros_por_kg_isolacao(material) is not None
        valido, erro = self._validar_material_e_campos(
            "Protecao de forma sem adesivo", material,
            campos_obrigatorios=[("largura_mm", "Largura do rolo/manta (mm)")],
            campos_opcionais_aviso=None if usa_massa_prot else [("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        resultado = calcular_manta_antiaderente(
            material=material,
            largura_rolo_mm=self._get_attr(material, "largura_mm"),
            comprimento_rolo_m=self._get_attr(material, "comprimento_rolo_m"),
            largura_secao_mm=self.largura_feixe_mm,
            altura_secao_mm=self.altura_feixe_reta_mm,
            comprimento_tira_mm=self.comprimento_isolado_mm,
            n_pernas=1,
            n_pecas=self.n_barras,
            fator_margem=self.fator_margem,
        )
        if not valido:
            resultado["calculavel"] = False
            resultado["motivo_indisponivel"] = erro
        self.resultado_protecao_forma_sem_adesivo = anexar_massa_isolacao(resultado, material)

    def _calcular_termoretratil(self):
        valido, erro = self._validar_material_e_campos(
            "Tubo Termorretrátil",
            self.termoretratil,
            campos_obrigatorios=[],
            campos_opcionais_aviso=[("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        if not valido:
            self.resultado_termoretratil = {"calculavel": False, "motivo_indisponivel": erro}
            return

        metros_por_barra = self._dec(self.parametros.get("termoretratil_metros_barra", "25"))
        comprimento_rolo_m = self._dec(self._get_attr(self.termoretratil, "comprimento_rolo_m", "0"))

        metros_barra = metros_por_barra
        metros_barra_margem = self._com_margem(metros_barra)
        metros_total = metros_barra * Decimal(self.n_barras)
        metros_total_margem = self._com_margem(metros_total)

        if comprimento_rolo_m > 0:
            rolos_total = self._ceil_int(metros_total / comprimento_rolo_m)
            rolos_total_margem = self._ceil_int(metros_total_margem / comprimento_rolo_m)
        else:
            rolos_total = rolos_total_margem = 0

        self.resultado_termoretratil = {
            "calculavel": True,
            "motivo_indisponivel": None,
            "material": self.termoretratil,
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
            "base_calculo": {
                "metros_por_barra": metros_por_barra,
                "n_barras": self.n_barras,
                "comprimento_rolo_m": comprimento_rolo_m,
            },
        }

    # ==========================================================================
    # 8. QUÍMICOS, RESINAS, SOLDA E MASSA CONDUTIVA
    # ==========================================================================
    def _calcular_quimicos_e_solda(self):
        n_barras_dec = Decimal(self.n_barras)

        # 8.1 Verniz Condutivo
        from materiais.models import ResinaVerniz
        from materiais.services.aptidoes_tecnicas import verificar_parametros_consumo_revestimento

        valido_verniz, erro_verniz = self._validar_material_e_campos(
            "Verniz Condutivo", self.verniz_condutivo, campos_obrigatorios=[]
        )
        if not valido_verniz:
            self.resultado_verniz_condutivo = {
                "calculavel": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": erro_verniz,
                "motivo_indisponivel": erro_verniz,
            }
        else:
            verniz_g_barra = Decimal("40") if self.comprimento_parte_reta_mm <= Decimal("1000") else Decimal("50")
            verniz_kg_barra = verniz_g_barra / Decimal("1000")
            verniz_kg_total = verniz_kg_barra * n_barras_dec
            verniz_kg_total_margem = self._com_margem(verniz_kg_total)
            det_verniz = self._explodir_sistema_componentes_detalhado(
                "Verniz Condutivo", self.verniz_condutivo, verniz_kg_total, verniz_kg_total_margem
            )
            param_rev_pend = False
            motivo_verniz = det_verniz.get("motivo_pendencia")
            if isinstance(self.verniz_condutivo, ResinaVerniz):
                chk_rev = verificar_parametros_consumo_revestimento(self.verniz_condutivo)
                if not chk_rev.get("valido_para_compra"):
                    param_rev_pend = True
                    motivo_verniz = chk_rev.get("motivo") or motivo_verniz
                    self._registrar_pendencia("Verniz Condutivo", motivo_verniz, tipo="aviso")
            pendente_v = bool(det_verniz.get("componentes_pendentes") or param_rev_pend)
            self.resultado_verniz_condutivo = {
                "calculavel": True,
                "confirmado": not pendente_v,
                "provisorio": pendente_v,
                "situacao_tecnica": "provisorio" if pendente_v else "confirmado",
                "motivo_tecnico": motivo_verniz,
                "componentes_pendentes": bool(det_verniz.get("componentes_pendentes")),
                "parametros_consumo_pendentes": param_rev_pend,
                "motivo_indisponivel": None,
                "material": self.verniz_condutivo,
                "gramas_barra": verniz_g_barra,
                "kg_barra": verniz_kg_barra,
                "kg_total": verniz_kg_total,
                "kg_total_margem": verniz_kg_total_margem,
                "componentes": det_verniz["componentes"],
            }

        # 8.2 Resina para consolidação
        resina_valida, erro_resina = self._validar_material_e_campos(
            "Resina para consolidação",
            self.consolidacao_condutores,
            campos_obrigatorios=[],
            campos_opcionais_aviso=[("quantidade_embalagem", "Peso/Volume por embalagem")],
        )
        if not resina_valida:
            self.resultado_resina_consolidacao = {
                "calculavel": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": erro_resina,
                "motivo_indisponivel": erro_resina,
            }
        else:
            gramas_por_barra = self._dec(self.parametros.get("resina_consolidacao_gramas_barra", "40"))
            embalagem_kg = self._dec(
                self._get_attr(self.consolidacao_condutores, "quantidade_embalagem")
                or self.parametros.get("resina_consolidacao_embalagem_kg", "5")
            )
            kg_total = (gramas_por_barra / Decimal("1000")) * n_barras_dec
            kg_total_margem = self._com_margem(kg_total)
            det_cons = self._explodir_sistema_componentes_detalhado(
                "Resina para consolidação", self.consolidacao_condutores, kg_total, kg_total_margem
            )
            pend_cons = bool(det_cons.get("componentes_pendentes"))
            self.resultado_resina_consolidacao = {
                "calculavel": True,
                "confirmado": not pend_cons,
                "provisorio": pend_cons,
                "situacao_tecnica": "provisorio" if pend_cons else "confirmado",
                "motivo_tecnico": det_cons.get("motivo_pendencia"),
                "componentes_pendentes": pend_cons,
                "motivo_indisponivel": None,
                "material": self.consolidacao_condutores,
                "gramas_barra": gramas_por_barra,
                "kg_total": kg_total,
                "kg_total_margem": kg_total_margem,
                "embalagem_kg": embalagem_kg,
                "embalagens_total": (
                    self._ceil_int(kg_total / embalagem_kg)
                    if embalagem_kg > 0 else 0
                ),
                "embalagens_total_margem": (
                    self._ceil_int(kg_total_margem / embalagem_kg)
                    if embalagem_kg > 0 else 0
                ),
                "componentes": det_cons["componentes"],
            }

        # 8.3 Resina de Impregnação (CY) — condicionada ao processo de impregnação
        proc_efetivo = (
            (self.politica_impregnacao or {}).get("processo_efetivo")
            or (self.resultado_iso_principal.get("processo_impregnacao") if isinstance(self.resultado_iso_principal, dict) else "")
            or ""
        )
        proc_label = (
            (self.politica_impregnacao or {}).get("processo_efetivo_label")
            or (self.resultado_iso_principal.get("processo_impregnacao_label") if isinstance(self.resultado_iso_principal, dict) else "")
            or ""
        )
        if proc_efetivo == "resin_rich":
            msg_rr = "Não aplicável ao processo Resin Rich (fita prepreg já impregnada)."
            self.resultado_resina_cy = {
                "calculavel": False,
                "confirmado": False,
                "provisorio": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": msg_rr,
                "aplicavel_ao_processo": False,
                "omitido_por_processo": True,
                "processo_impregnacao": "resin_rich",
                "material": self.resina_cy,
                "motivo_indisponivel": msg_rr,
                "kg_total": Decimal("0"),
                "kg_total_margem": Decimal("0"),
            }
        elif proc_efetivo in ("vpi", "manual"):
            if self.resina_cy is None:
                msg_cy = f"Selecione a resina de impregnação para o processo {proc_label}."
            else:
                msg_cy = (
                    f"Quantidade de resina de impregnação pendente para {proc_label} "
                    "(dosagem conforme procedimento de fabricação aprovado)."
                )
            self._registrar_pendencia("Resina de Impregnação", msg_cy, tipo="aviso")
            self.resultado_resina_cy = {
                "calculavel": False,
                "confirmado": False,
                "provisorio": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": msg_cy,
                "aplicavel_ao_processo": True,
                "quantidade_pendente": True,
                "processo_impregnacao": proc_efetivo,
                "material": self.resina_cy,
                "motivo_indisponivel": msg_cy,
                "kg_total": Decimal("0"),
                "kg_total_margem": Decimal("0"),
            }
        else:
            valido_cy, erro_cy = self._validar_material_e_campos(
                "Resina de Impregnação (CY)", self.resina_cy, campos_obrigatorios=[]
            )
            if not valido_cy:
                self.resultado_resina_cy = {
                    "calculavel": False,
                    "confirmado": False,
                    "provisorio": False,
                    "situacao_tecnica": "indisponivel",
                    "motivo_tecnico": erro_cy,
                    "motivo_indisponivel": erro_cy,
                }
            else:
                cy_kg_total = (Decimal("40") / Decimal("1000")) * n_barras_dec
                cy_kg_total_margem = self._com_margem(cy_kg_total)
                det_cy = self._explodir_sistema_componentes_detalhado(
                    "Resina de Impregnação (CY)", self.resina_cy, cy_kg_total, cy_kg_total_margem
                )
                msg_legado_cy = (
                    "Estimativa legada de resina de impregnação (processo não definido): "
                    "quantitativo provisório, não confirmado para compra."
                )
                self._registrar_pendencia("Resina de Impregnação (CY)", msg_legado_cy, tipo="aviso")
                self.resultado_resina_cy = {
                    "calculavel": True,
                    "confirmado": False,
                    "provisorio": True,
                    "situacao_tecnica": "provisorio",
                    "motivo_tecnico": det_cy.get("motivo_pendencia") or msg_legado_cy,
                    "componentes_pendentes": bool(det_cy.get("componentes_pendentes")),
                    "motivo_indisponivel": None,
                    "material": self.resina_cy,
                    "gramas_barra": Decimal("40"),
                    "kg_total": cy_kg_total,
                    "kg_total_margem": cy_kg_total_margem,
                    "componentes": det_cy["componentes"],
                }

        # 8.4 Resina F (70 g/barra)
        valido_f, erro_f = self._validar_material_e_campos(
            "Resina / Tinta de Acabamento (F)", self.resina_f, campos_obrigatorios=[]
        )
        if not valido_f:
            self.resultado_resina_f = {
                "calculavel": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": erro_f,
                "motivo_indisponivel": erro_f,
            }
        else:
            f_kg_total = (Decimal("70") / Decimal("1000")) * n_barras_dec
            f_kg_total_margem = self._com_margem(f_kg_total)
            det_f = self._explodir_sistema_componentes_detalhado(
                "Resina / Tinta de Acabamento (F)", self.resina_f, f_kg_total, f_kg_total_margem
            )
            pend_f = bool(det_f.get("componentes_pendentes"))
            self.resultado_resina_f = {
                "calculavel": True,
                "confirmado": not pend_f,
                "provisorio": pend_f,
                "situacao_tecnica": "provisorio" if pend_f else "confirmado",
                "motivo_tecnico": det_f.get("motivo_pendencia"),
                "componentes_pendentes": pend_f,
                "motivo_indisponivel": None,
                "material": self.resina_f,
                "gramas_barra": Decimal("70"),
                "kg_total": f_kg_total,
                "kg_total_margem": f_kg_total_margem,
                "componentes": det_f["componentes"],
            }

        valido_tinta, erro_tinta = self._validar_material_e_campos(
            "Tinta", self.tinta_acabamento, campos_obrigatorios=[],
            campos_opcionais_aviso=[("quantidade_embalagem", "Peso por embalagem")],
        )
        if not valido_tinta:
            self.resultado_tinta = {
                "calculavel": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": erro_tinta,
                "motivo_indisponivel": erro_tinta,
            }
        else:
            gramas_tinta = self._dec(self.parametros.get("tinta_gramas_barra", "70"))
            tinta_kg = (gramas_tinta / Decimal("1000")) * n_barras_dec
            tinta_margem = self._com_margem(tinta_kg)
            embalagem = self._dec(self._get_attr(self.tinta_acabamento, "quantidade_embalagem") or 0)
            det_tinta = self._explodir_sistema_componentes_detalhado(
                "Tinta", self.tinta_acabamento, tinta_kg, tinta_margem
            )
            pend_tinta = bool(det_tinta.get("componentes_pendentes"))
            self.resultado_tinta = {
                "calculavel": True,
                "confirmado": not pend_tinta,
                "provisorio": pend_tinta,
                "situacao_tecnica": "provisorio" if pend_tinta else "confirmado",
                "motivo_tecnico": det_tinta.get("motivo_pendencia"),
                "componentes_pendentes": pend_tinta,
                "motivo_indisponivel": None,
                "material": self.tinta_acabamento,
                "gramas_barra": gramas_tinta,
                "kg_total": tinta_kg,
                "kg_total_margem": tinta_margem,
                "embalagem_kg": embalagem,
                "embalagens_total": self._ceil_int(tinta_kg / embalagem) if embalagem > 0 else 0,
                "embalagens_total_margem": self._ceil_int(tinta_margem / embalagem) if embalagem > 0 else 0,
                "componentes": det_tinta["componentes"],
            }

        # 8.5 Vareta de Solda / Brasagem (Silfoscoper)
        valido_solda, erro_solda = self._validar_material_e_campos(
            "Vareta de Solda / Brasagem", self.silfoscoper, campos_obrigatorios=[]
        )
        if not valido_solda:
            self.resultado_silfoscoper = {"calculavel": False, "motivo_indisponivel": erro_solda}
        else:
            varetas_barra = int(self.parametros.get("silfoscoper_varetas_barra", 10))
            peso_vareta_g = self._dec(self.parametros.get("silfoscoper_peso_vareta_g", "19"))
            varetas_total = varetas_barra * self.n_barras
            varetas_total_margem = self._ceil_int(self._com_margem(Decimal(varetas_total)))
            peso_solda_kg_total = (Decimal(varetas_total) * peso_vareta_g) / Decimal("1000")
            peso_solda_kg_total_margem = (Decimal(varetas_total_margem) * peso_vareta_g) / Decimal("1000")
            self.resultado_silfoscoper = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.silfoscoper,
                "varetas_barra": varetas_barra,
                "varetas_total": varetas_total,
                "varetas_total_margem": varetas_total_margem,
                "peso_vareta_g": peso_vareta_g,
                "kg_total": peso_solda_kg_total,
                "kg_total_margem": peso_solda_kg_total_margem,
            }

        # 8.6 Massa Condutiva
        valido_massa, erro_massa = self._validar_material_e_campos(
            "Massa Condutiva", self.massa_condutiva, campos_obrigatorios=[]
        )
        if not valido_massa:
            self.resultado_massa_condutiva = {
                "calculavel": False,
                "situacao_tecnica": "indisponivel",
                "motivo_tecnico": erro_massa,
                "motivo_indisponivel": erro_massa,
            }
        else:
            massa_total_kg = (Decimal("1.4") / Decimal("10")) * n_barras_dec
            massa_total_kg_margem = self._com_margem(massa_total_kg)
            det_massa = self._explodir_sistema_componentes_detalhado(
                "Massa Condutiva", self.massa_condutiva, massa_total_kg, massa_total_kg_margem
            )
            pend_massa = bool(det_massa.get("componentes_pendentes"))
            componentes_massa = det_massa["componentes"]
            if not componentes_massa and not pend_massa:
                componentes_massa = self._explodir_sistema_componentes(
                    {"nome": "Massa Condutiva", "proporcao_mistura": "100:40"},
                    massa_total_kg,
                    massa_total_kg_margem,
                )
            comp_a = componentes_massa[0] if componentes_massa else {}
            comp_b = componentes_massa[1] if len(componentes_massa) > 1 else {}
            massa_a_kg_total = Decimal(str(comp_a.get("kg_total", 0) or 0))
            massa_b_kg_total = Decimal(str(comp_b.get("kg_total", 0) or 0))
            self.resultado_massa_condutiva = {
                "calculavel": True,
                "confirmado": not pend_massa,
                "provisorio": pend_massa,
                "situacao_tecnica": "provisorio" if pend_massa else "confirmado",
                "motivo_tecnico": det_massa.get("motivo_pendencia"),
                "componentes_pendentes": pend_massa,
                "motivo_indisponivel": None,
                "material": self.massa_condutiva,
                "comp_a_kg_total": massa_a_kg_total,
                "comp_a_kg_total_margem": Decimal(str(comp_a.get("kg_total_margem", 0) or 0)),
                "comp_b_kg_total": massa_b_kg_total,
                "comp_b_kg_total_margem": Decimal(str(comp_b.get("kg_total_margem", 0) or 0)),
                "total_kg": massa_total_kg,
                "total_kg_margem": massa_total_kg_margem,
                "conjuntos_10_barras": self._ceil_int(n_barras_dec / Decimal("10")),
                "componentes": componentes_massa,
            }
