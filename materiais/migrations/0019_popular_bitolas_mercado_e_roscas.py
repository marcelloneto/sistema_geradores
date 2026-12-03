# Generated manually — Carga completa de bitolas comerciais em mm e roscas de fixadores

from decimal import Decimal
from django.db import migrations


def popular_bitolas_e_roscas(apps, schema_editor):
    BitolaComercial = apps.get_model("materiais", "BitolaComercial")
    OpcaoTecnicaMaterial = apps.get_model("materiais", "OpcaoTecnicaMaterial")

    # Limpa rótulos antigos apenas de polegadas em chapas para padronizar tudo em mm primeiro
    BitolaComercial.objects.filter(tipo_material="chapa").delete()

    # 1) CHAPAS (somente espessura em mm, com equivalência em polegadas quando comercial)
    chapas = [
        ("0,5 mm", Decimal("0.500")),
        ("0,6 mm", Decimal("0.600")),
        ("0,75 mm", Decimal("0.750")),
        ("0,8 mm", Decimal("0.800")),
        ("0,9 mm", Decimal("0.900")),
        ("1 mm", Decimal("1.000")),
        ("1,2 mm", Decimal("1.200")),
        ("1,5 mm", Decimal("1.500")),
        ('1,59 mm (1/16")', Decimal("1.588")),
        ("2 mm", Decimal("2.000")),
        ("2,25 mm", Decimal("2.250")),
        ("2,65 mm", Decimal("2.650")),
        ("3 mm", Decimal("3.000")),
        ('3,18 mm (1/8")', Decimal("3.175")),
        ("4 mm", Decimal("4.000")),
        ('4,76 mm (3/16")', Decimal("4.763")),
        ("5 mm", Decimal("5.000")),
        ("6 mm", Decimal("6.000")),
        ('6,35 mm (1/4")', Decimal("6.350")),
        ('7,94 mm (5/16")', Decimal("7.938")),
        ("8 mm", Decimal("8.000")),
        ('9,53 mm (3/8")', Decimal("9.525")),
        ("10 mm", Decimal("10.000")),
        ("12 mm", Decimal("12.000")),
        ('12,70 mm (1/2")', Decimal("12.700")),
        ('15,88 mm (5/8")', Decimal("15.875")),
        ("16 mm", Decimal("16.000")),
        ('19,05 mm (3/4")', Decimal("19.050")),
        ("20 mm", Decimal("20.000")),
        ('22,23 mm (7/8")', Decimal("22.225")),
        ("25 mm", Decimal("25.000")),
        ('25,40 mm (1")', Decimal("25.400")),
        ('31,75 mm (1.1/4")', Decimal("31.750")),
        ('38,10 mm (1.1/2")', Decimal("38.100")),
        ('50,80 mm (2")', Decimal("50.800")),
        ('63,50 mm (2.1/2")', Decimal("63.500")),
        ('76,20 mm (3")', Decimal("76.200")),
    ]
    for rot, esp in chapas:
        BitolaComercial.objects.update_or_create(
            tipo_material="chapa",
            rotulo=rot,
            defaults={"espessura_mm": esp, "tolerancia_mm": Decimal("0.200"), "ativo": True},
        )

    # 2) BARRAS CHATAS (largura x espessura em mm)
    barras_chatas = [
        # (rotulo, largura_mm, espessura_mm)
        ('12,70 mm (1/2") × 3,18 mm (1/8")', Decimal("12.700"), Decimal("3.175")),
        ('12,70 mm (1/2") × 4,76 mm (3/16")', Decimal("12.700"), Decimal("4.763")),
        ('15,88 mm (5/8") × 3,18 mm (1/8")', Decimal("15.875"), Decimal("3.175")),
        ('15,88 mm (5/8") × 4,76 mm (3/16")', Decimal("15.875"), Decimal("4.763")),
        ('19,05 mm (3/4") × 3,18 mm (1/8")', Decimal("19.050"), Decimal("3.175")),
        ('19,05 mm (3/4") × 4,76 mm (3/16")', Decimal("19.050"), Decimal("4.763")),
        ('19,05 mm (3/4") × 6,35 mm (1/4")', Decimal("19.050"), Decimal("6.350")),
        ('25,40 mm (1") × 3,18 mm (1/8")', Decimal("25.400"), Decimal("3.175")),
        ('25,40 mm (1") × 4,76 mm (3/16")', Decimal("25.400"), Decimal("4.763")),
        ('25,40 mm (1") × 6,35 mm (1/4")', Decimal("25.400"), Decimal("6.350")),
        ('25,40 mm (1") × 9,53 mm (3/8")', Decimal("25.400"), Decimal("9.525")),
        ('31,75 mm (1.1/4") × 3,18 mm (1/8")', Decimal("31.750"), Decimal("3.175")),
        ('31,75 mm (1.1/4") × 4,76 mm (3/16")', Decimal("31.750"), Decimal("4.763")),
        ('31,75 mm (1.1/4") × 6,35 mm (1/4")', Decimal("31.750"), Decimal("6.350")),
        ('38,10 mm (1.1/2") × 4,76 mm (3/16")', Decimal("38.100"), Decimal("4.763")),
        ('38,10 mm (1.1/2") × 6,35 mm (1/4")', Decimal("38.100"), Decimal("6.350")),
        ('38,10 mm (1.1/2") × 9,53 mm (3/8")', Decimal("38.100"), Decimal("9.525")),
        ('50,80 mm (2") × 4,76 mm (3/16")', Decimal("50.800"), Decimal("4.763")),
        ('50,80 mm (2") × 6,35 mm (1/4")', Decimal("50.800"), Decimal("6.350")),
        ('50,80 mm (2") × 9,53 mm (3/8")', Decimal("50.800"), Decimal("9.525")),
        ('50,80 mm (2") × 12,70 mm (1/2")', Decimal("50.800"), Decimal("12.700")),
        ('63,50 mm (2.1/2") × 6,35 mm (1/4")', Decimal("63.500"), Decimal("6.350")),
        ('63,50 mm (2.1/2") × 9,53 mm (3/8")', Decimal("63.500"), Decimal("9.525")),
        ('63,50 mm (2.1/2") × 12,70 mm (1/2")', Decimal("63.500"), Decimal("12.700")),
        ('76,20 mm (3") × 6,35 mm (1/4")', Decimal("76.200"), Decimal("6.350")),
        ('76,20 mm (3") × 9,53 mm (3/8")', Decimal("76.200"), Decimal("9.525")),
        ('76,20 mm (3") × 12,70 mm (1/2")', Decimal("76.200"), Decimal("12.700")),
        ('101,60 mm (4") × 6,35 mm (1/4")', Decimal("101.600"), Decimal("6.350")),
        ('101,60 mm (4") × 9,53 mm (3/8")', Decimal("101.600"), Decimal("9.525")),
        ('101,60 mm (4") × 12,70 mm (1/2")', Decimal("101.600"), Decimal("12.700")),
        ('101,60 mm (4") × 19,05 mm (3/4")', Decimal("101.600"), Decimal("19.050")),
        ('152,40 mm (6") × 12,70 mm (1/2")', Decimal("152.400"), Decimal("12.700")),
    ]
    for rot, larg, esp in barras_chatas:
        BitolaComercial.objects.update_or_create(
            tipo_material="barra_chata",
            rotulo=rot,
            defaults={"largura_mm": larg, "espessura_mm": esp, "tolerancia_mm": Decimal("0.350"), "ativo": True},
        )

    # 3) CANTONEIRAS — Abas Iguais e Desiguais (largura_mm = Aba A, aba_b_mm = Aba B, espessura_mm)
    cantoneiras_iguais = [
        ('12,70 mm (1/2") × 3,18 mm (1/8")', Decimal("12.700"), Decimal("3.175")),
        ('15,88 mm (5/8") × 3,18 mm (1/8")', Decimal("15.875"), Decimal("3.175")),
        ('19,05 mm (3/4") × 3,18 mm (1/8")', Decimal("19.050"), Decimal("3.175")),
        ('25,40 mm (1") × 3,18 mm (1/8")', Decimal("25.400"), Decimal("3.175")),
        ('25,40 mm (1") × 4,76 mm (3/16")', Decimal("25.400"), Decimal("4.763")),
        ('31,75 mm (1.1/4") × 3,18 mm (1/8")', Decimal("31.750"), Decimal("3.175")),
        ('31,75 mm (1.1/4") × 4,76 mm (3/16")', Decimal("31.750"), Decimal("4.763")),
        ('38,10 mm (1.1/2") × 3,18 mm (1/8")', Decimal("38.100"), Decimal("3.175")),
        ('38,10 mm (1.1/2") × 4,76 mm (3/16")', Decimal("38.100"), Decimal("4.763")),
        ('38,10 mm (1.1/2") × 6,35 mm (1/4")', Decimal("38.100"), Decimal("6.350")),
        ('50,80 mm (2") × 4,76 mm (3/16")', Decimal("50.800"), Decimal("4.763")),
        ('50,80 mm (2") × 6,35 mm (1/4")', Decimal("50.800"), Decimal("6.350")),
        ('50,80 mm (2") × 7,94 mm (5/16")', Decimal("50.800"), Decimal("7.938")),
        ('63,50 mm (2.1/2") × 6,35 mm (1/4")', Decimal("63.500"), Decimal("6.350")),
        ('63,50 mm (2.1/2") × 9,53 mm (3/8")', Decimal("63.500"), Decimal("9.525")),
        ('76,20 mm (3") × 6,35 mm (1/4")', Decimal("76.200"), Decimal("6.350")),
        ('76,20 mm (3") × 7,94 mm (5/16")', Decimal("76.200"), Decimal("7.938")),
        ('76,20 mm (3") × 9,53 mm (3/8")', Decimal("76.200"), Decimal("9.525")),
        ('101,60 mm (4") × 9,53 mm (3/8")', Decimal("101.600"), Decimal("9.525")),
        ('101,60 mm (4") × 12,70 mm (1/2")', Decimal("101.600"), Decimal("12.700")),
        ('127,00 mm (5") × 9,53 mm (3/8")', Decimal("127.000"), Decimal("9.525")),
        ('152,40 mm (6") × 12,70 mm (1/2")', Decimal("152.400"), Decimal("12.700")),
    ]
    for rot, aba, esp in cantoneiras_iguais:
        BitolaComercial.objects.update_or_create(
            tipo_material="cantoneira",
            rotulo=rot,
            defaults={
                "tipo_abas": "iguais",
                "largura_mm": aba,
                "aba_b_mm": aba,
                "espessura_mm": esp,
                "tolerancia_mm": Decimal("0.350"),
                "ativo": True,
            },
        )

    cantoneiras_desiguais = [
        ('50,80 × 38,10 × 4,76 mm (2" × 1.1/2" × 3/16")', Decimal("50.800"), Decimal("38.100"), Decimal("4.763")),
        ('63,50 × 38,10 × 4,76 mm (2.1/2" × 1.1/2" × 3/16")', Decimal("63.500"), Decimal("38.100"), Decimal("4.763")),
        ('76,20 × 50,80 × 6,35 mm (3" × 2" × 1/4")', Decimal("76.200"), Decimal("50.800"), Decimal("6.350")),
        ('76,20 × 50,80 × 9,53 mm (3" × 2" × 3/8")', Decimal("76.200"), Decimal("50.800"), Decimal("9.525")),
        ('101,60 × 76,20 × 6,35 mm (4" × 3" × 1/4")', Decimal("101.600"), Decimal("76.200"), Decimal("6.350")),
        ('101,60 × 76,20 × 9,53 mm (4" × 3" × 3/8")', Decimal("101.600"), Decimal("76.200"), Decimal("9.525")),
        ('127,00 × 76,20 × 9,53 mm (5" × 3" × 3/8")', Decimal("127.000"), Decimal("76.200"), Decimal("9.525")),
        ('152,40 × 101,60 × 9,53 mm (6" × 4" × 3/8")', Decimal("152.400"), Decimal("101.600"), Decimal("9.525")),
    ]
    for rot, aba_a, aba_b, esp in cantoneiras_desiguais:
        BitolaComercial.objects.update_or_create(
            tipo_material="cantoneira",
            rotulo=rot,
            defaults={
                "tipo_abas": "desiguais",
                "largura_mm": aba_a,
                "aba_b_mm": aba_b,
                "espessura_mm": esp,
                "tolerancia_mm": Decimal("0.350"),
                "ativo": True,
            },
        )

    # 4) TUBOS, PERFIS E BARRAS (por formato)
    tubos_perfis = [
        # (formato, rotulo, diam, alt, larg, esp)
        ("tubo_quadrado", "20 × 20 × 1,5 mm", None, Decimal("20"), Decimal("20"), Decimal("1.500")),
        ("tubo_quadrado", "20 × 20 × 2,0 mm", None, Decimal("20"), Decimal("20"), Decimal("2.000")),
        ("tubo_quadrado", "25 × 25 × 2,0 mm", None, Decimal("25"), Decimal("25"), Decimal("2.000")),
        ("tubo_quadrado", "30 × 30 × 2,0 mm", None, Decimal("30"), Decimal("30"), Decimal("2.000")),
        ("tubo_quadrado", "40 × 40 × 2,0 mm", None, Decimal("40"), Decimal("40"), Decimal("2.000")),
        ("tubo_quadrado", "40 × 40 × 3,0 mm", None, Decimal("40"), Decimal("40"), Decimal("3.000")),
        ("tubo_quadrado", "50 × 50 × 2,0 mm", None, Decimal("50"), Decimal("50"), Decimal("2.000")),
        ("tubo_quadrado", "50 × 50 × 3,0 mm", None, Decimal("50"), Decimal("50"), Decimal("3.000")),
        ("tubo_quadrado", "60 × 60 × 3,0 mm", None, Decimal("60"), Decimal("60"), Decimal("3.000")),
        ("tubo_quadrado", "80 × 80 × 3,0 mm", None, Decimal("80"), Decimal("80"), Decimal("3.000")),
        ("tubo_quadrado", "100 × 100 × 4,75 mm", None, Decimal("100"), Decimal("100"), Decimal("4.750")),
        ("tubo_retangular", "40 × 20 × 2,0 mm", None, Decimal("40"), Decimal("20"), Decimal("2.000")),
        ("tubo_retangular", "50 × 30 × 2,0 mm", None, Decimal("50"), Decimal("30"), Decimal("2.000")),
        ("tubo_retangular", "50 × 30 × 3,0 mm", None, Decimal("50"), Decimal("30"), Decimal("3.000")),
        ("tubo_retangular", "60 × 40 × 2,0 mm", None, Decimal("60"), Decimal("40"), Decimal("2.000")),
        ("tubo_retangular", "60 × 40 × 3,0 mm", None, Decimal("60"), Decimal("40"), Decimal("3.000")),
        ("tubo_retangular", "80 × 40 × 3,0 mm", None, Decimal("80"), Decimal("40"), Decimal("3.000")),
        ("tubo_retangular", "100 × 50 × 3,0 mm", None, Decimal("100"), Decimal("50"), Decimal("3.000")),
        ("tubo_retangular", "120 × 60 × 4,75 mm", None, Decimal("120"), Decimal("60"), Decimal("4.750")),
        ("tubo_redondo", 'Ø 25,40 × 2,0 mm (1")', Decimal("25.400"), None, None, Decimal("2.000")),
        ("tubo_redondo", 'Ø 25,40 × 3,0 mm (1")', Decimal("25.400"), None, None, Decimal("3.000")),
        ("tubo_redondo", 'Ø 31,75 × 2,0 mm (1.1/4")', Decimal("31.750"), None, None, Decimal("2.000")),
        ("tubo_redondo", 'Ø 38,10 × 3,0 mm (1.1/2")', Decimal("38.100"), None, None, Decimal("3.000")),
        ("tubo_redondo", 'Ø 50,80 × 3,0 mm (2")', Decimal("50.800"), None, None, Decimal("3.000")),
        ("tubo_redondo", 'Ø 63,50 × 3,0 mm (2.1/2")', Decimal("63.500"), None, None, Decimal("3.000")),
        ("tubo_redondo", 'Ø 76,20 × 3,0 mm (3")', Decimal("76.200"), None, None, Decimal("3.000")),
        ("tubo_redondo", 'Ø 101,60 × 4,75 mm (4")', Decimal("101.600"), None, None, Decimal("4.750")),
        ("tubo_redondo", 'Ø 114,30 × 6,02 mm (4" Sch 40)', Decimal("114.300"), None, None, Decimal("6.020")),
        ("tubo_redondo", 'Ø 168,30 × 7,11 mm (6" Sch 40)', Decimal("168.300"), None, None, Decimal("7.110")),
        ("barra_redonda", 'Ø 12,70 mm (1/2")', Decimal("12.700"), None, None, None),
        ("barra_redonda", 'Ø 15,88 mm (5/8")', Decimal("15.875"), None, None, None),
        ("barra_redonda", 'Ø 19,05 mm (3/4")', Decimal("19.050"), None, None, None),
        ("barra_redonda", 'Ø 25,40 mm (1")', Decimal("25.400"), None, None, None),
        ("barra_redonda", 'Ø 31,75 mm (1.1/4")', Decimal("31.750"), None, None, None),
        ("barra_redonda", 'Ø 38,10 mm (1.1/2")', Decimal("38.100"), None, None, None),
        ("barra_redonda", "Ø 50 mm", Decimal("50.000"), None, None, None),
        ("barra_redonda", 'Ø 63,50 mm (2.1/2")', Decimal("63.500"), None, None, None),
        ("barra_redonda", 'Ø 76,20 mm (3")', Decimal("76.200"), None, None, None),
        ("barra_redonda", "Ø 100 mm", Decimal("100.000"), None, None, None),
        ("barra_redonda", "Ø 120 mm", Decimal("120.000"), None, None, None),
        ("barra_redonda", "Ø 150 mm", Decimal("150.000"), None, None, None),
        ("barra_redonda", "Ø 200 mm", Decimal("200.000"), None, None, None),
        ("barra_redonda", "Ø 250 mm", Decimal("250.000"), None, None, None),
        ("barra_redonda", "Ø 300 mm", Decimal("300.000"), None, None, None),
        ("barra_quadrada", '12,70 × 12,70 mm (1/2")', None, Decimal("12.700"), Decimal("12.700"), None),
        ("barra_quadrada", '15,88 × 15,88 mm (5/8")', None, Decimal("15.875"), Decimal("15.875"), None),
        ("barra_quadrada", '19,05 × 19,05 mm (3/4")', None, Decimal("19.050"), Decimal("19.050"), None),
        ("barra_quadrada", '25,40 × 25,40 mm (1")', None, Decimal("25.400"), Decimal("25.400"), None),
        ("barra_quadrada", '38,10 × 38,10 mm (1.1/2")', None, Decimal("38.100"), Decimal("38.100"), None),
        ("barra_quadrada", '50,80 × 50,80 mm (2")', None, Decimal("50.800"), Decimal("50.800"), None),
        ("perfil_u", 'U 76,2 × 35,8 × 4,3 mm (3")', None, Decimal("76.200"), Decimal("35.800"), Decimal("4.300")),
        ("perfil_u", 'U 101,6 × 40,2 × 4,7 mm (4")', None, Decimal("101.600"), Decimal("40.200"), Decimal("4.700")),
        ("perfil_u", 'U 127,0 × 44,5 × 4,8 mm (5")', None, Decimal("127.000"), Decimal("44.500"), Decimal("4.800")),
        ("perfil_u", 'U 152,4 × 48,8 × 5,1 mm (6")', None, Decimal("152.400"), Decimal("48.800"), Decimal("5.100")),
        ("perfil_u", 'U 203,2 × 57,4 × 5,6 mm (8")', None, Decimal("203.200"), Decimal("57.400"), Decimal("5.600")),
        ("perfil_u", 'U 254,0 × 66,0 × 6,1 mm (10")', None, Decimal("254.000"), Decimal("66.000"), Decimal("6.100")),
        ("perfil_i", 'I 76,2 × 59,2 × 4,3 mm (3")', None, Decimal("76.200"), Decimal("59.200"), Decimal("4.300")),
        ("perfil_i", 'I 101,6 × 67,6 × 4,9 mm (4")', None, Decimal("101.600"), Decimal("67.600"), Decimal("4.900")),
        ("perfil_i", 'I 152,4 × 84,6 × 5,9 mm (6")', None, Decimal("152.400"), Decimal("84.600"), Decimal("5.900")),
        ("perfil_i", 'I 203,2 × 101,6 × 6,9 mm (8")', None, Decimal("203.200"), Decimal("101.600"), Decimal("6.900")),
    ]
    for fmt, rot, diam, alt, larg, esp in tubos_perfis:
        BitolaComercial.objects.update_or_create(
            tipo_material="tubo_perfil",
            rotulo=rot,
            defaults={
                "formato": fmt,
                "diametro_externo_mm": diam,
                "altura_mm": alt,
                "largura_mm": larg,
                "espessura_mm": esp,
                "tolerancia_mm": Decimal("0.500"),
                "ativo": True,
            },
        )

    # 5) ROSCAS MÉTRICAS E EM POLEGADAS PARA FIXADORES
    roscas_metricas = [
        "M3", "M4", "M5", "M6", "M8", "M10", "M12", "M14", "M16",
        "M18", "M20", "M22", "M24", "M27", "M30", "M36", "M42", "M48",
    ]
    for idx, r in enumerate(roscas_metricas, start=1):
        OpcaoTecnicaMaterial.objects.update_or_create(
            grupo="rosca_metrica",
            codigo=r.lower(),
            defaults={"nome": r, "ordem": idx * 10, "ativo": True},
        )

    roscas_polegada = [
        '1/4" UNC', '5/16" UNC', '3/8" UNC', '7/16" UNC', '1/2" UNC',
        '5/8" UNC', '3/4" UNC', '7/8" UNC', '1" UNC', '1.1/4" UNC', '1.1/2" UNC',
        '1/4" UNF', '3/8" UNF', '1/2" UNF', '3/4" UNF', '1" UNF',
    ]
    for idx, r in enumerate(roscas_polegada, start=1):
        cod = r.lower().replace('"', "pol").replace(" ", "_").replace("/", "_")
        OpcaoTecnicaMaterial.objects.update_or_create(
            grupo="rosca_polegada",
            codigo=cod,
            defaults={"nome": r, "ordem": idx * 10, "ativo": True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ("materiais", "0018_expandir_bitola_comercial_e_roscas"),
    ]

    operations = [
        migrations.RunPython(popular_bitolas_e_roscas, migrations.RunPython.noop),
    ]
