import re
import struct
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from cadastros.models import Fornecedor, UnidadeMedida
from materiais.models import (
    Calco,
    ClasseTermica,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)


# ==============================================================================
# LEITOR NATIVO BIFF8 (.XLS SANKHYA) — SEM DEPENDÊNCIAS EXTERNAS
# ==============================================================================
def _read_ole2_stream(data: bytes, target_names=("workbook", "book")) -> bytes:
    if data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("Arquivo não possui cabeçalho OLE2 (.xls BIFF8) válido.")
    sec_shift = struct.unpack_from("<H", data, 30)[0]
    sec_size = 1 << sec_shift
    num_fat_secs = struct.unpack_from("<I", data, 44)[0]
    dir_first_sec = struct.unpack_from("<I", data, 48)[0]
    difat_first_sec = struct.unpack_from("<I", data, 68)[0]
    num_difat_secs = struct.unpack_from("<I", data, 72)[0]

    def sec_offset(sec_id):
        return (sec_id + 1) * sec_size

    difat = list(struct.unpack_from("<109I", data, 76))
    cur = difat_first_sec
    for _ in range(num_difat_secs):
        if cur >= 0xFFFFFFFE:
            break
        entries = struct.unpack_from(f"<{sec_size // 4}I", data, sec_offset(cur))
        difat.extend(entries[:-1])
        cur = entries[-1]

    fat = []
    for sec_id in difat[:num_fat_secs]:
        if sec_id >= 0xFFFFFFFE:
            continue
        fat.extend(struct.unpack_from(f"<{sec_size // 4}I", data, sec_offset(sec_id)))

    def read_chain(start_sec, size=None):
        out = bytearray()
        s = start_sec
        visited = set()
        while s < 0xFFFFFFFE and s not in visited:
            visited.add(s)
            off = sec_offset(s)
            out.extend(data[off : off + sec_size])
            if size is not None and len(out) >= size:
                return bytes(out[:size])
            s = fat[s]
        return bytes(out)

    dir_bytes = read_chain(dir_first_sec)
    for i in range(0, len(dir_bytes), 128):
        entry = dir_bytes[i : i + 128]
        if len(entry) < 128:
            break
        name_len = struct.unpack_from("<H", entry, 64)[0]
        if name_len <= 2:
            continue
        name = entry[: name_len - 2].decode("utf-16le", errors="ignore")
        if entry[66] == 2 and name.lower() in target_names:
            start_sec = struct.unpack_from("<I", entry, 116)[0]
            stream_size = struct.unpack_from("<I", entry, 120)[0]
            return read_chain(start_sec, stream_size)
    raise ValueError("Stream Workbook não encontrado no arquivo .xls.")


def _decode_rk(rk: int):
    is_mul100 = bool(rk & 1)
    is_int = bool(rk & 2)
    if is_int:
        val = float(struct.unpack("<i", struct.pack("<I", rk))[0] >> 2)
    else:
        val = struct.unpack("<d", struct.pack("<II", 0, rk & 0xFFFFFFFC))[0]
    if is_mul100:
        val /= 100.0
    return int(val) if val.is_integer() else val


class _SSTReader:
    def __init__(self, chunks):
        self.chunks = chunks
        self.c_idx = 0
        self.pos = 0

    def ensure(self):
        while self.c_idx < len(self.chunks) and self.pos >= len(self.chunks[self.c_idx]):
            self.c_idx += 1
            self.pos = 0

    def read_bytes(self, n):
        out = bytearray()
        while len(out) < n:
            self.ensure()
            chunk = self.chunks[self.c_idx]
            take = min(n - len(out), len(chunk) - self.pos)
            out.extend(chunk[self.pos : self.pos + take])
            self.pos += take
        return bytes(out)

    def read_biff8_string(self):
        self.ensure()
        cch = struct.unpack("<H", self.read_bytes(2))[0]
        flags = self.read_bytes(1)[0]
        is_16 = bool(flags & 0x01)
        has_ext = bool(flags & 0x04)
        has_rich = bool(flags & 0x08)
        n_runs = struct.unpack("<H", self.read_bytes(2))[0] if has_rich else 0
        ext_len = struct.unpack("<I", self.read_bytes(4))[0] if has_ext else 0

        chars = []
        rem = cch
        while rem > 0:
            if self.pos >= len(self.chunks[self.c_idx]):
                self.c_idx += 1
                self.pos = 0
                is_16 = bool(self.read_bytes(1)[0] & 0x01)
            chunk = self.chunks[self.c_idx]
            char_size = 2 if is_16 else 1
            take_chars = min(rem, (len(chunk) - self.pos) // char_size)
            raw = chunk[self.pos : self.pos + take_chars * char_size]
            self.pos += take_chars * char_size
            chars.append(
                raw.decode("utf-16le", errors="replace")
                if is_16
                else raw.decode("latin1", errors="replace")
            )
            rem -= take_chars

        if n_runs:
            self.read_bytes(4 * n_runs)
        if ext_len:
            self.read_bytes(ext_len)
        return "".join(chars)


def ler_linhas_sankhya_xls(caminho_xls: str) -> list[dict]:
    with open(caminho_xls, "rb") as f:
        wb_bytes = _read_ole2_stream(f.read())

    pos = 0
    recs = []
    while pos + 4 <= len(wb_bytes):
        rt, rl = struct.unpack_from("<HH", wb_bytes, pos)
        pos += 4
        recs.append((rt, wb_bytes[pos : pos + rl]))
        pos += rl

    sst = []
    sheets = []
    in_globals = False
    i = 0
    while i < len(recs):
        rt, payload = recs[i]
        if rt == 0x0809:
            sub_type = struct.unpack_from("<H", payload, 2)[0] if len(payload) >= 4 else 0
            if sub_type == 0x0005:
                in_globals = True
            else:
                in_globals = False
                sheets.append({})
        elif rt == 0x00FC and in_globals:
            chunks = [payload[8:]]
            while i + 1 < len(recs) and recs[i + 1][0] == 0x003C:
                i += 1
                chunks.append(recs[i][1])
            unique_count = struct.unpack_from("<I", payload, 4)[0]
            reader = _SSTReader(chunks)
            for _ in range(unique_count):
                sst.append(reader.read_biff8_string())
        elif not in_globals and sheets:
            cells = sheets[-1]
            if rt == 0x00FD:
                r, c, _, idx = struct.unpack_from("<HHHI", payload, 0)
                cells[(r, c)] = sst[idx] if idx < len(sst) else ""
            elif rt == 0x0204:
                r, c, _ = struct.unpack_from("<HHH", payload, 0)
                cells[(r, c)] = _SSTReader([payload[6:]]).read_biff8_string()
            elif rt == 0x0203:
                r, c, _, val = struct.unpack_from("<HHHd", payload, 0)
                cells[(r, c)] = int(val) if val.is_integer() else val
            elif rt == 0x027E:
                r, c, _, rk = struct.unpack_from("<HHHI", payload, 0)
                cells[(r, c)] = _decode_rk(rk)
            elif rt == 0x00BD:
                r, first_c = struct.unpack_from("<HH", payload, 0)
                last_c = struct.unpack_from("<H", payload, len(payload) - 2)[0]
                off = 4
                for c in range(first_c, last_c + 1):
                    _, rk = struct.unpack_from("<HI", payload, off)
                    cells[(r, c)] = _decode_rk(rk)
                    off += 6
        i += 1

    cells = next((s for s in sheets if s), {})
    max_r = max((r for r, _ in cells), default=0)

    # Localiza linha de cabeçalho ("Código", "Descrição", ...)
    header_row = 2
    for r in range(min(10, max_r + 1)):
        vals = [str(cells.get((r, c), "")).strip().lower() for c in range(7)]
        if "código" in vals or "codigo" in vals:
            header_row = r
            break

    itens = []
    for r in range(header_row + 1, max_r + 1):
        cod_raw = cells.get((r, 0), "")
        if cod_raw in ("", None, 0, "0"):
            continue
        cod_str = str(int(cod_raw)) if isinstance(cod_raw, (int, float)) else str(cod_raw).strip()
        desc = " ".join(str(cells.get((r, 2), "")).split()).strip()
        grupo = " ".join(str(cells.get((r, 3), "")).split()).strip().upper()
        un = str(cells.get((r, 1), "")).strip().upper()
        ncm_raw = cells.get((r, 4), "")
        if isinstance(ncm_raw, (int, float)):
            ncm = str(int(ncm_raw)) if ncm_raw else ""
        else:
            ncm = str(ncm_raw).strip()
            if ncm.endswith(".0"):
                ncm = ncm[:-2]
        if ncm in ("0", "00000000"):
            ncm = ""
        elif ncm.isdigit() and len(ncm) == 7:
            ncm = ncm.zfill(8)
        usado_como = str(cells.get((r, 5), "")).strip()
        if not desc or desc.startswith("<") or "(TERCEIROS)" in desc.upper():
            continue
        itens.append(
            {
                "codigo": cod_str,
                "unidade": un,
                "descricao": desc,
                "grupo": grupo,
                "ncm": ncm,
                "usado_como": usado_como,
            }
        )
    return itens


# ==============================================================================
# HELPERS DE PARSING DIMENSIONAL E FORNECEDORES
# ==============================================================================
def _dec(val: str | float | int | None, places: str | None = None) -> Decimal | None:
    if val is None:
        return None
    s = str(val).strip().replace(",", ".")
    if not s:
        return None
    d = Decimal(s)
    return d.quantize(Decimal(places)) if places else d


def _detectar_fornecedor(desc_up: str, cache_forn: dict[str, Fornecedor]) -> Fornecedor | None:
    regras = [
        (("CORALGLASS", "CORAL TERM", "CORALTERM", "CORALTHERM", "INVERTERM", "INVETERM"), "São Marco"),
        (("POLIGLAS", "POLIGLASS", "DAGLASS"), "PPE"),
        (("CORONASHIELD", "SISAPOR", "SISATHERM", "ACUFLEX", "EPOFLEX"), "Von Roll"),
        (("DMI", "1230G", "1230M", "1278J", "DELPOMART", "DELPORMAT", "HYPERSEAL", "KREMKITT", "PULEX", "TRIVOLTHERM"), "Krempel"),
        (("ARALDITE", "ARADUR"), "Huntsman"),
        (("NOMEX", "KAPTON"), "DuPont"),
        (("ISOLASIL", "ISOBOND", "ISO 300", "ISO 961", "ISO 1720", "ISO 1822", "ISO 218", "ISO 133", "ISO 135", "ISO 136"), "Isolasil"),
        (("SISTEMA 90", "SISTEMA 91", "AEPI", "MATEX"), "AEPI"),
        (("WEG", "WEGLACK", "LACKTERM"), "WEG"),
        (("HARRIS", "SILPHOSCOPER", "SILFOSCOPER", "AGFOS"), "Rhomos"),
    ]
    for termos, nome_forn in regras:
        if any(t in desc_up for t in termos):
            if nome_forn not in cache_forn:
                obj, _ = Fornecedor.objects.get_or_create(nome=nome_forn)
                cache_forn[nome_forn] = obj
            return cache_forn[nome_forn]
    return None


def _mapear_grupo_sankhya(grupo_raw: str) -> str:
    validos = {c[0] for c in Material.GrupoSankhya.choices}
    if grupo_raw in validos:
        return grupo_raw
    return Material.GrupoSankhya.OUTROS


def _extrair_numeros_mm(texto: str) -> list[Decimal]:
    return [Decimal(m.replace(",", ".")) for m in re.findall(r"(\d+(?:[.,]\d+)?)", texto)]


# ==============================================================================
# CLASSIFICADOR E PARSER POR FAMÍLIA RELEVANTE PARA CÁLCULOS E BOM
# ==============================================================================
def classificar_item_sankhya(item: dict) -> tuple[type[Material], dict] | None:
    desc = item["descricao"]
    up = desc.upper()
    grupo = item["grupo"]

    # Ignora itens administrativos, imobilizados de oficina, EPIs, veículos, etc.
    if item["usado_como"] in ("Imobilizado", "Terceiros", "Venda (fabricação própria)"):
        # Exceção apenas se for sensor PT100 de medição
        if "PT100" not in up and "PT-100" not in up:
            return None

    # ------------------------------------------------------------------
    # 1. CONDUTORES DE COBRE (Núcleo Cálculos)
    # ------------------------------------------------------------------
    if grupo == "CONDUTORES":
        if any(ign in up for ign in ("SUCATA", "CURVA EM A", "CH FQ")):
            return None
        m_dims = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+[.,]\d+)", up)
        largura = altura = larg_iso = alt_iso = None
        if m_dims:
            d1 = Decimal(m_dims.group(1).replace(",", "."))
            d2 = Decimal(m_dims.group(2).replace(",", "."))
            altura = min(d1, d2).quantize(Decimal("0.001"))
            largura = max(d1, d2).quantize(Decimal("0.001"))

        if "SEM ISOLACAO" in up or "COBRE NU" in up:
            cat_iso = Condutor.CategoriaIsolacao.NU
            tipo_iso = "Cobre Nu"
            classe = ""
            acrescimo = Decimal("0.000")
        elif "POLIMIDA" in up or "POLIAMIDA" in up:
            cat_iso = Condutor.CategoriaIsolacao.POLIIMIDA_ARAMIDA
            tipo_iso = "2 Poliimida + 2 Aramida"
            classe = ClasseTermica.H
            acrescimo = Decimal("0.360")
        elif "ESMALTE + FIBRA" in up:
            cat_iso = Condutor.CategoriaIsolacao.ESMALTADO_VIDRO
            tipo_iso = "Esmalte + Fibra de Vidro"
            classe = ClasseTermica.H
            acrescimo = Decimal("0.300")
        elif any(k in up for k in ("ESMALTADO", "INVERTERM", "INVETERM", "CORALTHERM", "CORALTERM", "CORAL TERM")):
            cat_iso = (
                Condutor.CategoriaIsolacao.FIBRA_VIDRO
                if "HG" in up
                else Condutor.CategoriaIsolacao.ESMALTADO
            )
            tipo_iso = desc.split("-")[-1].strip() if "-" in desc else "Esmaltado Classe 180"
            classe = ClasseTermica.N if ("200" in up or "CORALTHERM" in up or "CORALTERM" in up or "CORAL TERM" in up) else ClasseTermica.H
            acrescimo = Decimal("0.110")
        else:
            cat_iso = Condutor.CategoriaIsolacao.FIBRA_VIDRO
            tipo_iso = desc.split("-")[-1].strip() if "-" in desc else "Fibra de Vidro"
            classe = ClasseTermica.H
            acrescimo = Decimal("0.150") if "ER1" in up else Decimal("0.300")

        if largura is not None and altura is not None:
            larg_iso = (largura + acrescimo).quantize(Decimal("0.001"))
            alt_iso = (altura + acrescimo).quantize(Decimal("0.001"))

        return Condutor, {
            "material_condutor": Condutor.MaterialCondutor.COBRE,
            "forma": Condutor.Forma.RETANGULAR,
            "categoria_isolacao": cat_iso,
            "tipo_isolacao": tipo_iso[:100],
            "largura_mm": largura,
            "altura_mm": altura,
            "largura_isolacao_mm": larg_iso,
            "altura_isolacao_mm": alt_iso,
            "classe_termica": classe,
        }

    # ------------------------------------------------------------------
    # 2. SENSORES DE TEMPERATURA (PT100 / Termopar)
    # ------------------------------------------------------------------
    if any(k in up for k in ("PT100", "PT-100", "PT 100", "TERMOPAR")) and "CALCO" not in up and "CABO DE SILICONE" not in up and "CONTROLADOR" not in up:
        tipo_s = SensorTemperatura.TipoSensor.TERMOPAR if ("TERMOPAR" in up and "PT100" not in up) else SensorTemperatura.TipoSensor.PT100
        cfg = SensorTemperatura.ConfiguracaoElemento.DUPLO if "DUPLO" in up else SensorTemperatura.ConfiguracaoElemento.SIMPLES
        fios = 6 if ("6X" in up or cfg == SensorTemperatura.ConfiguracaoElemento.DUPLO) else 3
        iso_cabo = "PTFE / Teflon" if "TEFLON" in up else ("Silicone" if "SILICONE" in up else "")
        comp_cabo = None
        m_cabo = re.search(r"(\d+)\s*MM\s*$", up)
        if m_cabo and int(m_cabo.group(1)) >= 1000:
            comp_cabo = (Decimal(m_cabo.group(1)) / Decimal("1000")).quantize(Decimal("0.01"))
        else:
            m_m = re.search(r"X\s*(\d+(?:[.,]\d+)?)\s*M\b", up)
            if m_m:
                comp_cabo = _dec(m_m.group(1), "0.01")
        return SensorTemperatura, {
            "tipo_sensor": tipo_s,
            "configuracao": cfg,
            "numero_fios": fios,
            "isolacao_cabo": iso_cabo,
            "comprimento_cabo_m": comp_cabo,
            "classe_termica": ClasseTermica.H,
        }

    # ------------------------------------------------------------------
    # 3. TERMORRETRÁTEIS (Tubos Termocontráteis)
    # ------------------------------------------------------------------
    if grupo == "PLASTICOS E SIMILARES" and up.startswith("TERMO CONTRATIL"):
        cor = "Vermelho" if "VERMELHO" in up else ("Preto" if "PRETO" in up else "")
        diam_f = diam_c = None
        m_par = re.search(r"(\d+(?:[.,]\d+)?)\s*X\s*(\d+(?:[.,]\d+)?)\s*MM", up)
        if m_par:
            diam_f = _dec(m_par.group(1), "0.01")
            diam_c = _dec(m_par.group(2), "0.01")
        elif "3/4" in up:
            diam_f = Decimal("19.05")
        elif "1/2" in up:
            diam_f = Decimal("12.70")
        elif "1/8" in up:
            diam_f = Decimal("3.18")
        elif "1''" in up or up.endswith("- 1"):
            diam_f = Decimal("25.40")
        else:
            m_mm = re.search(r"(\d+(?:[.,]\d+)?)\s*MM", up)
            if m_mm:
                diam_f = _dec(m_mm.group(1), "0.01")
        if diam_f and not diam_c:
            diam_c = (diam_f / Decimal("2")).quantize(Decimal("0.01"))
        return Termorretratil, {
            "propriedade_eletrica": Termorretratil.PropriedadeEletrica.ISOLANTE,
            "material_polimero": Termorretratil.MaterialPolimero.POLIOLEFINA,
            "razao_contracao": Termorretratil.RazaoContracao.R_2_1,
            "diametro_fornecido_mm": diam_f or Decimal("10.00"),
            "diametro_contraido_mm": diam_c,
            "cor": cor,
            "classe_termica": ClasseTermica.B,
        }

    # ------------------------------------------------------------------
    # 4. SOLDAS / BRASAGEM ELÉTRICA (Silfoscoper, Prata, Estanho, Fluxo)
    # ------------------------------------------------------------------
    if grupo == "SOLDAS E GASES":
        if any(k in up for k in ("SILPHOSCOPER", "SILFOSCOPER", "PRATA", "AGFOS", "XUPERBRAZE", "SOLDA LATAO", "ESTANHO")):
            if "SILPHOSCOPER" in up or "SILFOSCOPER" in up or "AGFOS" in up:
                liga = MaterialSolda.FamiliaLiga.SILFOS_AG
                ag = Decimal("15.00") if "15" in up else Decimal("5.00")
                aws = "BCuP-5 (15% Ag)" if "15" in up else "BCuP"
                req_fluxo = False
            elif "PRATA" in up and "FLUXO" not in up:
                liga = MaterialSolda.FamiliaLiga.PRATA_BAG
                ag = Decimal("45.00") if "45" in up else Decimal("15.00")
                aws = "BAg-5 (45% Ag)" if "45" in up else "BAg (15% Ag)"
                req_fluxo = True
            elif "ESTANHO" in up:
                liga = MaterialSolda.FamiliaLiga.ESTANHO
                ag = Decimal("0.00")
                aws = "Sn-Pb / Sn-Ag"
                req_fluxo = True
            elif "FLUXO" in up:
                liga = MaterialSolda.FamiliaLiga.PRATA_BAG
                ag = Decimal("0.00")
                aws = "Fluxo Brasagem Prata"
                req_fluxo = False
            else:
                liga = MaterialSolda.FamiliaLiga.LATAO_BRONZE
                ag = Decimal("0.00")
                aws = "RBCuZn / XuperBraze"
                req_fluxo = True

            if "LAMINA" in up:
                formato = MaterialSolda.FormatoVareta.FITA_LAMINA
            elif "FLUXO" in up:
                formato = MaterialSolda.FormatoVareta.FLUXO_PASTA
            elif "FIO" in up:
                formato = MaterialSolda.FormatoVareta.FIO_ROLO
            else:
                formato = MaterialSolda.FormatoVareta.VARETA_REDONDA

            esp = larg = comp = None
            m_3 = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)", up)
            if m_3:
                d1 = Decimal(m_3.group(1).replace(",", "."))
                d2 = Decimal(m_3.group(2).replace(",", "."))
                esp = d1.quantize(Decimal("0.01"))
                if d2 >= 100:
                    comp = d2.quantize(Decimal("0.01"))
                else:
                    larg = d2.quantize(Decimal("0.01"))
            else:
                m_1 = re.search(r"(\d+(?:[.,]\d+)?)\s*MM", up)
                if m_1:
                    esp = _dec(m_1.group(1), "0.01")

            return MaterialSolda, {
                "familia_liga": liga,
                "norma_aws": aws,
                "formato": formato,
                "teor_prata_pct": ag,
                "requer_fluxo": req_fluxo,
                "espessura_mm": esp,
                "largura_mm": larg,
                "comprimento_mm": comp,
            }
        return None

    # ------------------------------------------------------------------
    # 5. CUNHAS, SUBCUNHAS E MOLAS ONDULADAS
    # ------------------------------------------------------------------
    if any(k in up for k in ("CUNHA ISOLANTE", "CUNHA EM MATEX", "CUNHA MAGNETICA", "CUNHA PARA MONTAGEM", "SIDE RIPPLE SPRING", "TEVEX F", "BATEDOR PARA MONTAGEM", "MACAQUINHO PARA CUNHAGEM")):
        if "MAGNETICA" in up:
            tc = Cunha.TipoCunha.MAGNETICA
        elif "RIPPLE SPRING" in up:
            tc = Cunha.TipoCunha.ONDULADA_SEMI if "SEMI" in up else Cunha.TipoCunha.ONDULADA
        elif "TEVEX" in up:
            tc = Cunha.TipoCunha.SUBCUNHA
        else:
            tc = Cunha.TipoCunha.ISOLANTE
        nums = _extrair_numeros_mm(up)
        esp = larg = comp = None
        m_xyz = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)", up)
        if m_xyz:
            esp = _dec(m_xyz.group(1), "0.01")
            larg = _dec(m_xyz.group(2), "0.01")
            comp = _dec(m_xyz.group(3), "0.01")
        m_dt = re.search(r"(DT\.[\w.\-]+(?:\s*-\s*R\d+)?)", up)
        return Cunha, {
            "tipo_cunha": tc,
            "material_base": "Matex 200" if "MATEX" in up else ("Laminado Epóxi TVE/HGW" if "RIPPLE" not in up else "Laminado Mola Ondulada"),
            "espessura_mm": esp,
            "largura_mm": larg,
            "comprimento_mm": comp,
            "desenho_referencia": m_dt.group(1) if m_dt else "",
            "classe_termica": ClasseTermica.F,
        }

    # ------------------------------------------------------------------
    # 6. CALÇOS, FELTROS, ESPAÇADORES E COLARINHOS
    # ------------------------------------------------------------------
    if any(k in up for k in ("CALCO ", "FELTRO NOMEX", "FELTRO DE POLIESTER", "FELTRO BRANCO", "FELTRO FS", "COLARINHO ", "ESPACADOR ", "SEPARADOR ISOLANTE", "CORTE DE TVE PARA CALCO")):
        if "CHIMES" in up:
            return None
        if "FELTRO" in up:
            tcal = Calco.TipoCalco.FELTRO
            comp_flag = True
        elif "COLARINHO" in up or "SEPARADOR" in up:
            tcal = Calco.TipoCalco.SEPARADOR
            comp_flag = False
        elif "AXIAL" in up or "ESPACADOR" in up:
            tcal = Calco.TipoCalco.AXIAL
            comp_flag = False
        else:
            tcal = Calco.TipoCalco.RADIAL
            comp_flag = "ONDULADO" in up

        if "SEMICONDUT" in up or "SC " in up:
            prop = Calco.PropriedadeEletrica.SEMICONDUTIVO
        elif "CONDUTIV" in up:
            prop = Calco.PropriedadeEletrica.CONDUTIVO
        else:
            prop = Calco.PropriedadeEletrica.ISOLANTE

        esp = larg = comp = None
        m_xyz = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)", up)
        if m_xyz:
            esp = _dec(m_xyz.group(1), "0.01")
            larg = _dec(m_xyz.group(2), "0.01")
            comp = _dec(m_xyz.group(3), "0.01")
        return Calco, {
            "tipo_calco": tcal,
            "propriedade_eletrica": prop,
            "material_base": "Nomex" if "NOMEX" in up else ("Pulex SC" if "PULEX" in up else ("Matex" if "MATEX" in up else "Poliéster / TVE")),
            "compressivel": comp_flag,
            "espessura_mm": esp,
            "largura_mm": larg,
            "comprimento_mm": comp,
            "classe_termica": ClasseTermica.H if "NOMEX" in up else ClasseTermica.F,
        }

    # ------------------------------------------------------------------
    # 7. PAVIOS, CAMISAS, ESPAGUETES E ROVINGS
    # ------------------------------------------------------------------
    if any(k in up for k in ("PAVIO DE FIBRA", "CAMISETA DE FIBRA", "ESPAGUETE DE FIBRA", "BARBANTE DE FIBRA", "ROVING", "FIO DE CARBONO")):
        if "PAVIO" in up:
            tcord = CordaoPavio.TipoCordao.PAVIO
        elif "CAMISETA" in up or "ESPAGUETE" in up:
            tcord = CordaoPavio.TipoCordao.CAMISA
        else:
            tcord = CordaoPavio.TipoCordao.BARBANTE_ROVING
        prop = CordaoPavio.PropriedadeEletrica.CONDUTIVO if "CARBONO" in up else CordaoPavio.PropriedadeEletrica.ISOLANTE
        return CordaoPavio, {
            "tipo": tcord,
            "propriedade_eletrica": prop,
            "material_base": "Fibra de Carbono" if "CARBONO" in up else "Fibra de Vidro",
            "impregnado": False,
            "classe_termica": ClasseTermica.H,
        }

    # ------------------------------------------------------------------
    # 8. RESINAS, VERNIZES, TINTAS ELÉTRICAS/EPÓXI, MASSAS, CATALISADORES E DILUENTES
    # ------------------------------------------------------------------
    is_quimico_relevante = (
        grupo == "RESINAS"
        or (
            grupo in ("ISOLADORES", "MATERIAIS ISOLANTES")
            and any(k in up for k in ("ISOLASIL", "ISOBOND", "RESINA", "VERNIZ", "SISTEMA 9", "TINTA CONDUTIVA", "TINTA SEMI", "AEROSIL"))
            and "IMPERM BRIL" not in up
        )
        or (
            grupo == "TINTAS / ACESSORIOS"
            and any(
                k in up
                for k in (
                    "CONDUTIVA",
                    "SISTEMA 9",
                    "WEGLACK",
                    "PETROBRAS N-",
                    "CINZA CLARO 6,5",
                    "CINZA N6,5",
                    "CINZA MEDIO N5",
                    "VERMELHO MUNSELL",
                    "AZUL RAL",
                    "TINTA RETHANE",
                    "DILUENTE NR",
                )
            )
        )
        or (
            grupo == "PRODUTOS QUIMICOS"
            and any(k in up for k in ("CATALISADOR EPOXI", "CATALISADOR WEG", "COMPONENTE B PARA REVRAN", "DESMOLDANTE QZ", "DILUENTE 1001", "DILUENTE 9021", "DILUENTE 9117", "DILUENTE RESINA LACKTERM", "ISOLASIL", "AEROSIL", "SOLVENTE DIELETRICO"))
        )
    )
    if is_quimico_relevante and "VEDACAO / ANEL" not in up:
        if any(k in up for k in ("CATALISADOR", "ARADUR", "ENDURECEDOR")):
            cat_q = ResinaVerniz.CategoriaQuimica.ENDURECEDOR_CATALISADOR
            fins = [ResinaVerniz.Finalidade.CATALISE]
            sist = ResinaVerniz.SistemaComponentes.PARTE_SISTEMA
        elif any(k in up for k in ("DILUENTE", "SOLVENTE")):
            cat_q = ResinaVerniz.CategoriaQuimica.DILUENTE_SOLVENTE
            fins = [ResinaVerniz.Finalidade.DILUICAO]
            sist = ResinaVerniz.SistemaComponentes.PARTE_SISTEMA
        elif any(k in up for k in ("AEROSIL", "DESMOLDANTE")):
            cat_q = ResinaVerniz.CategoriaQuimica.CARGA_ADITIVO
            fins = [ResinaVerniz.Finalidade.ENCHIMENTO if "AEROSIL" in up else ResinaVerniz.Finalidade.DILUICAO]
            sist = ResinaVerniz.SistemaComponentes.MONOCOMPONENTE
        elif "MASSA" in up:
            cat_q = ResinaVerniz.CategoriaQuimica.MASSA
            fins = [ResinaVerniz.Finalidade.CONDUTIVO] if "CONDUTIVA" in up else [ResinaVerniz.Finalidade.ENCHIMENTO]
            sist = ResinaVerniz.SistemaComponentes.BICOMPONENTE
        elif "VERNIZ" in up:
            cat_q = ResinaVerniz.CategoriaQuimica.VERNIZ
            if "SEMI" in up:
                fins = [ResinaVerniz.Finalidade.SEMICONDUTIVO]
            elif "CONDUTIV" in up:
                fins = [ResinaVerniz.Finalidade.CONDUTIVO]
            elif "ADESIVO" in up:
                fins = [ResinaVerniz.Finalidade.ADESIVO, ResinaVerniz.Finalidade.CONSOLIDACAO]
            else:
                fins = [ResinaVerniz.Finalidade.ACABAMENTO, ResinaVerniz.Finalidade.IMPREGNACAO]
            sist = (
                ResinaVerniz.SistemaComponentes.PARTE_SISTEMA
                if ("COMPONENTE A" in up or "COMPONENTE B" in up or " 791 A" in up or " 791 B" in up)
                else ResinaVerniz.SistemaComponentes.MONOCOMPONENTE
            )
        elif "TINTA" in up or "WEGLACK" in up:
            cat_q = ResinaVerniz.CategoriaQuimica.TINTA
            if "SEMI" in up:
                fins = [ResinaVerniz.Finalidade.SEMICONDUTIVO]
            elif "CONDUTIV" in up:
                fins = [ResinaVerniz.Finalidade.CONDUTIVO]
            elif "3004" in up:
                fins = [ResinaVerniz.Finalidade.CONSOLIDACAO, ResinaVerniz.Finalidade.ACABAMENTO]
            else:
                fins = [ResinaVerniz.Finalidade.ACABAMENTO]
            sist = (
                ResinaVerniz.SistemaComponentes.PARTE_SISTEMA
                if ("COMPONENTE A" in up or "COMPONENTE B" in up and "A / B" not in up)
                else (
                    ResinaVerniz.SistemaComponentes.BICOMPONENTE
                    if ("A / B" in up or "BI-COMPONENTE" in up or "2 COMPONENTES" in up or "EPOXI" in up or "EPÓXI" in up)
                    else ResinaVerniz.SistemaComponentes.MONOCOMPONENTE
                )
            )
        else:
            cat_q = ResinaVerniz.CategoriaQuimica.RESINA
            if "CY 5538" in up or "CW 2372" in up:
                fins = [ResinaVerniz.Finalidade.CONSOLIDACAO, ResinaVerniz.Finalidade.IMPREGNACAO]
            elif "ARALDITE F" in up:
                fins = [ResinaVerniz.Finalidade.IMPREGNACAO, ResinaVerniz.Finalidade.ACABAMENTO]
            else:
                fins = [ResinaVerniz.Finalidade.IMPREGNACAO]
            sist = ResinaVerniz.SistemaComponentes.BICOMPONENTE

        if "POLIURETANO" in up or " PU " in up or "RETHANE" in up:
            base_q = ResinaVerniz.BaseQuimica.POLIURETANO
        elif "ESTER VINIFICA" in up or "ESTER VINILICA" in up:
            base_q = ResinaVerniz.BaseQuimica.ESTER_VINILICA
        elif "ALQUID" in up or "WEGLACK" in up:
            base_q = ResinaVerniz.BaseQuimica.ALQUIDICA
        elif "AEROSIL" in up or "DILUENTE" in up or "SOLVENTE" in up:
            base_q = ResinaVerniz.BaseQuimica.SILICA_SOLVENTE
        else:
            base_q = ResinaVerniz.BaseQuimica.EPOXI

        emb_kg = None
        m_lt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:LT|L|KG)\b", up)
        if m_lt:
            emb_kg = _dec(m_lt.group(1), "0.001")
        elif "GALÃO" in up or "GALAO" in up:
            emb_kg = Decimal("3.600") if "1/4" not in up else Decimal("0.900")
        elif "900ML" in up:
            emb_kg = Decimal("0.900")

        cor = ""
        for nome_cor in ("CINZA MUNSEL N6,5", "CINZA N6,5", "VERMELHO OXIDO", "PRETO", "BRANCO", "VERDE", "AZUL", "LARANJA", "CINZA"):
            if nome_cor in up:
                cor = nome_cor.title()
                break

        return ResinaVerniz, {
            "categoria_quimica": cat_q,
            "finalidades": fins,
            "sistema_componentes": sist,
            "base_quimica": base_q,
            "quantidade_embalagem": emb_kg,
            "modo_cura": ResinaVerniz.ModoCura.ESTUFA if cat_q == ResinaVerniz.CategoriaQuimica.RESINA else ResinaVerniz.ModoCura.AMBIENTE,
            "cor": cor,
            "classe_termica": ClasseTermica.F if base_q == ResinaVerniz.BaseQuimica.EPOXI else "",
        }

    # ------------------------------------------------------------------
    # 9. ISOLAÇÕES, FITAS DE MICA, PAPÉIS/FILMES, PTFE E PLACAS LAMINADAS
    # ------------------------------------------------------------------
    # 9A. Fitas de Mica / Prepreg / Porosas -> entram em Isolacao (categoria=fita_mica) para alimentar Isolação Principal/Panqueca/Condutores nos Cálculos
    if any(k in up for k in ("FITA DE MICA", "RIKAMICAPREPE", "FITA SISATHERM")):
        esp = larg = comp_m = None
        m_3 = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*M\b", up)
        if m_3:
            esp = _dec(m_3.group(1), "0.001")
            larg = _dec(m_3.group(2), "0.01")
            comp_m = _dec(m_3.group(3), "0.01")
        fins = [
            Isolacao.Aplicacao.PRINCIPAL,
            Isolacao.Aplicacao.PANQUECA,
            Isolacao.Aplicacao.CONDUTORES,
        ]
        return Isolacao, {
            "categoria": Isolacao.Categoria.FITA_MICA,
            "finalidades": fins,
            "substrato": Isolacao.Substrato.VIDRO,
            "adesivado": False,
            "espessura_mm": esp,
            "largura_mm": larg,
            "comprimento_rolo_m": comp_m,
            "classe_termica": ClasseTermica.H if ("H" in up or "1265" in up or "1278" in up) else ClasseTermica.F,
        }

    # 9B. Folhas/Mantas de Mica, Papéis Nomex, Filmes Poliimida/DMD/NMN/Poliéster, Falso Tecido Condutivo, PTFE/Teflon, Placas TVE/HGW/Matex/Delpormat
    is_isolacao_folha_placa = (
        any(
            up.startswith(p)
            for p in (
                "NOMEX 410",
                "NMN TRIVOLTHERM",
                "FILME POLIIMIDA",
                "FILME DMD",
                "FILME DE POLIESTER",
                "FILME SILICONADO",
                "FOLHA DE MICA",
                "MANTA DE MICA",
                "MANTA DE POLIAMIDA",
                "TECIDO 7628",
                "FALSO TECIDO CONDUTIVO",
                "PAPEL CONDUTIVO",
                "PAPELAO PRESPAN",
                "PAPEL ISOLANTE PARA TRANSFORMADORES",
                "TEFLON ",
                "PELICULA PTFE",
                "PLACA DE TVE",
                "PLACA DE HGW",
                "PLACA DE MATEX",
                "PLACA MDK65",
                "PLACA MICANITE",
                "DELPOMART ",
                "LAMINADO EPOXI",
            )
        )
    )
    if is_isolacao_folha_placa:
        adesivado = "C/ADESIVO" in up or "COM ADESIVO" in up
        tipo_ad = Isolacao.TipoAdesivo.SILICONE if adesivado else Isolacao.TipoAdesivo.SEM_ADESIVO

        if any(k in up for k in ("TEFLON", "PELICULA PTFE", "FILME SILICONADO")):
            cat = Isolacao.Categoria.PELICULA_ANTIADERENTE
            fins = [Isolacao.Aplicacao.DESMOLDE]
            sub = Isolacao.Substrato.PTFE
            cls_t = ClasseTermica.H
        elif any(k in up for k in ("PLACA ", "DELPOMART", "LAMINADO EPOXI")):
            cat = Isolacao.Categoria.PLACA_LAMINADO
            fins = [Isolacao.Aplicacao.ESTRUTURAL, Isolacao.Aplicacao.RANHURA]
            sub = Isolacao.Substrato.VIDRO if "MICANITE" in up else Isolacao.Substrato.FIBRA_VIDRO_EPOXI
            cls_t = ClasseTermica.H if "MICANITE" in up else ClasseTermica.F
        elif "MICA" in up:
            cat = Isolacao.Categoria.FOLHA_MANTA_MICA
            fins = [Isolacao.Aplicacao.PRINCIPAL, Isolacao.Aplicacao.RANHURA, Isolacao.Aplicacao.CABECEIRA]
            sub = Isolacao.Substrato.VIDRO
            cls_t = ClasseTermica.F
        elif "CONDUTIVO" in up:
            cat = Isolacao.Categoria.TECIDO_MANTA
            fins = [Isolacao.Aplicacao.BLINDAGEM]
            sub = Isolacao.Substrato.CARBONO_CONDUTIVO
            cls_t = ClasseTermica.F
        elif "TECIDO 7628" in up or "MANTA DE POLIAMIDA" in up:
            cat = Isolacao.Categoria.TECIDO_MANTA
            fins = [Isolacao.Aplicacao.CABECEIRA, Isolacao.Aplicacao.RANHURA]
            sub = Isolacao.Substrato.VIDRO
            cls_t = ClasseTermica.F
        else:
            cat = Isolacao.Categoria.PAPEL_FILME
            fins = [Isolacao.Aplicacao.RANHURA, Isolacao.Aplicacao.PANQUECA, Isolacao.Aplicacao.CONDUTORES]
            if "NOMEX" in up:
                sub = Isolacao.Substrato.ARAMIDA
                cls_t = ClasseTermica.H
            elif "POLIIMIDA" in up:
                sub = Isolacao.Substrato.POLIIMIDA
                cls_t = ClasseTermica.H
            elif "DMD" in up or "NMN" in up:
                sub = Isolacao.Substrato.DMD_NMN
                cls_t = ClasseTermica.F
            else:
                sub = Isolacao.Substrato.POLIESTER
                cls_t = ClasseTermica.B

        esp = larg = comp_m = None
        m_roll = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*M\b", up)
        m_plate = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*MM", up)
        m_two = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*MM", up)
        if m_roll:
            esp = _dec(m_roll.group(1), "0.001")
            larg = _dec(m_roll.group(2), "0.01")
            comp_m = _dec(m_roll.group(3), "0.01")
        elif m_plate:
            d1, d2, d3 = (_dec(m_plate.group(i)) for i in (1, 2, 3))
            dims_ord = sorted([d1, d2, d3])
            esp = dims_ord[0].quantize(Decimal("0.001"))
            larg = dims_ord[1].quantize(Decimal("0.01"))
            comp_m = (dims_ord[2] / Decimal("1000")).quantize(Decimal("0.01"))
        elif m_two:
            esp = _dec(m_two.group(1), "0.001")
            larg = _dec(m_two.group(2), "0.01")

        return Isolacao, {
            "categoria": cat,
            "finalidades": fins,
            "substrato": sub,
            "adesivado": adesivado,
            "tipo_adesivo": tipo_ad,
            "espessura_mm": esp,
            "largura_mm": larg,
            "comprimento_rolo_m": comp_m,
            "classe_termica": cls_t,
        }

    # ------------------------------------------------------------------
    # 10. FITAS ELÉTRICAS, CONDUTIVAS, SEMICONDUTIVAS, SACRIFÍCIO E CADARÇOS
    # ------------------------------------------------------------------
    is_fita_relevante = (
        up.startswith("CADARCO ")
        or (
            up.startswith("FITA ")
            and any(
                k in up
                for k in (
                    "CONDUTIVA",
                    "SEMI CONDUTIVA",
                    "SEMICONDUTIVA",
                    "TERMO RETRATIL",
                    "SACRIFICIO",
                    "HYPERSEAL",
                    "ACUFLEX",
                    "SISAPOR",
                    "POLIGLASS",
                    "POLIAMIDA",
                    "KAPTON",
                    "NOMEX",
                    "DE POLIESTER",
                    "AUTO FUSAO",
                    "CROSSFLON",
                    "LINEAR 130C",
                )
            )
        )
    )
    if is_fita_relevante:
        adesivada = ("ADESIV" in up or "56 ELETRICA" in up or "ELETRICA BRANCA" in up) and "S/ ADESIVO" not in up and "SEM ADESIVO" not in up
        tipo_ad = Fita.TipoAdesivo.SILICONE if ("KAPTON" in up or "POLIAMIDA" in up) and adesivada else (Fita.TipoAdesivo.ACRILICO if adesivada else Fita.TipoAdesivo.SEM_ADESIVO)

        if up.startswith("CADARCO"):
            cat = Fita.Categoria.CADARCO
            fins = [Fita.Finalidade.CADARCO, Fita.Finalidade.ACABAMENTO]
            sub = (
                Fita.SubstratoFita.FIBRA_VIDRO
                if "VIDRO" in up
                else (Fita.SubstratoFita.POLIESTER if "POLIESTER" in up else Fita.SubstratoFita.ALGODAO)
            )
            cls_t = ClasseTermica.H if sub == Fita.SubstratoFita.FIBRA_VIDRO else ClasseTermica.B
        elif "SEMI CONDUTIVA" in up or "SEMICONDUTIVA" in up:
            cat = Fita.Categoria.FITA_CONDUTIVA
            fins = [Fita.Finalidade.SEMICONDUTIVA]
            sub = Fita.SubstratoFita.CARBONO_SEMI
            cls_t = ClasseTermica.F
        elif "CONDUTIVA" in up:
            cat = Fita.Categoria.FITA_CONDUTIVA
            fins = [Fita.Finalidade.CONDUTIVA]
            sub = Fita.SubstratoFita.POLIESTER
            cls_t = ClasseTermica.F
        elif "TERMO RETRATIL" in up or "SACRIFICIO" in up:
            cat = Fita.Categoria.FITA_CONTRATIL
            fins = [Fita.Finalidade.SACRIFICIO]
            sub = Fita.SubstratoFita.POLIESTER_VIDRO if "TERMO" in up else Fita.SubstratoFita.POLIESTER
            cls_t = ClasseTermica.F
        elif "CROSSFLON" in up:
            cat = Fita.Categoria.FITA_TEFLON
            fins = [Fita.Finalidade.ANTIADERENTE, Fita.Finalidade.ESPIRAS]
            sub = Fita.SubstratoFita.PTFE
            cls_t = ClasseTermica.H
        else:
            cat = Fita.Categoria.FITA_ISOLANTE
            if "POLIAMIDA" in up or "KAPTON" in up:
                fins = [Fita.Finalidade.ESPIRAS, Fita.Finalidade.CABECEIRA]
                sub = Fita.SubstratoFita.POLIIMIDA
                cls_t = ClasseTermica.H
            elif "NOMEX" in up:
                fins = [Fita.Finalidade.ESPIRAS, Fita.Finalidade.CABECEIRA, Fita.Finalidade.ACABAMENTO]
                sub = Fita.SubstratoFita.ARAMIDA
                cls_t = ClasseTermica.H
            elif "POLIGLASS" in up or "LINEAR" in up:
                fins = [Fita.Finalidade.CADARCO, Fita.Finalidade.ACABAMENTO]
                sub = Fita.SubstratoFita.FIBRA_VIDRO
                cls_t = ClasseTermica.H
            elif "AUTO FUSAO" in up:
                fins = [Fita.Finalidade.CABECEIRA, Fita.Finalidade.ACABAMENTO]
                sub = Fita.SubstratoFita.AUTOFUSAO
                cls_t = ClasseTermica.B
            elif "SISAPOR" in up or "HYPERSEAL" in up or "ACUFLEX" in up:
                fins = [Fita.Finalidade.CABECEIRA, Fita.Finalidade.ACABAMENTO]
                sub = Fita.SubstratoFita.FIBRA_VIDRO if "VIDRO" in up else Fita.SubstratoFita.POLIESTER
                cls_t = ClasseTermica.F
            else:
                fins = [Fita.Finalidade.ACABAMENTO, Fita.Finalidade.ESPIRAS]
                sub = Fita.SubstratoFita.POLIESTER
                cls_t = ClasseTermica.B

        esp = larg = comp_m = None
        m_3 = re.search(r"(\d+[.,]\d+)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*(?:MM)?\s*X\s*(\d+(?:[.,]\d+)?)\s*M\b", up)
        if m_3:
            v1 = _dec(m_3.group(1))
            v2 = _dec(m_3.group(2))
            esp = min(v1, v2).quantize(Decimal("0.001"))
            larg = max(v1, v2).quantize(Decimal("0.01"))
            comp_m = _dec(m_3.group(3), "0.01")
        else:
            m_nomex = re.search(r"-\s*(\d+(?:[.,]\d+)?)\s*X\s*(\d+[.,]\d+)\s*MM", up)
            m_2m = re.search(r"(\d+(?:[.,]\d+)?)\s*MM\s*X\s*(\d+(?:[.,]\d+)?)\s*M\b", up)
            if m_nomex:
                larg = _dec(m_nomex.group(1), "0.01")
                esp = _dec(m_nomex.group(2), "0.001")
            elif m_2m:
                larg = _dec(m_2m.group(1), "0.01")
                comp_m = _dec(m_2m.group(2), "0.01")
            else:
                m_1 = re.search(r"(\d+(?:[.,]\d+)?)\s*MM", up)
                if m_1:
                    larg = _dec(m_1.group(1), "0.01")

        return Fita, {
            "categoria": cat,
            "finalidades": fins,
            "substrato": sub,
            "adesivada": adesivada,
            "tipo_adesivo": tipo_ad,
            "espessura_mm": esp,
            "largura_mm": larg,
            "comprimento_rolo_m": comp_m,
            "classe_termica": cls_t,
        }

    # ------------------------------------------------------------------
    # 11. BARRAMENTOS DE COBRE, CORDOALHAS, TERMINAIS DE POTÊNCIA E COMPONENTES ISOLANTES
    # ------------------------------------------------------------------
    if grupo == "METAIS E ACOS" and any(
        up.startswith(p)
        for p in ("BARRA CHATA DE COBRE", "BARRA DE COBRE", "BARRA REDONDA DE COBRE", "CHAPA DE COBRE", "TARUGO QUADRADO DE COBRE", "TARUGO REDONDO DE COBRE", "VERGALHAO DE COBRE", "ANEL DE COBRE")
    ):
        return MaterialAuxiliar, {
            "subtipo": MaterialAuxiliar.Subtipo.BARRAMENTO_COBRE,
            "material_base": "Cobre Eletrolítico",
            "especificacao_dimensional": desc[:150],
        }

    if grupo in ("MATERIAIS ELETRICOS", "CABOS ELETRICOS", "SOLDAS E GASES") and any(
        up.startswith(p)
        for p in ("QUADRADO DE COBRE", "CORDOALHA DE COBRE", "CABO COFISIL", "CABO DNI ALTA ISOLACAO", "TERMINAL DE COMPRESSAO", "TERMINAL OLHAL DE COMPRESSAO")
    ):
        if "TERMINAL" in up:
            m_sec = re.search(r"(\d+(?:[.,]\d+)?)\s*MM", up)
            if m_sec and Decimal(m_sec.group(1).replace(",", ".")) < Decimal("25"):
                return None
            sub = MaterialAuxiliar.Subtipo.TERMINAL_CONECTOR
            mbase = "Cobre Estanhado"
        elif "QUADRADO DE COBRE" in up:
            sub = MaterialAuxiliar.Subtipo.BARRAMENTO_COBRE
            mbase = "Cobre Eletrolítico"
        else:
            sub = MaterialAuxiliar.Subtipo.CORDOALHA_JUMPER
            mbase = "Cobre Flexível"
        return MaterialAuxiliar, {
            "subtipo": sub,
            "material_base": mbase,
            "especificacao_dimensional": desc[:150],
        }

    if grupo in ("ISOLADORES", "MATERIAIS ISOLANTES") and any(
        up.startswith(p)
        for p in ("CAIXA ISOLANTE", "TAMPA DAS CONEXOES", "ISOLADOR EPOXI", "ISOLADOR CILINDRICO", "ISOLANTE M-H", "SUPORTE DO BARRAMENTO", "ARRUELA ISOLANTE", "PRESILHA ISOLANTE")
    ):
        return MaterialAuxiliar, {
            "subtipo": MaterialAuxiliar.Subtipo.COMPONENTE_ISOLANTE,
            "material_base": "Matex / Epóxi / BMC",
            "especificacao_dimensional": desc[:150],
        }

    return None


# ==============================================================================
# VÍNCULO DOS MATERIAIS EXISTENTES E EXECUÇÃO IDEMPOTENTE
# ==============================================================================
MAPA_LEGADO_PARA_SANKHYA = {
    "COND-SMA-004": "21553",  # Cobre 99% - Poliglas ER1 - 7,6 x 2,1
    "COND-SM-003": "20464",   # Cobre 99% - Coraltherm HG - 5,6 x 1,8
    "COND-PPE-004": "21555",  # Cobre 99% - Poliglas ER1 - 8,0 x 3,4
    "FIT-KR-001": "414",      # Hyperseal V
    "CAD-KR-001": "255",      # Cadarço de fibra de vidro 0,12 x 25 mm x 50 m
    "FIT-VR-002": "406",      # CoronaShield C 215.55
    "FIT-VR-001": "1066",     # Acuflex 76856
    "ISO-KR-003": "412",      # DMI 1265 G
    "ISO-VR-002": "2816",     # Sisatherm 253.04-12
    "ISO-DP-001": "17568",    # Nomex 410
    "VER-AE-002": "11425",    # Sistema 9006 (Tinta Semicondutiva)
    "VER-VR-002": "19922",    # CoronaShield P8001
    "VER-AE-001": "1302",     # Sistema 9005 (Tinta Condutiva)
    "VER-VR-001": "1225",     # CoronaShield P8003
    "CAL-AE-004": "1068",     # Feltro Nomex
    "PAV-KR-001": "1227",     # Pavio de fibra de vidro
    "BAR-KR-002": "7007",     # Camisa de fibra de vidro
    "SEN-MI-001": "20016",    # Sensor PT100 Classe A
    "SOL-BCUP5-001": "892",   # Vareta Silfoscoper 15% Ag
    "CON-FA-001": "106",      # Algodão 500g
    "CON-AE-003": "446",      # Aerosil / Sílica
}


def _normalizar_materiais_legados():
    """Preenche grupo_sankhya, categoria física e finalidades nos registros já existentes no banco."""
    for base_mat in Material.objects.all():
        obj = base_mat.instancia_especifica
        alterou = False

        if isinstance(obj, Condutor):
            if not obj.grupo_sankhya:
                obj.grupo_sankhya = Material.GrupoSankhya.CONDUTORES
                alterou = True

        elif isinstance(obj, Isolacao):
            if not obj.grupo_sankhya:
                obj.grupo_sankhya = Material.GrupoSankhya.ISOLADORES
                alterou = True
            up = obj.nome.upper()
            if "NOMEX" in up:
                obj.categoria = Isolacao.Categoria.PAPEL_FILME
                if not obj.finalidades:
                    obj.finalidades = [Isolacao.Aplicacao.RANHURA, Isolacao.Aplicacao.PANQUECA, Isolacao.Aplicacao.CONDUTORES]
                alterou = True
            else:
                obj.categoria = Isolacao.Categoria.FITA_MICA
                if not obj.finalidades:
                    obj.finalidades = [Isolacao.Aplicacao.PRINCIPAL, Isolacao.Aplicacao.PANQUECA, Isolacao.Aplicacao.CONDUTORES]
                alterou = True

        elif isinstance(obj, Fita):
            if not obj.grupo_sankhya:
                obj.grupo_sankhya = Material.GrupoSankhya.ISOLADORES
                alterou = True
            up = obj.nome.upper()
            if "CADAR" in up:
                obj.categoria = Fita.Categoria.CADARCO
                obj.finalidades = obj.finalidades or [Fita.Finalidade.CADARCO, Fita.Finalidade.ACABAMENTO]
            elif "217.01" in up:
                obj.categoria = Fita.Categoria.FITA_CONDUTIVA
                obj.finalidades = obj.finalidades or [Fita.Finalidade.SEMICONDUTIVA]
            elif "215.55" in up:
                obj.categoria = Fita.Categoria.FITA_CONDUTIVA
                obj.finalidades = [Fita.Finalidade.CONDUTIVA]
                obj.grupo_sankhya = Material.GrupoSankhya.MATERIAIS_ELETRICOS
            else:
                obj.categoria = Fita.Categoria.FITA_ISOLANTE
                obj.finalidades = obj.finalidades or [Fita.Finalidade.CABECEIRA, Fita.Finalidade.ACABAMENTO]
            alterou = True

        elif isinstance(obj, ResinaVerniz):
            up = obj.nome.upper()
            if not obj.grupo_sankhya:
                obj.grupo_sankhya = Material.GrupoSankhya.RESINAS if "ARALDITE" in up else Material.GrupoSankhya.ISOLADORES
                alterou = True
            if any(k in up for k in ("A/B", "+ ARADUR", "SISTEMA 9005", "SISTEMA 9006")) and obj.sistema_componentes == ResinaVerniz.SistemaComponentes.MONOCOMPONENTE:
                obj.sistema_componentes = ResinaVerniz.SistemaComponentes.BICOMPONENTE
                alterou = True
            if not obj.finalidades:
                if any(k in up for k in ("9006", "791", "8001")):
                    obj.finalidades = [ResinaVerniz.Finalidade.SEMICONDUTIVO]
                elif any(k in up for k in ("9005", "795", "8003", "8004", "KREMKITT")):
                    obj.finalidades = [ResinaVerniz.Finalidade.CONDUTIVO]
                elif "CY5538" in up:
                    obj.finalidades = [ResinaVerniz.Finalidade.CONSOLIDACAO, ResinaVerniz.Finalidade.IMPREGNACAO]
                else:
                    obj.finalidades = [ResinaVerniz.Finalidade.IMPREGNACAO]
                alterou = True

        elif not obj.grupo_sankhya:
            mapa_padrao = {
                Material.TipoMaterial.CALCO: Material.GrupoSankhya.ISOLADORES,
                Material.TipoMaterial.CUNHA: Material.GrupoSankhya.MATERIAIS_ISOLANTES,
                Material.TipoMaterial.CORDAO_PAVIO: Material.GrupoSankhya.ISOLADORES,
                Material.TipoMaterial.SOLDA: Material.GrupoSankhya.SOLDAS_GASES,
                Material.TipoMaterial.SENSOR: Material.GrupoSankhya.MATERIAIS_ELETRICOS,
                Material.TipoMaterial.AUXILIAR: Material.GrupoSankhya.MATERIAIS_ISOLANTES,
            }
            obj.grupo_sankhya = mapa_padrao.get(obj.tipo_material, Material.GrupoSankhya.OUTROS)
            alterou = True

        if alterou:
            obj.save()


def _garantir_unidades() -> dict[str, UnidadeMedida]:
    definicoes = {
        "UN": ("un", "Unidade"),
        "MT": ("m", "Metro"),
        "KG": ("kg", "Quilograma"),
        "LT": ("L", "Litro"),
        "M3": ("m³", "Metro Cúbico"),
        "PC": ("pç", "Peça"),
        "RL": ("rl", "Rolo"),
        "GL": ("gl", "Galão"),
        "BR": ("br", "Barra"),
        "CJ": ("cj", "Conjunto"),
    }
    mapa = {}
    for cod_sankhya, (simbolo, nome) in definicoes.items():
        obj = UnidadeMedida.objects.filter(simbolo__iexact=simbolo).first()
        if not obj:
            obj = UnidadeMedida.objects.create(simbolo=simbolo, nome=nome)
        mapa[cod_sankhya] = obj
    return mapa


def _vincular_componentes_mistura():
    """Conecta sistemas bicomponentes aos itens individuais Parte A / Parte B do Sankhya."""
    # Garante também o sistema composto Araldite F + Aradur 140 em ResinaVerniz
    comp_f = ResinaVerniz.objects.filter(codigo_material="149").first()
    comp_140 = ResinaVerniz.objects.filter(codigo_material="144").first()
    if comp_f and comp_140 and not ResinaVerniz.objects.filter(nome__iexact="Araldite F + Aradur 140").exists():
        sis_f = ResinaVerniz(
            tipo_material=Material.TipoMaterial.RESINA_VERNIZ,
            codigo_material="SIS-HU-149-144",
            grupo_sankhya=Material.GrupoSankhya.RESINAS,
            nome="Araldite F + Aradur 140",
            descricao="Sistema epóxi bicomponente Huntsman (Base Sankhya 149 + Endurecedor Sankhya 144).",
            fornecedor=comp_f.fornecedor,
            unidade_preco=comp_f.unidade_preco,
            categoria_quimica=ResinaVerniz.CategoriaQuimica.RESINA,
            finalidades=[ResinaVerniz.Finalidade.IMPREGNACAO, ResinaVerniz.Finalidade.ACABAMENTO],
            sistema_componentes=ResinaVerniz.SistemaComponentes.BICOMPONENTE,
            base_quimica=ResinaVerniz.BaseQuimica.EPOXI,
            modo_cura=ResinaVerniz.ModoCura.ESTUFA,
            proporcao_mistura="100:35 em peso",
            classe_termica=ClasseTermica.F,
            prioridade=1,
            ativo=True,
        )
        sis_f.full_clean()
        sis_f.save()

    pares = [
        # (nome_sistema_contem, cod_parte_a, prop_a, cod_parte_b, prop_b)
        ("CY5538", "148", Decimal("100"), "146", Decimal("40")),
        ("Araldite F + Aradur 140", "149", Decimal("100"), "144", Decimal("35")),
        ("ISOBOND 791", "1910", Decimal("100"), "1912", Decimal("25")),
        ("ISOBOND 795", "5424", Decimal("100"), "5426", Decimal("25")),
        ("ISO 3004 A", None, Decimal("100"), "718", Decimal("25")),
        ("ISO 961AC", "643", Decimal("100"), "644", Decimal("25")),
    ]
    vinculados = 0
    for trecho_sis, cod_a, prop_a, cod_b, prop_b in pares:
        sistemas = ResinaVerniz.objects.filter(
            nome__icontains=trecho_sis,
            sistema_componentes__in=[
                ResinaVerniz.SistemaComponentes.BICOMPONENTE,
                ResinaVerniz.SistemaComponentes.MULTICOMPONENTE,
            ],
        )
        comp_b = ResinaVerniz.objects.filter(codigo_material=cod_b).first()
        if not comp_b:
            continue
        for sis in sistemas:
            comp_a = ResinaVerniz.objects.filter(codigo_material=cod_a).first() if cod_a else sis
            if not comp_a:
                continue
            if not sis.ncm and comp_a.ncm:
                sis.ncm = comp_a.ncm
                sis.save(update_fields=["ncm"])
            _, c1 = ComponenteMistura.objects.update_or_create(
                sistema=sis,
                papel=ComponenteMistura.PapelComponente.BASE_A,
                defaults={"componente": comp_a, "proporcao": prop_a},
            )
            _, c2 = ComponenteMistura.objects.update_or_create(
                sistema=sis,
                papel=ComponenteMistura.PapelComponente.ENDURECEDOR_B,
                defaults={"componente": comp_b, "proporcao": prop_b},
            )
            if c1 or c2:
                vinculados += 1
    return vinculados


def importar_planilha_sankhya(caminho_xls: str, dry_run: bool = False) -> dict:
    linhas = ler_linhas_sankhya_xls(caminho_xls)
    linhas_por_cod = {item["codigo"]: item for item in linhas}

    resumo = {
        "total_planilha": len(linhas),
        "legados_vinculados": 0,
        "criados": 0,
        "atualizados": 0,
        "por_familia": {},
        "por_grupo_sankhya": {},
    }

    with transaction.atomic():
        unidades_map = _garantir_unidades()
        cache_forn: dict[str, Fornecedor] = {}

        # 1. Normaliza registros existentes
        _normalizar_materiais_legados()

        # 2. Atualiza código interno dos legados equivalentes para o código numérico Sankhya
        for cod_legado, cod_sankhya in MAPA_LEGADO_PARA_SANKHYA.items():
            if cod_sankhya not in linhas_por_cod:
                continue
            ja_existe_destino = Material.objects.filter(codigo_material=cod_sankhya).first()
            mat_leg = Material.objects.filter(codigo_material=cod_legado).first()
            if mat_leg and not ja_existe_destino:
                item_sk = linhas_por_cod[cod_sankhya]
                obj = mat_leg.instancia_especifica
                if not obj.codigo_fornecedor:
                    obj.codigo_fornecedor = cod_legado
                obj.codigo_material = cod_sankhya
                if item_sk["ncm"]:
                    obj.ncm = item_sk["ncm"]
                obj.grupo_sankhya = _mapear_grupo_sankhya(item_sk["grupo"])
                if not obj.unidade_preco and item_sk["unidade"] in unidades_map:
                    obj.unidade_preco = unidades_map[item_sk["unidade"]]
                if not obj.descricao:
                    obj.descricao = f"Descrição Sankhya: {item_sk['descricao']}"
                obj.save()
                resumo["legados_vinculados"] += 1

        # 3. Classifica e cadastra/atualiza todos os materiais relevantes da planilha
        for item in linhas:
            classif = classificar_item_sankhya(item)
            if not classif:
                continue

            model_cls, campos_especificos = classif
            cod = item["codigo"]
            grupo_sk = _mapear_grupo_sankhya(item["grupo"])
            forn = _detectar_fornecedor(item["descricao"].upper(), cache_forn)
            un_obj = unidades_map.get(item["unidade"])

            existente_base = Material.objects.filter(codigo_material=cod).first()
            if existente_base:
                obj = existente_base.instancia_especifica
                obj.grupo_sankhya = grupo_sk
                if item["ncm"]:
                    obj.ncm = item["ncm"]
                if not obj.fornecedor and forn:
                    obj.fornecedor = forn
                if not obj.unidade_preco and un_obj:
                    obj.unidade_preco = un_obj
                if isinstance(obj, type(model_cls())) and obj.__class__ == model_cls:
                    for k, v in campos_especificos.items():
                        atual = getattr(obj, k, None)
                        if (atual is None or atual == "" or atual == []) and v not in (None, "", []):
                            setattr(obj, k, v)
                obj.save()
                resumo["atualizados"] += 1
                fam_key = obj.tipo_material
            else:
                nome_limpo = item["descricao"][:150]
                novo = model_cls(
                    tipo_material=model_cls.TIPO_FIXO,
                    codigo_material=cod,
                    ncm=item["ncm"],
                    grupo_sankhya=grupo_sk,
                    nome=nome_limpo,
                    descricao=f"Grupo Sankhya: {item['grupo']} | Usado como: {item['usado_como']}",
                    fornecedor=forn,
                    unidade_preco=un_obj,
                    prioridade=2,
                    ativo=True,
                    **campos_especificos,
                )
                novo.full_clean()
                novo.save()
                resumo["criados"] += 1
                fam_key = novo.tipo_material

            resumo["por_familia"][fam_key] = resumo["por_familia"].get(fam_key, 0) + 1
            resumo["por_grupo_sankhya"][grupo_sk] = resumo["por_grupo_sankhya"].get(grupo_sk, 0) + 1

        # 4. Vincula componentes A+B nos sistemas bicomponentes
        resumo["sistemas_vinculados"] = _vincular_componentes_mistura()

        if dry_run:
            transaction.set_rollback(True)

    return resumo


def aplicar_precos_cotacao_referencia() -> list[dict]:
    """
    Aplica a tabela de preços unitários de referência aos itens correspondentes
    cadastrados no banco a partir da planilha do Sankhya.
    """
    hoje = timezone.localdate()
    unidades = _garantir_unidades()
    un_rl = unidades["RL"]
    un_kg = unidades["KG"]
    un_gl = unidades["GL"]

    atualizacoes = []

    def _set_preco(obj, preco_str: str, unidade: UnidadeMedida, extras: dict | None = None):
        inst = obj.instancia_especifica
        inst.preco = Decimal(preco_str)
        inst.unidade_preco = unidade
        inst.data_atualizacao_preco = hoje
        if extras:
            for k, v in extras.items():
                if hasattr(inst, k):
                    setattr(inst, k, v)
        inst.save()
        atualizacoes.append(
            {
                "id": inst.id,
                "codigo": inst.codigo_material or "",
                "nome": inst.nome,
                "preco": inst.preco,
                "unidade": unidade.simbolo,
            }
        )

    with transaction.atomic():
        # 1. Sisatherm 253.04-12 30 m -> R$ 54,00 / rl
        for m in Material.objects.filter(codigo_material="2816"):
            _set_preco(m, "54.00", un_rl, {"comprimento_rolo_m": Decimal("30.00")})

        # 2. Todos os condutores -> R$ 150,00 / kg
        for m in Condutor.objects.all():
            _set_preco(m, "150.00", un_kg)

        # 3 & 4. Aradur HY 2123 (R$ 132,00/kg) e Araldite CY 5538 (R$ 115,00/kg) + Sistema 100:40
        for m in Material.objects.filter(codigo_material="146"):
            _set_preco(m, "132.00", un_kg)
        for m in Material.objects.filter(codigo_material="148"):
            _set_preco(m, "115.00", un_kg)
        for m in Material.objects.filter(codigo_material__in=["RES-HU-001", "MAS-HU-001"]):
            _set_preco(m, "119.8571", un_kg)

        # 5. CoronaShield P8003 -> R$ 1.500,00 / kg
        for m in Material.objects.filter(codigo_material="1225"):
            _set_preco(m, "1500.00", un_kg)

        # 6. CoronaShield SC 217.01 / 0,85 x 33 mm x 50 m -> R$ 826,00 / rl
        for m in Material.objects.filter(codigo_material="406"):
            _set_preco(
                m,
                "826.00",
                un_rl,
                {
                    "espessura_mm": Decimal("0.850"),
                    "largura_mm": Decimal("33.00"),
                    "comprimento_rolo_m": Decimal("50.00"),
                },
            )
        for m in Material.objects.filter(codigo_material="FIT-VR-003"):
            _set_preco(m, "826.00", un_rl, {"comprimento_rolo_m": Decimal("50.00")})

        # 7. Cadarço de fibra de vidro -> R$ 16,50 / rl
        for m in Material.objects.filter(codigo_material__in=["255", "254", "257", "16901"]):
            extras = {"comprimento_rolo_m": Decimal("50.00")} if m.codigo_material == "255" else None
            _set_preco(m, "16.50", un_rl, extras)

        # 8. Kapton adesivado -> R$ 20,00 / rl
        for m in Material.objects.filter(codigo_material__in=["308", "10322", "2572", "2568", "1070"]):
            _set_preco(m, "20.00", un_rl)

        # 9. Fita de sacrifício 105.20-01 -> R$ 460,00 / rl
        for m in Material.objects.filter(codigo_material="19999"):
            _set_preco(m, "460.00", un_rl)

        # 10. Vermelho óxido ISO3004 A 4 kg -> R$ 1.046,00 / gl
        for m in Material.objects.filter(codigo_material="717"):
            _set_preco(m, "1046.00", un_gl, {"quantidade_embalagem": Decimal("4.000")})

        # 11. ISO 3004 B 1 kg -> R$ 406,00 / gl
        for m in Material.objects.filter(codigo_material="718"):
            _set_preco(m, "406.00", un_gl, {"quantidade_embalagem": Decimal("1.000")})

        # 12. Diluente ISO 136 5 l -> R$ 193,00 / gl
        for m in Material.objects.filter(codigo_material="5108"):
            _set_preco(m, "193.00", un_gl, {"quantidade_embalagem": Decimal("5.000")})

        # 13. Fita de poliéster -> R$ 100,00 / rl
        for m in Material.objects.filter(codigo_material__in=["1228", "1072", "12255", "12257", "424", "18783"]):
            _set_preco(m, "100.00", un_rl)

        # 14. Teflon com adesivo 0,13 mm x 1,2 x 15 m -> R$ 2.376,00 / rl
        for m in Material.objects.filter(codigo_material="672"):
            _set_preco(m, "2376.00", un_rl, {"comprimento_rolo_m": Decimal("15.00")})

        # 15. Teflon sem adesivo -> R$ 2.000,00 / rl
        for m in Material.objects.filter(codigo_material__in=["673", "2689"]):
            _set_preco(m, "2000.00", un_rl)

        # 16 & 17. Araldite F (R$ 110,00/kg) e Aradur 140 (R$ 100,00/kg) + Sistema 100:35
        for m in Material.objects.filter(codigo_material="149"):
            _set_preco(m, "110.00", un_kg)
        for m in Material.objects.filter(codigo_material="144"):
            _set_preco(m, "100.00", un_kg)
        for m in Material.objects.filter(codigo_material__in=["SIS-HU-149-144", "BAR-HU-001"]):
            _set_preco(m, "107.4074", un_kg)

        # 18. Vareta Silfoscoper 2,50MM X 500MM -> R$ 3.000,00 / kg
        for m in Material.objects.filter(codigo_material__in=["892", "CON-RH-001"]):
            _set_preco(m, "3000.00", un_kg)

    return atualizacoes

