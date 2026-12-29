using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using SolidWorks.Interop.sldworks;

internal static class EquacoesModeloCAD
{
    private static readonly Regex Referencia = new Regex("\"([^\"]+)\"");

    public static string[] VariaveisUsadas(IModelDoc2 doc)
    {
        var dependencias = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
        var usadas = new HashSet<string>(StringComparer.Ordinal);
        PercorrerConfiguracoes(doc, eqs =>
        {
            for (int i = 0; i < eqs.GetCount(); i++)
            {
                var equacao = eqs.get_Equation(i);
                var sinal = equacao.IndexOf('=');
                if (sinal < 0)
                    continue;
                var referencias = Referencia.Matches(equacao.Substring(sinal + 1))
                    .Cast<Match>().Select(m => m.Groups[1].Value);
                if (!eqs.get_GlobalVariable(i))
                {
                    usadas.UnionWith(referencias);
                    continue;
                }

                var nome = equacao.Substring(0, sinal).Trim().Trim('"');
                HashSet<string> entradas;
                if (!dependencias.TryGetValue(nome, out entradas))
                {
                    entradas = new HashSet<string>(StringComparer.Ordinal);
                    dependencias.Add(nome, entradas);
                }
                entradas.UnionWith(referencias);
            }
        });

        usadas.IntersectWith(dependencias.Keys);
        var pendentes = new Stack<string>(usadas);
        while (pendentes.Count > 0)
        {
            foreach (var nome in dependencias[pendentes.Pop()])
                if (dependencias.ContainsKey(nome) && usadas.Add(nome))
                    pendentes.Push(nome);
        }
        return usadas.OrderBy(nome => nome, StringComparer.Ordinal).ToArray();
    }

    public static void ValidarVariaveis(IEnumerable<string> usadas, IDictionary<string, string> fornecidas)
    {
        var faltantes = usadas.Except(fornecidas.Keys).ToArray();
        var excedentes = fornecidas.Keys.Except(usadas).ToArray();
        if (faltantes.Length > 0 || excedentes.Length > 0)
            throw new InvalidOperationException("O TXT e as variáveis usadas pelo template divergem."
                + (faltantes.Length > 0 ? " Faltam no TXT: " + String.Join(", ", faltantes) + "." : "")
                + (excedentes.Length > 0 ? " Sem uso no modelo: " + String.Join(", ", excedentes) + "." : ""));
    }

    public static void Preparar(IModelDoc2 doc, string equacoes, IDictionary<string, string> fornecidas)
    {
        PercorrerConfiguracoes(doc, eqs =>
        {
            eqs.LinkToFile = false;
            for (int i = eqs.GetCount() - 1; i >= 0; i--)
            {
                if (!eqs.get_GlobalVariable(i))
                    continue;
                string linha = eqs.get_Equation(i);
                int sinal = linha.IndexOf('=');
                var nome = linha.Substring(0, sinal).Trim().Trim('"');
                string expressao;
                if (!fornecidas.TryGetValue(nome, out expressao))
                {
                    if (eqs.Delete(i) < 0)
                        throw new InvalidOperationException("Falha ao remover a variável sem uso " + nome + ".");
                }
                else if (Normalizar(linha) != Normalizar(expressao) && !EhEntradaNumerica(expressao))
                    eqs.set_Equation(i, expressao);
            }
        });

        PercorrerConfiguracoes(doc, gestor =>
        {
            gestor.FilePath = equacoes;
            gestor.LinkToFile = true;
        });
    }

    public static void Conferir(IEquationMgr gestor, string equacoes, IDictionary<string, string> fornecidas)
    {
        if (!gestor.LinkToFile ||
            !String.Equals(System.IO.Path.GetFullPath(gestor.FilePath), System.IO.Path.GetFullPath(equacoes),
                StringComparison.OrdinalIgnoreCase) || !gestor.UpdateValuesFromExternalEquationFile())
            throw new InvalidOperationException("O SolidWorks não confirmou o vínculo com o TXT gerado.");

        var vistas = new HashSet<string>(StringComparer.Ordinal);
        for (int i = 0; i < gestor.GetCount(); i++)
        {
            if (!gestor.get_GlobalVariable(i))
                continue;
            string linha = gestor.get_Equation(i);
            int sinal = linha.IndexOf('=');
            var nome = linha.Substring(0, sinal).Trim().Trim('"');
            string expressao;
            if (!fornecidas.TryGetValue(nome, out expressao) || Normalizar(linha) != Normalizar(expressao))
                throw new InvalidOperationException("O SolidWorks não confirmou a equação de " + nome + ".");
            vistas.Add(nome);
        }
        var ausentes = fornecidas.Keys.Except(vistas).ToArray();
        if (ausentes.Length > 0)
            throw new InvalidOperationException("Equações não aplicadas: " + String.Join(", ", ausentes) + ".");
    }

    private static bool EhEntradaNumerica(string linha)
    {
        decimal valor;
        return LerNumero(linha, out valor);
    }

    private static bool LerNumero(string linha, out decimal valor)
    {
        return decimal.TryParse(linha.Substring(linha.IndexOf('=') + 1), System.Globalization.NumberStyles.Float,
            System.Globalization.CultureInfo.InvariantCulture, out valor);
    }

    private static string Normalizar(string linha)
    {
        int sinal = linha.IndexOf('=');
        decimal valor;
        if (LerNumero(linha, out valor))
        {
            return linha.Substring(0, sinal).Trim() + "=" +
                valor.ToString("G29", System.Globalization.CultureInfo.InvariantCulture);
        }
        return Regex.Replace(linha, @"\s+", "");
    }

    public static void PercorrerConfiguracoes(IModelDoc2 doc, Action<IEquationMgr> acao)
    {
        string inicial = doc.ConfigurationManager.ActiveConfiguration.Name;
        try
        {
            foreach (string nome in (string[])doc.GetConfigurationNames())
            {
                if (doc.ConfigurationManager.ActiveConfiguration.Name != nome &&
                    !doc.ShowConfiguration2(nome))
                    throw new InvalidOperationException("Não foi possível carregar a configuração " + nome + ".");
                acao(doc.GetEquationMgr());
            }
        }
        finally
        {
            doc.ShowConfiguration2(inicial);
        }
    }
}
