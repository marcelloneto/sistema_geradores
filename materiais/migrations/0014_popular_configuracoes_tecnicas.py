# Generated manually — Carga inicial das tabelas de configuração técnica

from decimal import Decimal
from django.db import migrations


def popular_configuracoes_tecnicas(apps, schema_editor):
    NormaTecnica = apps.get_model("materiais", "NormaTecnica")
    LigaMetalicaConfig = apps.get_model("materiais", "LigaMetalicaConfig")
    BitolaComercial = apps.get_model("materiais", "BitolaComercial")
    RegraCodificacaoMaterial = apps.get_model("materiais", "RegraCodificacaoMaterial")

    # 1) Normas Técnicas (DIN / ISO)
    normas = [
        ("DIN 912", "DIN", "fixador", "parafuso_allen", "PA", "", "", "Parafuso cabeça cilíndrica com sextavado interno (Allen)"),
        ("ISO 4762", "ISO", "fixador", "parafuso_allen", "PA", "", "", "Parafuso cabeça cilíndrica com sextavado interno (equivalente DIN 912)"),
        ("DIN 916", "DIN", "fixador", "parafuso_allen", "PASC", "", "SEM CABECA", "Parafuso sem cabeça sextavado interno ponta copo"),
        ("ISO 4029", "ISO", "fixador", "parafuso_allen", "PASC", "", "SEM CABECA", "Parafuso sem cabeça sextavado interno ponta copo (equivalente DIN 916)"),
        ("DIN 933", "DIN", "fixador", "parafuso_sextavado", "PS", "", "", "Parafuso cabeça sextavada rosca inteira"),
        ("DIN 931", "DIN", "fixador", "parafuso_sextavado", "PS", "", "", "Parafuso cabeça sextavada rosca parcial"),
        ("ISO 4017", "ISO", "fixador", "parafuso_sextavado", "PS", "", "", "Parafuso cabeça sextavada rosca inteira (equivalente DIN 933)"),
        ("ISO 10642", "ISO", "fixador", "parafuso_allen_conico", "PA", "-CON", "CONIC", "Parafuso cabeça escareada cônica com sextavado interno"),
        ("DIN 7991", "DIN", "fixador", "parafuso_allen_conico", "PA", "-CON", "CONIC", "Parafuso cabeça escareada cônica com sextavado interno"),
        ("DIN 125", "DIN", "fixador", "arruela_lisa", "AR", "", "", "Arruela lisa"),
        ("ISO 7089", "ISO", "fixador", "arruela_lisa", "AR", "", "", "Arruela lisa (equivalente DIN 125)"),
        ("DIN 127", "DIN", "fixador", "arruela_pressao", "ARP", "", "", "Arruela de pressão"),
        ("DIN 934", "DIN", "fixador", "porca", "PC", "", "", "Porca sextavada"),
        ("ISO 4032", "ISO", "fixador", "porca", "PC", "", "", "Porca sextavada (equivalente DIN 934)"),
        ("DIN 471", "DIN", "fixador", "pino_chaveta", "AE", "", "ANEL ELASTICO", "Anel elástico para eixos (externo)"),
        ("DIN 472", "DIN", "fixador", "pino_chaveta", "AE", "", "ANEL ELASTICO", "Anel elástico para furos (interno)"),
        ("DIN 6885", "DIN", "fixador", "pino_chaveta", "CHV", "", "CHAVETA", "Chaveta paralela"),
        ("DIN 975", "DIN", "fixador", "prisioneiro", "PR", "", "PRISIONEIRO", "Barra roscada / prisioneiro"),
    ]
    for cod, org, cat, tip_fix, pref, suf, kws, desc in normas:
        NormaTecnica.objects.update_or_create(
            codigo=cod,
            defaults={
                "orgao": org,
                "categoria_lm": cat,
                "tipo_fixador_padrao": tip_fix,
                "prefixo_codigo": pref,
                "sufixo_codigo": suf,
                "palavras_chave": kws,
                "descricao": desc,
                "ativo": True,
            },
        )

    # 2) Ligas Metálicas (ordem controla precedência de aliases, ex.: 316 antes de 304/INOX)
    ligas = [
        ("AISI 1020", "Aço Carbono AISI 1020", "1020", Decimal("7850.00"), "1020,SAE 1020,AISI 1020", 10),
        ("ASTM A36", "Aço Estrutural ASTM A36", "A36", Decimal("7850.00"), "A36,A-36,ASTM 36,ASTM A36", 20),
        ("AISI 1045", "Aço Carbono AISI 1045", "1045", Decimal("7850.00"), "1045,SAE 1045,AISI 1045", 30),
        ("AISI 4140", "Aço Liga AISI 4140", "4140", Decimal("7850.00"), "4140,SAE 4140,AISI 4140", 40),
        ("AISI 4340", "Aço Liga AISI 4340", "4340", Decimal("7850.00"), "4340,SAE 4340,AISI 4340", 50),
        ("AISI 316", "Aço Inox AISI 316", "316", Decimal("8000.00"), "316,AISI 316,INOX 316", 60),
        ("AISI 304", "Aço Inox AISI 304", "304", Decimal("7930.00"), "304,AISI 304,INOX", 70),
        ("ACO SILICIO", "Aço Silício (Elétrico)", "SIL", Decimal("7650.00"), "SILICIO,M19,M36", 80),
        ("LIGA DE ACO", "Liga de Aço (Fixadores)", "ACO", Decimal("7850.00"), "LIGA DE ACO,ACO LIGA", 90),
        ("ALUMINIO", "Alumínio (5052 / 6061 / 6063)", "ALU", Decimal("2700.00"), "ALUMIN,5052,6061,6063", 100),
        ("COBRE", "Cobre Eletrolítico", "CU", Decimal("8960.00"), "COBRE,CU", 110),
        ("LATAO", "Latão", "LAT", Decimal("8500.00"), "LATAO", 120),
        ("BRONZE", "Bronze", "BRZ", Decimal("8800.00"), "BRONZE", 130),
        ("OUTRO", "Outra Liga / Especificar", "GER", Decimal("7850.00"), "", 999),
    ]
    for cod, nome, sigla, dens, aliases, ordem in ligas:
        LigaMetalicaConfig.objects.update_or_create(
            codigo=cod,
            defaults={
                "nome": nome,
                "sigla_codigo": sigla,
                "densidade_kg_m3": dens,
                "aliases": aliases,
                "ordem": ordem,
                "ativo": True,
            },
        )

    # 3) Bitolas Comerciais de Chapa
    bitolas_chapa = [
        (Decimal("1.500"), "1,5 mm"),
        (Decimal("1.588"), '1/16"'),
        (Decimal("2.000"), "2 mm"),
        (Decimal("2.650"), "2,65 mm"),
        (Decimal("3.000"), "3 mm"),
        (Decimal("3.175"), '1/8"'),
        (Decimal("4.000"), "4 mm"),
        (Decimal("4.763"), '3/16"'),
        (Decimal("5.000"), "5 mm"),
        (Decimal("6.000"), "6 mm"),
        (Decimal("6.350"), '1/4"'),
        (Decimal("7.938"), '5/16"'),
        (Decimal("8.000"), "8 mm"),
        (Decimal("9.525"), '3/8"'),
        (Decimal("10.000"), "10 mm"),
        (Decimal("12.000"), "12 mm"),
        (Decimal("12.700"), '1/2"'),
        (Decimal("15.875"), '5/8"'),
        (Decimal("16.000"), "16 mm"),
        (Decimal("19.050"), '3/4"'),
        (Decimal("20.000"), "20 mm"),
        (Decimal("22.225"), '7/8"'),
        (Decimal("25.000"), "25 mm"),
        (Decimal("25.400"), '1"'),
        (Decimal("31.750"), '1.1/4"'),
        (Decimal("38.100"), '1.1/2"'),
        (Decimal("50.800"), '2"'),
    ]
    for esp, rot in bitolas_chapa:
        BitolaComercial.objects.update_or_create(
            tipo_material="chapa",
            rotulo=rot,
            defaults={
                "espessura_mm": esp,
                "tolerancia_mm": Decimal("0.200"),
                "ativo": True,
            },
        )

    # 4) Regras de Codificação e Classificação
    regras = [
        # Fixadores
        ("fixador", "anel_elastico", "fixador", "FIX-AE", "", "ANEL ELASTICO", 10, "Ex.: FIX-AE-E170"),
        ("fixador", "chaveta", "fixador", "FIX-CHV", "", "CHAVETA", 15, "Ex.: FIX-CHV-25X14"),
        ("fixador", "arruela_pressao", "fixador", "FIX-ARP", "", "ARRUELA DE PRESSAO,ARRUELA PRESSAO", 20, "Ex.: FIX-ARP-M16"),
        ("fixador", "arruela_lisa", "fixador", "FIX-AR", "", "ARRUELA", 25, "Ex.: FIX-AR-M16"),
        ("fixador", "porca", "fixador", "FIX-PC", "", "PORCA", 30, "Ex.: FIX-PC-M16"),
        ("fixador", "prisioneiro", "fixador", "FIX-PR", "", "PRISIONEIRO,BARRA ROSCADA", 35, "Ex.: FIX-PR-M16X100"),
        ("fixador", "parafuso_sem_cabeca", "fixador", "FIX-PASC", "", "SEM CABECA", 40, "Ex.: FIX-PASC-M10X20"),
        ("fixador", "parafuso_allen_conico", "fixador", "FIX-PA", "-CON", "CONIC,ESCAREAD", 45, "Ex.: FIX-PA-M6X10-CON"),
        ("fixador", "parafuso_sextavado", "fixador", "FIX-PS", "", "SEXTAV", 50, "Ex.: FIX-PS-M16X65"),
        ("fixador", "parafuso_allen", "fixador", "FIX-PA", "", "ALLEN,PARAFUSO", 55, "Ex.: FIX-PA-M20X50"),
        ("fixador", "pino_chaveta", "fixador", "FIX-PN", "", "CONTRAPINO,PINO", 60, "Ex.: FIX-PN-..."),
        # Transmissão e Movimentação
        ("transmissao_movimentacao", "rolamento", "transmissao", "TM-ROL", "", "ROLAMENTO,SKF,FAG,NSK,NTN,TIMKEN", 10, "Ex.: TM-ROL-6312-2Z"),
        ("transmissao_movimentacao", "mancal", "transmissao", "TM-MNC", "", "MANCAL", 15, "Ex.: TM-MNC-SNL515"),
        ("transmissao_movimentacao", "retentor_vedacao", "transmissao", "TM-RET", "", "RETENTOR,VEDACAO,O-RING,ORING", 20, "Ex.: TM-RET-50X72X10"),
        ("transmissao_movimentacao", "engrenagem", "transmissao", "TM-ENG", "", "ENGRENAGEM", 25, "Ex.: TM-ENG-..."),
        ("transmissao_movimentacao", "polia", "transmissao", "TM-POL", "", "POLIA", 30, "Ex.: TM-POL-..."),
        ("transmissao_movimentacao", "correia_corrente", "transmissao", "TM-COR", "", "CORREIA,CORRENTE", 35, "Ex.: TM-COR-..."),
        ("transmissao_movimentacao", "acoplamento", "transmissao", "TM-ACP", "", "ACOPLAMENTO", 40, "Ex.: TM-ACP-..."),
        ("transmissao_movimentacao", "bucha_guia", "transmissao", "TM-BCH", "", "GUIA LINEAR", 45, "Ex.: TM-BCH-..."),
        # Estruturais
        ("chapa", "", "estrutural", "CH", "", "CHAPA", 10, "Ex.: CH-1020-3/8"),
        ("barra_chata", "", "estrutural", "BC", "", "BARRA CHATA", 15, "Ex.: BC-1020-1/4X2"),
        ("cantoneira", "", "estrutural", "CANT", "", "CANTONEIRA,PERFIL L", 20, "Ex.: CANT-A36-2X1/4"),
        ("tubo_perfil", "metalon", "estrutural", "TP-MET", "", "METALON", 25, "Ex.: TP-MET-1020-50X50"),
        ("tubo_perfil", "perfil_u", "estrutural", "TP-PU", "", "PERFIL U", 30, "Ex.: TP-PU-A36-100"),
        ("tubo_perfil", "barra_redonda", "estrutural", "TP-BR", "", "TARUGO,BARRA REDONDA", 35, "Ex.: TP-BR-1045-120"),
        ("tubo_perfil", "tubo_redondo", "estrutural", "TP-TR", "", "TUBO", 40, "Ex.: TP-TR-1020-2POL"),
        ("tubo_perfil", "outro", "estrutural", "TP-PF", "", "PERFIL,BARRA QUADRADA", 45, "Ex.: TP-PF-A36-STD"),
        # Auxiliar
        ("auxiliar", "", "estrutural", "AUX", "", "", 99, "Ex.: AUX-FELTRO-FS-170"),
    ]
    for tip, sub, cat, pref, suf, kws, prio, desc in regras:
        RegraCodificacaoMaterial.objects.update_or_create(
            tipo_material=tip,
            subtipo=sub,
            prefixo=pref,
            defaults={
                "categoria_lm": cat,
                "sufixo": suf,
                "palavras_chave": kws,
                "prioridade": prio,
                "descricao": desc,
                "ativo": True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ("materiais", "0013_tabelas_configuracao_tecnica"),
    ]

    operations = [
        migrations.RunPython(popular_configuracoes_tecnicas, migrations.RunPython.noop),
    ]

