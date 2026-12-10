from decimal import Decimal, ROUND_CEILING
import math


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
        consolidacao_condutores=None,  # Ex.: Iso 3004 A/B (ResinaVerniz)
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
        comprimento_transposicao_mm=40,
        n_transposicao=None,
        parametros: dict | None = None,
    ):
        self.dados_estator = dados_estator or {}
        self.dados_geometricos = dados_geometricos or {}
        self.dados_croqui = dados_croqui or {}
        self.parametros = parametros or {}

        # Lista estruturada de alertas/pendências para exibição na tela
        self.pendencias: list[dict] = []

        # Materiais selecionados (aceita Model Django ou dict)
        self.condutor = condutor
        self.iso_condutores = iso_condutores
        self.iso_entre_colunas = isolacao_entre_colunas
        self.tipo_construcao = tipo_construcao or "simples"
        self.comprimento_transposicao_mm = self._dec(comprimento_transposicao_mm)
        self.n_transposicao = n_transposicao
        self.iso_principal = iso_principal
        self.consolidacao_condutores = consolidacao_condutores
        self.fita_semicondutiva = fita_semicondutiva
        self.fita_fibra_vidro = fita_fibra_vidro
        self.armalon_adesivado = armalon_adesivado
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
        try:
            transposicoes = self.n_transposicao if self.n_transposicao is not None else self.n_condutores * 2
            transposicoes_decimal = Decimal(str(transposicoes))
            self._transposicao_valida = (
                transposicoes_decimal >= 0
                and transposicoes_decimal == transposicoes_decimal.to_integral_value()
            )
            self.n_transposicao = int(transposicoes_decimal) if self._transposicao_valida else 0
        except Exception:
            self._transposicao_valida = False
            self.n_transposicao = 0
        if not self._transposicao_valida:
            self._registrar_pendencia(
                "Isola??o da transposi??o",
                "A quantidade de transposi??es deve ser um inteiro n?o negativo.",
                tipo="erro",
            )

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
        self._calcular_isolacao_transposicao()
        self._calcular_isolacao_principal()
        self._calcular_fita_semicondutiva()
        self._calcular_fita_fibra_vidro()
        self._calcular_armalon()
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

    def _registrar_pendencia(self, item: str, motivo: str, tipo: str = "erro"):
        """
        Registra uma pendência técnica para exibir ao usuário.
        tipo: 'erro' (impede o cálculo do item) | 'aviso' (cálculo parcial, ex.: sem rolos)
        """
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
        """
        Verifica se o material foi selecionado e se os atributos técnicos obrigatórios
        são maiores que zero. Retorna (valido, mensagem_erro).
        """
        if material is None:
            msg = f"Material não selecionado no orçamento. Não é possível calcular {nome_item}."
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
                    f"'{nome_mat}' está sem {', '.join(avisos)} no cadastro (quantidade de rolos/embalagens não calculada).",
                    tipo="aviso",
                )

        return True, None

    def _explodir_sistema_componentes(self, material_quimico, kg_total: Decimal, kg_total_margem: Decimal) -> list[dict]:
        if material_quimico is None or isinstance(material_quimico, dict):
            return []
        if not hasattr(material_quimico, "componentes_mistura"):
            return []

        itens = list(material_quimico.componentes_mistura.select_related("componente").all())
        if not itens:
            return []

        soma_partes = sum((self._dec(item.proporcao) for item in itens), Decimal("0"))
        if soma_partes <= 0:
            return []

        resultado = []
        for item in itens:
            fracao = self._dec(item.proporcao) / soma_partes
            resultado.append({
                "papel": item.get_papel_display(),
                "codigo_material": item.componente.codigo_material,
                "nome": item.componente.nome,
                "proporcao": item.proporcao,
                "kg_total": kg_total * fracao,
                "kg_total_margem": kg_total_margem * fracao,
            })
        return resultado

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
            if distribuicao_invalida:
                self.motivo_geometria_invalida = "A distribuicao Roebel exige N par; a variante dupla exige N >= 4."
            elif transposicao_sem_espessura:
                self.motivo_geometria_invalida = "O material de transposi??o selecionado precisa ter espessura positiva cadastrada."
            elif colunas_sem_espessura:
                self.motivo_geometria_invalida = "O material entre colunas selecionado precisa ter espessura positiva cadastrada."
            if valido_cond:
                self._registrar_pendencia("Geometria da Barra", self.motivo_geometria_invalida, tipo="erro")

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

        valido, erro = self._validar_material_e_campos(
            nome_item,
            fita,
            campos_obrigatorios=campos_req,
            campos_opcionais_aviso=[("comprimento_rolo_m", "Comprimento do rolo (m)")],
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

        return {
            "calculavel": True,
            "motivo_indisponivel": None,
            "material": fita,
            "voltas_barra": self._ceil_int(voltas_totais_exact),
            "camadas": n_camadas,
            "sobreposicao_pct": sobreposicao_pct,
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_barra": rolos_barra,
            "rolos_barra_margem": rolos_barra_margem,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
        }

    # ==========================================================================
    # 3. FITA ISOLANTE PRINCIPAL (PREPREG)
    # ==========================================================================
    def _calcular_isolacao_transposicao(self):
        material = self.iso_condutores
        metros_barra = (
            self.comprimento_transposicao_mm * Decimal(self.n_transposicao) / Decimal("1000")
        )
        metros_total = metros_barra * Decimal(self.n_barras)
        metros_total_margem = self._com_margem(metros_total)
        comprimento_rolo = self._dec(self._get_attr(material, "comprimento_rolo_m"))
        if not self._transposicao_valida:
            motivo = "A quantidade de transposi??es deve ser um inteiro n?o negativo."
        elif material is None:
            motivo = "Material de isola??o da transposi??o n?o selecionado."
        elif self.comprimento_transposicao_mm <= 0:
            motivo = "O comprimento por transposi??o deve ser positivo."
        else:
            motivo = None

        self.resultado_iso_transposicao = {
            "calculavel": motivo is None,
            "motivo_indisponivel": motivo,
            "material": material,
            "comprimento_transposicao_mm": self.comprimento_transposicao_mm,
            "n_transposicao": self.n_transposicao,
            "metros_barra": metros_barra,
            "metros_barra_margem": self._com_margem(metros_barra),
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_total_margem": self._ceil_int(metros_total_margem / comprimento_rolo) if comprimento_rolo > 0 else 0,
        }

    def _calcular_isolacao_principal(self):
        sobreposicao_pct = self._dec(self.parametros.get("sobreposicao_iso_principal_pct", "50"))
        esp_fita_mm = self._dec(self._get_attr(self.iso_principal, "espessura_mm"))
        sobreposicao = sobreposicao_pct / Decimal("100")

        if esp_fita_mm > 0 and (Decimal("1") - sobreposicao) > 0 and self.parede_isolacao_mm > 0:
            esp_efetiva_camada = esp_fita_mm / (Decimal("1") - sobreposicao)
            n_camadas = Decimal(self._ceil_int(self.parede_isolacao_mm / esp_efetiva_camada))
        else:
            n_camadas = Decimal("0")

        trechos = [
            (self.comprimento_parte_reta_mm, self.perimetro_med_reta_mm),
            (self.comprimento_cabeceiras_mm, self.perimetro_med_cabeceira_mm),
        ]

        self.resultado_iso_principal = self._calcular_aplicacao_fita(
            nome_item="Isolação Principal (Prepreg)",
            fita=self.iso_principal,
            sobreposicao_pct=sobreposicao_pct,
            n_camadas=n_camadas,
            trechos=trechos,
            exigir_espessura=True,
        )

    # ==========================================================================
    # 4. FITA SEMICONDUTIVA
    # ==========================================================================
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
        if not self.geometria_valida:
            msg = f"Não é possível calcular Armalon Adesivado: {self.motivo_geometria_invalida}"
            self.resultado_armalon = {"calculavel": False, "motivo_indisponivel": msg}
            return

        valido, erro = self._validar_material_e_campos(
            "Isolação Antiaderente (Armalon)",
            self.armalon_adesivado,
            campos_obrigatorios=[("largura_mm", "Largura do rolo/manta (mm)")],
            campos_opcionais_aviso=[("comprimento_rolo_m", "Comprimento do rolo (m)")],
        )
        if not valido:
            self.resultado_armalon = {"calculavel": False, "motivo_indisponivel": erro}
            return

        largura_rolo_mm = self._dec(self._get_attr(self.armalon_adesivado, "largura_mm"))
        comprimento_rolo_m = self._dec(self._get_attr(self.armalon_adesivado, "comprimento_rolo_m"))

        perimetro_corte_mm = self.perimetro_ext_reta_mm
        n_faixas_barra = self._ceil_int(self.comprimento_isolado_mm / largura_rolo_mm) if self.comprimento_isolado_mm > 0 else 0

        comprimento_consumido_barra_mm = Decimal(n_faixas_barra) * perimetro_corte_mm
        metros_barra = comprimento_consumido_barra_mm / Decimal("1000")
        metros_barra_margem = self._com_margem(metros_barra)

        metros_total = metros_barra * Decimal(self.n_barras)
        metros_total_margem = self._com_margem(metros_total)

        if comprimento_rolo_m > 0:
            rolos_barra = self._ceil_int(metros_barra / comprimento_rolo_m)
            rolos_total = self._ceil_int(metros_total / comprimento_rolo_m)
            rolos_total_margem = self._ceil_int(metros_total_margem / comprimento_rolo_m)
        else:
            rolos_barra = rolos_total = rolos_total_margem = 0

        self.resultado_armalon = {
            "calculavel": True,
            "motivo_indisponivel": None,
            "material": self.armalon_adesivado,
            "n_faixas_barra": n_faixas_barra,
            "metros_barra": metros_barra,
            "metros_barra_margem": metros_barra_margem,
            "metros_total": metros_total,
            "metros_total_margem": metros_total_margem,
            "rolos_barra": rolos_barra,
            "rolos_total": rolos_total,
            "rolos_total_margem": rolos_total_margem,
        }

    # ==========================================================================
    # 7. TERMORRETRÁTIL
    # ==========================================================================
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
        }

    # ==========================================================================
    # 8. QUÍMICOS, RESINAS, SOLDA E MASSA CONDUTIVA
    # ==========================================================================
    def _calcular_quimicos_e_solda(self):
        n_barras_dec = Decimal(self.n_barras)

        # 8.1 Verniz Condutivo
        valido_verniz, erro_verniz = self._validar_material_e_campos(
            "Verniz Condutivo", self.verniz_condutivo, campos_obrigatorios=[]
        )
        if not valido_verniz:
            self.resultado_verniz_condutivo = {"calculavel": False, "motivo_indisponivel": erro_verniz}
        else:
            verniz_g_barra = Decimal("30") if self.comprimento_parte_reta_mm <= Decimal("1000") else Decimal("50")
            verniz_kg_barra = verniz_g_barra / Decimal("1000")
            verniz_kg_total = verniz_kg_barra * n_barras_dec
            verniz_kg_total_margem = self._com_margem(verniz_kg_total)
            self.resultado_verniz_condutivo = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.verniz_condutivo,
                "gramas_barra": verniz_g_barra,
                "kg_barra": verniz_kg_barra,
                "kg_total": verniz_kg_total,
                "kg_total_margem": verniz_kg_total_margem,
                "componentes": self._explodir_sistema_componentes(
                    self.verniz_condutivo, verniz_kg_total, verniz_kg_total_margem
                ),
            }

        # 8.2 Consolidação Condutores (Iso 3004 A/B)
        valido_3004, erro_3004 = self._validar_material_e_campos(
            "Consolidação de Condutores (Iso 3004 A/B)",
            self.consolidacao_condutores,
            campos_obrigatorios=[],
            campos_opcionais_aviso=[("quantidade_embalagem", "Peso/Volume por embalagem")],
        )
        if not valido_3004:
            self.resultado_iso_3004 = {"calculavel": False, "motivo_indisponivel": erro_3004}
        else:
            iso3004_g_barra = self._dec(self.parametros.get("iso3004_gramas_barra", "30"))
            embalagem_iso3004_kg = self._dec(
                self._get_attr(self.consolidacao_condutores, "quantidade_embalagem")
                or self.parametros.get("iso3004_embalagem_kg", "5")
            )
            iso3004_kg_total = (iso3004_g_barra / Decimal("1000")) * n_barras_dec
            iso3004_kg_total_margem = self._com_margem(iso3004_kg_total)
            self.resultado_iso_3004 = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.consolidacao_condutores,
                "gramas_barra": iso3004_g_barra,
                "kg_total": iso3004_kg_total,
                "kg_total_margem": iso3004_kg_total_margem,
                "embalagem_kg": embalagem_iso3004_kg,
                "embalagens_total": (
                    self._ceil_int(iso3004_kg_total / embalagem_iso3004_kg)
                    if embalagem_iso3004_kg > 0 else 0
                ),
                "embalagens_total_margem": (
                    self._ceil_int(iso3004_kg_total_margem / embalagem_iso3004_kg)
                    if embalagem_iso3004_kg > 0 else 0
                ),
                "componentes": self._explodir_sistema_componentes(
                    self.consolidacao_condutores, iso3004_kg_total, iso3004_kg_total_margem
                ),
            }

        # 8.3 Resina CY (40 g/barra)
        valido_cy, erro_cy = self._validar_material_e_campos(
            "Resina de Impregnação (CY)", self.resina_cy, campos_obrigatorios=[]
        )
        if not valido_cy:
            self.resultado_resina_cy = {"calculavel": False, "motivo_indisponivel": erro_cy}
        else:
            cy_kg_total = (Decimal("40") / Decimal("1000")) * n_barras_dec
            cy_kg_total_margem = self._com_margem(cy_kg_total)
            self.resultado_resina_cy = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.resina_cy,
                "gramas_barra": Decimal("40"),
                "kg_total": cy_kg_total,
                "kg_total_margem": cy_kg_total_margem,
                "componentes": self._explodir_sistema_componentes(
                    self.resina_cy, cy_kg_total, cy_kg_total_margem
                ),
            }

        # 8.4 Resina F (70 g/barra)
        valido_f, erro_f = self._validar_material_e_campos(
            "Resina / Tinta de Acabamento (F)", self.resina_f, campos_obrigatorios=[]
        )
        if not valido_f:
            self.resultado_resina_f = {"calculavel": False, "motivo_indisponivel": erro_f}
        else:
            f_kg_total = (Decimal("70") / Decimal("1000")) * n_barras_dec
            f_kg_total_margem = self._com_margem(f_kg_total)
            self.resultado_resina_f = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.resina_f,
                "gramas_barra": Decimal("70"),
                "kg_total": f_kg_total,
                "kg_total_margem": f_kg_total_margem,
                "componentes": self._explodir_sistema_componentes(
                    self.resina_f, f_kg_total, f_kg_total_margem
                ),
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
            self.resultado_massa_condutiva = {"calculavel": False, "motivo_indisponivel": erro_massa}
        else:
            massa_a_kg_total = (Decimal("1.0") / Decimal("10")) * n_barras_dec
            massa_b_kg_total = (Decimal("0.4") / Decimal("10")) * n_barras_dec
            massa_total_kg = massa_a_kg_total + massa_b_kg_total
            massa_total_kg_margem = self._com_margem(massa_total_kg)

            componentes_massa = self._explodir_sistema_componentes(
                self.massa_condutiva, massa_total_kg, massa_total_kg_margem
            )
            if not componentes_massa:
                componentes_massa = [
                    {
                        "papel": "Componente A (Base)",
                        "codigo_material": None,
                        "nome": "Massa Condutiva - Parte A",
                        "proporcao": Decimal("100"),
                        "kg_total": massa_a_kg_total,
                        "kg_total_margem": self._com_margem(massa_a_kg_total),
                    },
                    {
                        "papel": "Componente B (Endurecedor)",
                        "codigo_material": None,
                        "nome": "Massa Condutiva - Parte B",
                        "proporcao": Decimal("40"),
                        "kg_total": massa_b_kg_total,
                        "kg_total_margem": self._com_margem(massa_b_kg_total),
                    },
                ]

            self.resultado_massa_condutiva = {
                "calculavel": True,
                "motivo_indisponivel": None,
                "material": self.massa_condutiva,
                "comp_a_kg_total": massa_a_kg_total,
                "comp_a_kg_total_margem": self._com_margem(massa_a_kg_total),
                "comp_b_kg_total": massa_b_kg_total,
                "comp_b_kg_total_margem": self._com_margem(massa_b_kg_total),
                "total_kg": massa_total_kg,
                "total_kg_margem": massa_total_kg_margem,
                "conjuntos_10_barras": self._ceil_int(n_barras_dec / Decimal("10")),
                "componentes": componentes_massa,
            }