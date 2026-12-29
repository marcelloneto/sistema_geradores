using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

internal static class PropriedadesCAD
{
    private static readonly HashSet<string> Datas = new HashSet<string>(StringComparer.Ordinal)
    {
        "Data Projeto", "Data de Desenho", "Data de Verificação",
        "Data de Aprovação", "Data 01",
    };

    public static void Aplicar(IModelDoc2 doc, Dictionary<string, Dictionary<string, string>> propriedades)
    {
        if (propriedades.Count == 0)
            return;
        var nomes = new HashSet<string>((string[])doc.GetConfigurationNames(), StringComparer.Ordinal);
        var ausentes = propriedades.Keys.Where(nome => !nomes.Contains(nome)).ToArray();
        if (ausentes.Length > 0)
            throw new InvalidOperationException("Configurações não encontradas no template: "
                + String.Join(", ", ausentes) + ". Volte à etapa de medidas.");

        foreach (var config in propriedades)
        {
            if (config.Value.Count == 0)
                continue;
            var gerenciador = ((IConfiguration)doc.GetConfigurationByName(config.Key)).CustomPropertyManager;
            foreach (var campo in config.Value)
            {
                var tipo = swCustomInfoType_e.swCustomInfoText;
                string valor = campo.Value;
                if (Datas.Contains(campo.Key))
                {
                    tipo = swCustomInfoType_e.swCustomInfoDate;
                    valor = Data(campo.Value).ToShortDateString();
                }
                else if (campo.Key == "QUANTIDADE")
                    tipo = swCustomInfoType_e.swCustomInfoNumber;

                int resposta = gerenciador.Add3(campo.Key, (int)tipo, valor,
                    (int)swCustomPropertyAddOption_e.swCustomPropertyDeleteAndAdd);
                if (resposta != (int)swCustomInfoAddResult_e.swCustomInfoAddResult_AddedOrChanged)
                    throw new InvalidOperationException("Falha ao gravar " + campo.Key + " na configuração " + config.Key + ".");
            }
        }
    }

    public static void Conferir(IModelDoc2 doc, Dictionary<string, Dictionary<string, string>> propriedades)
    {
        foreach (var config in propriedades.Where(item => item.Value.Count > 0))
        {
            var gerenciador = ((IConfiguration)doc.GetConfigurationByName(config.Key)).CustomPropertyManager;
            foreach (var campo in config.Value)
            {
                string valor, resolvido;
                bool foiResolvido, vinculado;
                int resposta = gerenciador.Get6(campo.Key, true, out valor, out resolvido, out foiResolvido, out vinculado);
                bool igual = campo.Value == valor;
                if (Datas.Contains(campo.Key))
                {
                    DateTime salvo;
                    igual = DateTime.TryParse(valor, CultureInfo.CurrentCulture, DateTimeStyles.None, out salvo)
                        && salvo.Date == Data(campo.Value);
                }
                else if (campo.Key == "QUANTIDADE")
                {
                    decimal salvo;
                    igual = Decimal.TryParse(valor, out salvo) && salvo == Decimal.Parse(campo.Value, CultureInfo.InvariantCulture);
                }
                if (resposta == (int)swCustomInfoGetResult_e.swCustomInfoGetResult_NotPresent || !igual)
                    throw new InvalidOperationException("SolidWorks não confirmou " + campo.Key + " na configuração " + config.Key + ".");
            }
        }
    }

    private static DateTime Data(string valor)
    {
        return DateTime.ParseExact(valor, "yyyy-MM-dd", CultureInfo.InvariantCulture);
    }
}
