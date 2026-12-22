from decimal import Decimal, ROUND_CEILING

from .armalon import calcular_manta_antiaderente
from .massa_isolacao import anexar_massa_isolacao, obter_metros_por_kg_isolacao
from .quimicos import explodir_componentes_quimico
from .rolos_fita import (
    POLITICA_ROLOS_PADRAO,
    POLITICA_ROLOS_PERDA_FIXA,
    calcular_rolos_fita_com_perda,
)
import math


class BobinaMultiespira:
    """
    Cálculo completo de dimensionamento geométrico e lista de materiais (BOM)
    para Bobinas Multiespiras, integrado aos modelos tipados do app `materiais`
    e compatível com a interface de resultados do `CompiladorCalculos`.
    """

    def __init__(
        self,
        dados_estator: dict,
        dados_geometricos: dict,
        dados_croqui: dict,
        condutor,
        iso_espiras=None,             # Isolação entre espiras / panqueca (Isolacao)
        iso_principal=None,           # Fita mica / prepreg principal (Isolacao)
        consolidacao_condutores=None, # Resina/cola de consolidação (ResinaVerniz)
        fita_condutiva=None,          # Fita condutiva parte reta (Fita)
        fita_semicondutiva=None,      # Fita semicondutiva saída ranhura (Fita)
        fita_fibra_vidro=None,        # Fita/cadarço fibra de vidro ou acabamento (Fita)
        armalon_adesivado=None,       # Manta/fita antiaderente (Isolacao)
        termoretratil=None,           # Tubo termorretrátil (Termorretratil)
        verniz_condutivo=None,        # Verniz condutivo (ResinaVerniz)
        verniz_semicondutivo=None,    # Verniz semicondutivo (ResinaVerniz)
        resina_cy=None,               # Resina de impregnação (ResinaVerniz)
        resina_f=None,                # Resina/tinta de acabamento (ResinaVerniz)
        massa_enchimento=None,        # Massa de enchimento isolante (ResinaVerniz)
        massa_condutiva=None,         # Massa condutiva (ResinaVerniz)
        silfoscoper=None,             # Vareta de solda/brasagem (MaterialSolda)
        iso_panqueca=None,
        parametros: dict | None = None,
        protecao_forma_sem_adesivo=None,
        tinta_acabamento=None,
        lamina_solda=None,
    ):
        self.dados_estator = dados_estator or {}
        self.dados_geometricos = dados_geometricos or {}
        self.dados_croqui = dados_croqui or {}
        self.parametros = parametros or {}
        self.tipo_bobinado = str(self.parametros.get("tipo_bobinado") or "imbricado")
        self.tipo_canal = str(self.parametros.get("tipo_canal") or "duplo")
        self.politica_rolos_fita = str(self.parametros.get("politica_rolos_fita") or POLITICA_ROLOS_PADRAO)

        self.pendencias: list[dict] = []

        # Materiais selecionados
        self.condutor = condutor
        self.iso_espiras = iso_espiras
        self.iso_panqueca = iso_panqueca
        self.iso_principal = iso_principal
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
        self.verniz_semicondutivo = verniz_semicondutivo
        self.resina_cy = resina_cy
        self.resina_f = resina_f
        self.massa_enchimento = massa_enchimento
        self.massa_condutiva = massa_condutiva
        self.silfoscoper = silfoscoper

        # 1. Parâmetros construtivos da bobina
        self.n_bobinas = int(
            self.dados_estator.get("numero_bobinas")
            or self.dados_estator.get("numero_barras")
            or 0
        )
        self.n_barras = self.n_bobinas  # Alias de compatibilidade com templates
        self.n_condutores_espira = int(
            self.dados_estator.get("numero_condutores_por_espira")
            or self.dados_estator.get("numero_condutores_barra")
            or 0
        )
        self.n_espiras_bobina = int(
            self.dados_estator.get("numero_espiras_por_bobina") or 1
        )
        self.n_condutores = self.n_condutores_espira  # Alias para templates

        self.ranhura_largura_mm = self._dec(self.dados_geometricos.get("ranhura_b"))
        self.ranhura_altura_mm = self._dec(self.dados_geometricos.get("ranhura_c"))
        self.folga_ranhura_mm = self._dec(self.parametros.get("folga_ranhura_mm", "0"))

        margem_pct = self._dec(self.parametros.get("margem_seguranca_pct", "10"))
        self.fator_margem = Decimal("1") + (margem_pct / Decimal("100"))

        # 2. Cotas do croqui (mm)
        # Aceita tanto croqui_j/k/l/ponta quanto A/B/C/D/L
        self.G = self._dec(self.dados_croqui.get("croqui_j") or self.dados_croqui.get("A"))
        self.H = self._dec(self.dados_croqui.get("croqui_k") or self.dados_croqui.get("L"))
        self.I = self._dec(self.dados_croqui.get("croqui_l") or self.dados_croqui.get("B"))
        self.ponta_a = self._dec(self.dados_croqui.get("croqui_ponta") or self.dados_croqui.get("C"))
        self.ponta_b = self._dec(self.dados_croqui.get("D") or self.ponta_a)

        # Comprimentos da espira média e da bobina completa
        self.comprimento_parte_reta_mm = Decimal("2") * self.H
        self.comprimento_cabeceiras_mm = Decimal("2") * (self.G + self.I)
        self.comprimento_espira_media_mm = self.comprimento_parte_reta_mm + self.comprimento_cabeceiras_mm
        self.comprimento_isolado_mm = self.comprimento_espira_media_mm
        self.comprimento_total_cobre_mm = (
            (self.comprimento_espira_media_mm * Decimal(self.n_espiras_bobina))
            + self.ponta_a
            + self.ponta_b
        )

        # Executa todos os blocos de cálculo
        self._calcular_cobre()
        self._calcular_geometria_bobina()
        self._calcular_isolacao_espiras()
        self._calcular_isolacao_panqueca()
        self._calcular_isolacao_principal()
        self._calcular_fita_condutiva()
        self._calcular_fita_semicondutiva()
        self._calcular_fita_fibra_vidro()
        self._calcular_armalon()
        self._calcular_protecao_forma_sem_adesivo()
        self._calcular_termoretratil()
        self._calcular_quimicos_e_solda()

    # ==========================================================================
    # HELPERS E VALIDAÇÃO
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

    def _registrar_pendencia(self, item: str, motivo: str, tipo: str = "erro"):
        self.pendencias.append({
            "item": item,
            "motivo": motivo,
            "tipo": tipo,
        })

    def _validar_material_e_campos(
        self,
        nome_item: str,
        material,
        campos_obrigatorios: list[tuple[str, str]],
        campos_opcionais_aviso: list[tuple[str, str]] | None = None,
    ) -> tuple[bool, str | None]:
        if material is None:
            msg = f"Material não selecionado. Não é possível calcular {nome_item}."
            self._registrar_pendencia(nome_item, msg, tipo="erro")
            return False, msg

        faltantes = []
        for campo, rotulo in campos_obrigatorios:
            val = self._dec(self._get_attr(material, campo))
            if val <= 0:
                faltantes.append(rotulo)

        if faltantes:
            nome_mat = self._get_attr(material, "nome", nome_item)
            msg = (
                f"O material '{nome_mat}' não possui {', '.join(faltantes)} cadastrado(s). "
                f"Não é possível calcular {nome_item}."
            )
            self._registrar_pendencia(nome_item, msg, tipo="erro")
            return False, msg

        if campos_opcionais_aviso:
            avisos = []
            for campo, rotulo in campos_opcionais_aviso:
                val = self._dec(self._get_attr(material, campo))
                if val <= 0:
                    avisos.append(rotulo)
            if avisos:
                nome_mat = self._get_attr(material, "nome", nome_item)
                self._registrar_pendencia(
                    nome_item,
                    f"'{nome_mat}' está sem {', '.join(avisos)} no cadastro (rolos/embalagens não calculados).",
                    tipo="aviso",
                )

        return True, None

    def _explodir_sistema_componentes(self, material_quimico, kg_total: Decimal, kg_total_margem: Decimal) -> list[dict]:
        return explodir_componentes_quimico(material_quimico, kg_total, kg_total_margem)

    # ==========================================================================
    # 1. COBRE (Área do Condutor, Área da Espira e Peso por Bobina / Total)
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
        if not valido or self.n_condutores_espira <= 0 or self.comprimento_total_cobre_mm <= 0:
            if valido and (self.n_condutores_espira <= 0 or self.comprimento_total_cobre_mm <= 0):
                erro = "Nº de condutores/espira ou cotas do croqui (G, H, I) não informados."
                self._registrar_pendencia("Peso do Cobre", erro, tipo="erro")

            self.area_condutor_mm2 = Decimal("0")
            self.area_espira_mm2 = Decimal("0")
            self.area_total_cobre_barra_mm2 = Decimal("0")  # Alias para compatibilidade
            self.area_secao_cobre_bobina_mm2 = Decimal("0")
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
        self.area_espira_mm2 = area_cond_mm2 * Decimal(self.n_condutores_espira)
        self.area_total_cobre_barra_mm2 = self.area_espira_mm2  # Usado no cálculo de densidade de corrente
        self.area_secao_cobre_bobina_mm2 = self.area_espira_mm2 * Decimal(self.n_espiras_bobina)

        # Volume por bobina = Área da espira (mm²) × Comprimento total do fio da bobina (mm)
        volume_bobina_m3 = self.area_espira_mm2 * self.comprimento_total_cobre_mm * Decimal("1e-9")
        self.peso_cobre_barra_kg = volume_bobina_m3 * densidade  # Peso por bobina
        self.peso_cobre_barra_margem_kg = self._com_margem(self.peso_cobre_barra_kg)

        self.peso_cobre_total_kg = self.peso_cobre_barra_kg * Decimal(self.n_bobinas)
        self.peso_cobre_total_margem_kg = self._com_margem(self.peso_cobre_total_kg)

        self.resultado_cobre = {
            "calculavel": True,
            "motivo_indisponivel": None,
            "area_condutor_mm2": self.area_condutor_mm2,
            "area_espira_mm2": self.area_espira_mm2,
            "area_total_barra_mm2": self.area_espira_mm2,
            "peso_barra_kg": self.peso_cobre_barra_kg,
            "peso_barra_margem_kg": self.peso_cobre_barra_margem_kg,
            "peso_total_kg": self.peso_cobre_total_kg,
            "peso_total_margem_kg": self.peso_cobre_total_margem_kg,
        }

    # ==========================================================================
    # 2. GEOMETRIA DA BOBINA MULTIESPIRA
    # ==========================================================================
    def _calcular_geometria_bobina(self):
        self.geometria_valida = False
        self.motivo_geometria_invalida = None

        valido_cond, erro_cond = self._validar_material_e_campos(
            "Geometria da Bobina / Isolação",
            self.condutor,
            [
                ("largura_isolacao_mm", "Largura com isolação (mm)"),
                ("altura_isolacao_mm", "Altura com isolação (mm)"),
            ],
        )

        if not valido_cond or self.n_condutores_espira <= 0 or self.ranhura_largura_mm <= 0:
            self.motivo_geometria_invalida = (
                erro_cond
                or "Dados insuficientes da ranhura (Largura B) ou nº de condutores/espira para calcular seção da bobina."
            )
            if valido_cond:
                self._registrar_pendencia("Geometria da Bobina", self.motivo_geometria_invalida, tipo="erro")

            self.n_colunas = 0
            self.n_linhas_espira = Decimal("0")
            self.largura_espira_mm = Decimal("0")
            self.altura_espira_mm = Decimal("0")
            self.largura_feixe_mm = Decimal("0")
            self.altura_feixe_cabeceira_mm = Decimal("0")
            self.altura_feixe_reta_mm = Decimal("0")
            self.parede_isolacao_mm = Decimal("0")
            self.largura_barra_isolada_mm = Decimal("0")
            self.altura_barra_isolada_cabeceira_mm = Decimal("0")
            self.altura_barra_isolada_reta_mm = Decimal("0")
            self.largura_media_mm = Decimal("0")
            self.altura_media_cabeceira_mm = Decimal("0")
            self.altura_media_reta_mm = Decimal("0")
            self.espaco_calco_ranhura_mm = Decimal("0")
            self.perimetro_int_cabeceira_mm = Decimal("0")
            self.perimetro_ext_cabeceira_mm = Decimal("0")
            self.perimetro_med_cabeceira_mm = Decimal("0")
            self.perimetro_int_reta_mm = Decimal("0")
            self.perimetro_ext_reta_mm = Decimal("0")
            self.perimetro_med_reta_mm = Decimal("0")
            return

        b_cond_iso = self._dec(self._get_attr(self.condutor, "largura_isolacao_mm"))
        h_cond_iso = self._dec(self._get_attr(self.condutor, "altura_isolacao_mm"))
        esp_iso_espiras = self._dec(self._get_attr(self.iso_espiras, "espessura_mm"))

        # Disposição dos condutores na largura útil da ranhura (mantendo regra legada: (ranhura_b - 5) / largura_iso)
        col_calc = math.floor(self.ranhura_largura_mm / b_cond_iso) if b_cond_iso > 0 else 1
        print(col_calc)
        self.n_colunas = max(1, min(col_calc, self.n_condutores_espira))
        self.n_linhas_espira = Decimal(self.n_condutores_espira) / Decimal(self.n_colunas)

        self.largura_espira_mm = Decimal(self.n_colunas) * b_cond_iso
        self.altura_espira_mm = self.n_linhas_espira * h_cond_iso

        # Seção consolidada da bobina (sem isolação principal externa)
        self.largura_feixe_mm = self.largura_espira_mm
        altura_bobina_sem_iso = (
            (Decimal(self.n_espiras_bobina) * self.altura_espira_mm)
            + (Decimal(max(0, self.n_espiras_bobina - 1)) * esp_iso_espiras)
        )
        self.altura_feixe_cabeceira_mm = altura_bobina_sem_iso
        self.altura_feixe_reta_mm = altura_bobina_sem_iso

        # Parede de isolação principal
        self.parede_isolacao_mm = (
            self.ranhura_largura_mm - self.largura_feixe_mm - self.folga_ranhura_mm
        ) / Decimal("2")

        if self.parede_isolacao_mm <= 0:
            self.motivo_geometria_invalida = (
                f"Largura da bobina ({self.largura_feixe_mm} mm) + folga ({self.folga_ranhura_mm} mm) "
                f"excede a largura da ranhura ({self.ranhura_largura_mm} mm)."
            )
            self._registrar_pendencia("Parede de Isolação", self.motivo_geometria_invalida, tipo="erro")
            self.parede_isolacao_mm = Decimal("0")

        # Dimensões externas isoladas
        self.largura_barra_isolada_mm = self.largura_feixe_mm + (Decimal("2") * self.parede_isolacao_mm)
        self.altura_barra_isolada_cabeceira_mm = self.altura_feixe_cabeceira_mm + (Decimal("2") * self.parede_isolacao_mm)
        self.altura_barra_isolada_reta_mm = self.altura_feixe_reta_mm + (Decimal("2") * self.parede_isolacao_mm)

        # Dimensões médias para fita isolante
        self.largura_media_mm = (self.largura_feixe_mm + self.largura_barra_isolada_mm) / Decimal("2")
        self.altura_media_cabeceira_mm = (self.altura_feixe_cabeceira_mm + self.altura_barra_isolada_cabeceira_mm) / Decimal("2")
        self.altura_media_reta_mm = (self.altura_feixe_reta_mm + self.altura_barra_isolada_reta_mm) / Decimal("2")

        # Espaço para calço (2 lados de bobina sobrepostos na ranhura)
        if self.ranhura_altura_mm > 0:
            lados_por_ranhura = Decimal("1") if self.tipo_canal == "cheia" else Decimal("2")
            self.espaco_calco_ranhura_mm = self.ranhura_altura_mm - (lados_por_ranhura * self.altura_barra_isolada_reta_mm)
        else:
            self.espaco_calco_ranhura_mm = Decimal("0")

        # Perímetros (Interno, Externo e Médio)
        self.perimetro_int_cabeceira_mm = Decimal("2") * (self.altura_feixe_cabeceira_mm + self.largura_feixe_mm)
        self.perimetro_ext_cabeceira_mm = Decimal("2") * (self.altura_barra_isolada_cabeceira_mm + self.largura_barra_isolada_mm)
        self.perimetro_med_cabeceira_mm = (self.perimetro_int_cabeceira_mm + self.perimetro_ext_cabeceira_mm) / Decimal("2")

        self.perimetro_int_reta_mm = Decimal("2") * (self.altura_feixe_reta_mm + self.largura_feixe_mm)
        self.perimetro_ext_reta_mm = Decimal("2") * (self.altura_barra_isolada_reta_mm + self.largura_barra_isolada_mm)
        self.perimetro_med_reta_mm = (self.perimetro_int_reta_mm + self.perimetro_ext_reta_mm) / Decimal("2")

        self.geometria_valida = True

    # ==========================================================================
    # HELPER DE FITAS HELICOIDAIS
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
        comprimento_aplicacao_mm: Decimal,
        perimetro_mm: Decimal,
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

        voltas_exact = comprimento_aplicacao_mm / passo_mm if comprimento_aplicacao_mm > 0 else Decimal("0")
        comprimento_fita_mm = voltas_exact * perimetro_mm * n_camadas

        metros_bobina = comprimento_fita_mm / Decimal("1000")
        metros_bobina_margem = self._com_margem(metros_bobina)
        metros_total = metros_bobina * Decimal(self.n_bobinas)
        metros_total_margem = self._com_margem(metros_total)

        if comprimento_rolo_m > 0:
            rolos_bobina = self._ceil_int(metros_bobina / comprimento_rolo_m)
            rolos_bobina_margem = self._ceil_int(metros_bobina_margem / comprimento_rolo_m)
            rolos_total = self._ceil_int(metros_total / comprimento_rolo_m)
            rolos_total_margem = self._ceil_int(metros_total_margem / comprimento_rolo_m)
        else:
            rolos_bobina = rolos_bobina_margem = rolos_total = rolos_total_margem = 0

        campos_politica: dict = {}
        if self.politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA:
            calc_rolos = calcular_rolos_fita_com_perda(
                metros_total=metros_total,
                metros_total_margem=metros_total_margem,
                quantidade_pecas=self.n_bobinas,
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
            "voltas_barra": self._ceil_int(voltas_exact),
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
                "voltas_calculadas": voltas_exact,
                "n_bobinas": self.n_bobinas,
                "trechos": [{
                    "comprimento_mm": comprimento_aplicacao_mm,
                    "perimetro_mm": perimetro_mm,
                }],
            },
            "metros_barra": metros_bobina,
            "metros_barra_margem": metros_bobina_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_barra": rolos_bobina,
            "rolos_barra_margem": rolos_bobina_margem,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
            **campos_politica,
        }, fita)

    # ==========================================================================
    # 3. ISOLAÇÃO ENTRE ESPIRAS / PANQUECA
    # ==========================================================================
    def _calcular_isolacao_espiras(self):
        if self.n_espiras_bobina <= 1:
            comp_rolo_zero = self._dec(self._get_attr(self.iso_espiras, "comprimento_rolo_m"))
            campos_politica_zero: dict = {}
            if self.politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA:
                calc_zero = calcular_rolos_fita_com_perda(
                    metros_total=Decimal("0"),
                    metros_total_margem=Decimal("0"),
                    quantidade_pecas=self.n_bobinas,
                    comprimento_rolo_m=comp_rolo_zero,
                )
                campos_politica_zero = {
                    "politica_rolos": calc_zero["politica_rolos"],
                    "perda_por_peca_m": calc_zero["perda_por_peca_m"],
                    "quantidade_pecas": calc_zero["quantidade_pecas"],
                    "perda_metros": calc_zero["perda_metros"],
                    "rolos_disponiveis": calc_zero["rolos_disponiveis"],
                    "rolos_equivalentes_consumo": calc_zero["rolos_equivalentes_consumo"],
                    "rolos_equivalentes_consumo_margem": calc_zero["rolos_equivalentes_consumo_margem"],
                    "rolos_extras_perda": calc_zero["rolos_extras_perda"],
                    "rolos_equivalentes_total": calc_zero["rolos_equivalentes_total"],
                    "rolos_equivalentes_total_margem": calc_zero["rolos_equivalentes_total_margem"],
                }
            self.resultado_iso_espiras = anexar_massa_isolacao({
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.iso_espiras,
                "comprimento_rolo_m": comp_rolo_zero,
                "base_calculo": {
                    "espiras_por_bobina": self.n_espiras_bobina,
                    "interfaces_entre_espiras": max(0, self.n_espiras_bobina - 1),
                    "comprimento_espira_media_mm": self.comprimento_espira_media_mm,
                    "espessura_isolacao_mm": self._dec(self._get_attr(self.iso_espiras, "espessura_mm")),
                    "n_bobinas": self.n_bobinas,
                    "comprimento_rolo_m": comp_rolo_zero,
                },
                "metros_barra": Decimal("0"),
                "metros_barra_margem": Decimal("0"),
                "metros_total": Decimal("0"),
                "metros_total_margem": Decimal("0"),
                "rolos_total": 0,
                "rolos_total_margem": 0,
                **campos_politica_zero,
            }, self.iso_espiras)
            return

        usa_massa_espiras = obter_metros_por_kg_isolacao(self.iso_espiras) is not None
        valido, erro = self._validar_material_e_campos(
            "Isolacao entre espiras",
            self.iso_espiras,
            campos_obrigatorios=[("espessura_mm", "Espessura (mm)")],
            campos_opcionais_aviso=None if usa_massa_espiras else [("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        if not valido:
            self.resultado_iso_espiras = {"calculavel": False, "motivo_indisponivel": erro}
            return

        # Separador contínuo entre cada par de espiras adjacentes: (N_espiras - 1) voltas completas
        metros_bobina = (Decimal(self.n_espiras_bobina - 1) * self.comprimento_espira_media_mm) / Decimal("1000")
        metros_bobina_margem = self._com_margem(metros_bobina)
        metros_total = metros_bobina * Decimal(self.n_bobinas)
        metros_total_margem = self._com_margem(metros_total)
        comp_rolo_m = self._dec(self._get_attr(self.iso_espiras, "comprimento_rolo_m"))

        rolos_total = self._ceil_int(metros_total / comp_rolo_m) if comp_rolo_m > 0 else 0
        rolos_total_margem = self._ceil_int(metros_total_margem / comp_rolo_m) if comp_rolo_m > 0 else 0
        campos_politica: dict = {}
        if self.politica_rolos_fita == POLITICA_ROLOS_PERDA_FIXA:
            calc_rolos = calcular_rolos_fita_com_perda(
                metros_total=metros_total,
                metros_total_margem=metros_total_margem,
                quantidade_pecas=self.n_bobinas,
                comprimento_rolo_m=comp_rolo_m,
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
            if comp_rolo_m <= 0 and metros_total_margem > 0 and not usa_massa_espiras
            else None
        )
        self.resultado_iso_espiras = anexar_massa_isolacao({
            "calculavel": True,
            "motivo_indisponivel": None,
            "aviso": aviso_rolo,
            "material": self.iso_espiras,
            "comprimento_rolo_m": comp_rolo_m,
            "base_calculo": {
                "espiras_por_bobina": self.n_espiras_bobina,
                "interfaces_entre_espiras": max(0, self.n_espiras_bobina - 1),
                "comprimento_espira_media_mm": self.comprimento_espira_media_mm,
                "espessura_isolacao_mm": self._dec(self._get_attr(self.iso_espiras, "espessura_mm")),
                "n_bobinas": self.n_bobinas,
                "comprimento_rolo_m": comp_rolo_m,
            },
            "metros_barra": metros_bobina,
            "metros_barra_margem": metros_bobina_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
            **campos_politica,
        }, self.iso_espiras)

    # ==========================================================================
    # 4. ISOLAÇÃO PRINCIPAL (PREPREG)
    # ==========================================================================
    def _calcular_isolacao_panqueca(self):
        sobreposicao_pct = self._dec(
            self.parametros.get("sobreposicao_iso_panqueca_pct", "50")
        )
        if not sobreposicao_pct.is_finite() or sobreposicao_pct < 0 or sobreposicao_pct >= 100:
            motivo = "A sobreposição da isolação da panqueca deve ser maior ou igual a 0% e menor que 100%."
            self._registrar_pendencia("Isolacao da Panqueca", motivo, tipo="erro")
            self.resultado_iso_panqueca = self._resultado_fita_indisponivel(motivo)
            return

        self.resultado_iso_panqueca = self._calcular_aplicacao_fita(
            nome_item="Isolacao da Panqueca (etapa preliminar)",
            fita=self.iso_panqueca,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=Decimal("1"),
            comprimento_aplicacao_mm=self.comprimento_isolado_mm,
            perimetro_mm=self.perimetro_med_reta_mm,
            exigir_espessura=False,
        )

    def _calcular_isolacao_principal(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_iso_principal_pct", "50"))
        esp_fita_mm = self._dec(self._get_attr(self.iso_principal, "espessura_mm"))
        sobreposicao = sobreposicao_pct / Decimal("100")

        if esp_fita_mm > 0 and (Decimal("1") - sobreposicao) > 0 and self.parede_isolacao_mm > 0:
            esp_efetiva_camada = esp_fita_mm / (Decimal("1") - sobreposicao)
            n_camadas = Decimal(self._ceil_int(self.parede_isolacao_mm / esp_efetiva_camada))
        else:
            n_camadas = Decimal("0")

        comp_aplicacao_mm = max(Decimal("0"), self.comprimento_espira_media_mm - (Decimal("4") * self.ponta_a))

        self.resultado_iso_principal = self._calcular_aplicacao_fita(
            nome_item="Isolação Principal (Prepreg)",
            fita=self.iso_principal,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=n_camadas,
            comprimento_aplicacao_mm=comp_aplicacao_mm,
            perimetro_mm=self.perimetro_med_reta_mm,
            exigir_espessura=True,
        )

    # ==========================================================================
    # 5. FITAS CONDUTIVA, SEMICONDUTIVA E ACABAMENTO / FIBRA DE VIDRO
    # ==========================================================================
    def _calcular_fita_condutiva(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_fita_condutiva_pct", "50"))
        self.resultado_fita_condutiva = self._calcular_aplicacao_fita(
            nome_item="Fita Condutiva",
            fita=self.fita_condutiva,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=Decimal("1"),
            comprimento_aplicacao_mm=self.comprimento_parte_reta_mm,
            perimetro_mm=self.perimetro_ext_reta_mm,
            exigir_espessura=False,
        )

    def _calcular_fita_semicondutiva(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_semicondutiva_pct", "30"))
        comp_saida_mm = self._dec(self.parametros.get("comprimento_semicondutiva_cabeceira_mm", "200"))
        # 4 saídas de ranhura por bobina completa (2 lados × 2 extremidades)
        comp_total_mm = Decimal("4") * comp_saida_mm

        self.resultado_fita_semicondutiva = self._calcular_aplicacao_fita(
            nome_item="Fita Semicondutiva",
            fita=self.fita_semicondutiva,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=Decimal("1"),
            comprimento_aplicacao_mm=comp_total_mm,
            perimetro_mm=self.perimetro_ext_cabeceira_mm,
            exigir_espessura=False,
        )

    def _calcular_fita_fibra_vidro(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_fibra_vidro_pct", "30"))
        comp_acabamento_mm = self.comprimento_cabeceiras_mm + (Decimal("2") * self.ponta_a)

        self.resultado_fita_fibra_vidro = self._calcular_aplicacao_fita(
            nome_item="Fita / Cadarço de Fibra de Vidro",
            fita=self.fita_fibra_vidro,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=Decimal("1"),
            comprimento_aplicacao_mm=comp_acabamento_mm,
            perimetro_mm=self.perimetro_ext_cabeceira_mm,
            exigir_espessura=False,
        )

    # ==========================================================================
    # 6. ARMALON E TERMORRETRÁTIL
    # ==========================================================================
    def _calcular_armalon(self):
        folga = self._dec(self.parametros.get("folga_tira_armalon_mm", "0"))
        if self.tipo_bobinado == "cavalete":
            comprimento_tira = self.H + Decimal("250")
            formula_tira = "parte_reta + 250 mm (regra da bobina Cavalete)"
        else:
            comprimento_tira = self.H + (self.G / Decimal("2")) + (self.I / Decimal("2"))
            formula_tira = "parte_reta + metade de cada cabeceira"
        if not self.geometria_valida:
            resultado = calcular_manta_antiaderente(
                material=self.armalon_adesivado,
                largura_rolo_mm=self._get_attr(self.armalon_adesivado, "largura_mm"),
                comprimento_rolo_m=self._get_attr(self.armalon_adesivado, "comprimento_rolo_m"),
                largura_secao_mm=0,
                altura_secao_mm=0,
                comprimento_tira_mm=0,
                n_pernas=2,
                n_pecas=self.n_bobinas,
                fator_margem=self.fator_margem,
                folga_tira_mm=folga,
            )
            resultado["motivo_indisponivel"] = self.motivo_geometria_invalida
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
            comprimento_tira_mm=comprimento_tira,
            n_pernas=2,
            n_pecas=self.n_bobinas,
            fator_margem=self.fator_margem,
            folga_tira_mm=folga,
        )
        resultado["base_calculo"] = {
            "formula_comprimento_tira": formula_tira,
            "parte_reta_mm": self.H,
            "cabeceira_a_mm": self.G,
            "cabeceira_b_mm": self.I,
            "comprimento_tira_mm": comprimento_tira,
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
                n_pernas=2,
                n_pecas=self.n_bobinas,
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
            n_pernas=2,
            n_pecas=self.n_bobinas,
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

        metros_bobina = self._dec(self.parametros.get("termoretratil_metros_bobina", "2"))
        comp_rolo_m = self._dec(self._get_attr(self.termoretratil, "comprimento_rolo_m"))
        metros_total = metros_bobina * Decimal(self.n_bobinas)
        metros_total_margem = self._com_margem(metros_total)

        self.resultado_termoretratil = {
            "calculavel": True,
            "motivo_indisponivel": None,
            "material": self.termoretratil,
            "metros_barra": metros_bobina,
            "metros_barra_margem": self._com_margem(metros_bobina),
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_total": self._ceil_int(metros_total / comp_rolo_m) if comp_rolo_m > 0 else 0,
            "rolos_total_margem": self._ceil_int(metros_total_margem / comp_rolo_m) if comp_rolo_m > 0 else 0,
            "base_calculo": {
                "metros_por_bobina": metros_bobina,
                "n_bobinas": self.n_bobinas,
                "comprimento_rolo_m": comp_rolo_m,
            },
        }

    # ==========================================================================
    # 7. QUÍMICOS, RESINAS, MASSAS E SOLDA
    # ==========================================================================
    def _calcular_quimicos_e_solda(self):
        n_bobinas_dec = Decimal(self.n_bobinas)

        # 7.1 Verniz Condutivo (proporcional ao comprimento da parte reta da bobina)
        valido_verniz, erro_verniz = self._validar_material_e_campos(
            "Verniz Condutivo", self.verniz_condutivo, campos_obrigatorios=[]
        )
        if not valido_verniz:
            self.resultado_verniz_condutivo = {"calculavel": False, "motivo_indisponivel": erro_verniz}
        else:
            rend_kg_m = self._dec(self._get_attr(self.verniz_condutivo, "rendimento_kg_m"))
            if rend_kg_m > 0 and self.comprimento_parte_reta_mm > 0:
                kg_bobina = rend_kg_m * (self.comprimento_parte_reta_mm / Decimal("1000"))
                gramas_bobina = kg_bobina * Decimal("1000")
            else:
                gramas_bobina = Decimal("60") if self.H <= Decimal("1000") else Decimal("100")
                kg_bobina = gramas_bobina / Decimal("1000")

            kg_total = kg_bobina * n_bobinas_dec
            kg_total_margem = self._com_margem(kg_total)
            self.resultado_verniz_condutivo = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.verniz_condutivo,
                "gramas_barra": gramas_bobina,
                "kg_barra": kg_bobina,
                "kg_total": kg_total,
                "kg_total_margem": kg_total_margem,
                "componentes": self._explodir_sistema_componentes(self.verniz_condutivo, kg_total, kg_total_margem),
            }

        # 7.2 Resina para consolidação
        resina_valida, erro_resina = self._validar_material_e_campos(
            "Resina para consolidação",
            self.consolidacao_condutores,
            campos_obrigatorios=[],
            campos_opcionais_aviso=[("quantidade_embalagem", "Peso/Volume por embalagem")],
        )
        if not resina_valida:
            self.resultado_resina_consolidacao = {"calculavel": False, "motivo_indisponivel": erro_resina}
        else:
            g_bobina = self._dec(self.parametros.get("resina_consolidacao_gramas_bobina", "60"))
            emb_kg = self._dec(self._get_attr(self.consolidacao_condutores, "quantidade_embalagem") or "5")
            kg_total = (g_bobina / Decimal("1000")) * n_bobinas_dec
            kg_total_margem = self._com_margem(kg_total)
            self.resultado_resina_consolidacao = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.consolidacao_condutores,
                "gramas_barra": g_bobina,
                "kg_total": kg_total,
                "kg_total_margem": kg_total_margem,
                "embalagem_kg": emb_kg,
                "embalagens_total": self._ceil_int(kg_total / emb_kg) if emb_kg > 0 else 0,
                "embalagens_total_margem": self._ceil_int(kg_total_margem / emb_kg) if emb_kg > 0 else 0,
                "componentes": self._explodir_sistema_componentes(self.consolidacao_condutores, kg_total, kg_total_margem),
            }

        # 7.3 Resina de Impregnação (CY)
        valido_cy, erro_cy = self._validar_material_e_campos(
            "Resina de Impregnação (CY)", self.resina_cy, campos_obrigatorios=[]
        )
        if not valido_cy:
            self.resultado_resina_cy = {"calculavel": False, "motivo_indisponivel": erro_cy}
        else:
            g_cy = self._dec(self.parametros.get("resina_cy_gramas_bobina", "80"))
            cy_total = (g_cy / Decimal("1000")) * n_bobinas_dec
            cy_margem = self._com_margem(cy_total)
            self.resultado_resina_cy = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.resina_cy,
                "gramas_barra": g_cy,
                "kg_total": cy_total,
                "kg_total_margem": cy_margem,
                "componentes": self._explodir_sistema_componentes(self.resina_cy, cy_total, cy_margem),
            }

        # 7.4 Resina / Tinta de Acabamento (F)
        valido_f, erro_f = self._validar_material_e_campos(
            "Resina / Tinta de Acabamento (F)", self.resina_f, campos_obrigatorios=[]
        )
        if not valido_f:
            self.resultado_resina_f = {"calculavel": False, "motivo_indisponivel": erro_f}
        else:
            g_f = self._dec(self.parametros.get("resina_f_gramas_bobina", "140"))
            f_total = (g_f / Decimal("1000")) * n_bobinas_dec
            f_margem = self._com_margem(f_total)
            self.resultado_resina_f = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.resina_f,
                "gramas_barra": g_f,
                "kg_total": f_total,
                "kg_total_margem": f_margem,
                "componentes": self._explodir_sistema_componentes(self.resina_f, f_total, f_margem),
            }

        valido_tinta, erro_tinta = self._validar_material_e_campos(
            "Tinta", self.tinta_acabamento, campos_obrigatorios=[],
            campos_opcionais_aviso=[("quantidade_embalagem", "Peso por embalagem")],
        )
        if not valido_tinta:
            self.resultado_tinta = {"calculavel": False, "motivo_indisponivel": erro_tinta}
        else:
            gramas_tinta = self._dec(self.parametros.get("tinta_gramas_bobina", "60"))
            tinta_kg = (gramas_tinta / Decimal("1000")) * n_bobinas_dec
            tinta_margem = self._com_margem(tinta_kg)
            embalagem = self._dec(self._get_attr(self.tinta_acabamento, "quantidade_embalagem") or 0)
            self.resultado_tinta = {
                "calculavel": True, "motivo_indisponivel": None, "material": self.tinta_acabamento,
                "gramas_barra": gramas_tinta, "kg_total": tinta_kg, "kg_total_margem": tinta_margem,
                "embalagem_kg": embalagem,
                "embalagens_total": self._ceil_int(tinta_kg / embalagem) if embalagem > 0 else 0,
                "embalagens_total_margem": self._ceil_int(tinta_margem / embalagem) if embalagem > 0 else 0,
                "componentes": self._explodir_sistema_componentes(self.tinta_acabamento, tinta_kg, tinta_margem),
            }

        # 7.5 Massa Condutiva
        valido_massa, erro_massa = self._validar_material_e_campos(
            "Massa Condutiva", self.massa_condutiva, campos_obrigatorios=[]
        )
        if not valido_massa:
            self.resultado_massa_condutiva = {"calculavel": False, "motivo_indisponivel": erro_massa}
        else:
            massa_total = (Decimal("1.4") / Decimal("5")) * n_bobinas_dec
            massa_margem = self._com_margem(massa_total)
            componentes = self._explodir_sistema_componentes(self.massa_condutiva, massa_total, massa_margem)
            if not componentes:
                componentes = self._explodir_sistema_componentes(
                    {"nome": "Massa Condutiva", "proporcao_mistura": "100:40"},
                    massa_total,
                    massa_margem,
                )
            comp_a = componentes[0] if componentes else {}
            comp_b = componentes[1] if len(componentes) > 1 else {}
            massa_a = Decimal(str(comp_a.get("kg_total", 0) or 0))
            massa_b = Decimal(str(comp_b.get("kg_total", 0) or 0))
            self.resultado_massa_condutiva = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.massa_condutiva,
                "comp_a_kg_total": massa_a,
                "comp_b_kg_total": massa_b,
                "total_kg": massa_total,
                "total_kg_margem": massa_margem,
                "componentes": componentes,
            }

        # 7.6 Vareta de Solda / Brasagem (Silfoscoper: 5 varetas/terminal = 10 varetas/bobina)
        valido_solda, erro_solda = self._validar_material_e_campos(
            "Vareta de Solda / Brasagem", self.silfoscoper, campos_obrigatorios=[]
        )
        if not valido_solda:
            self.resultado_silfoscoper = {"calculavel": False, "motivo_indisponivel": erro_solda}
        else:
            varetas_bobina = int(self.parametros.get("silfoscoper_varetas_bobina", 10))
            peso_vareta_g = self._dec(self.parametros.get("silfoscoper_peso_vareta_g", "19"))
            varetas_total = varetas_bobina * self.n_bobinas
            varetas_margem = self._ceil_int(self._com_margem(Decimal(varetas_total)))
            kg_total = (Decimal(varetas_total) * peso_vareta_g) / Decimal("1000")
            kg_margem = (Decimal(varetas_margem) * peso_vareta_g) / Decimal("1000")
            self.resultado_silfoscoper = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.silfoscoper,
                "varetas_barra": varetas_bobina,
                "varetas_total": varetas_total,
                "varetas_total_margem": varetas_margem,
                "peso_vareta_g": peso_vareta_g,
                "kg_total": kg_total,
                "kg_total_margem": kg_margem,
            }
