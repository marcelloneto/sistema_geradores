using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class GeradorRoebel
{
    public static string[] Configuracoes(string template)
    {
        var app = (ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
        IModelDoc2 doc = null;
        try
        {
            doc = AbrirTemplate(app, template);
            var nomes = doc.GetConfigurationNames() as string[];
            if (nomes == null || nomes.Length == 0)
                throw new InvalidOperationException("O SolidWorks não identificou as configurações do template.");
            return nomes;
        }
        finally
        {
            if (doc != null)
                app.CloseDoc(doc.GetTitle());
        }
    }

    public static string[] Inventariar(string template)
    {
        var app = (ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
        var doc = AbrirTemplate(app, template);
        try
        {
            return EquacoesModeloCAD.VariaveisUsadas(doc);
        }
        finally
        {
            app.CloseDoc(doc.GetTitle());
        }
    }

    public static void Gerar(string template, string equacoes, string peca, string modelo,
        Dictionary<string, Dictionary<string, string>> propriedades)
    {
        var app = (ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
        var entradas = LerEquacoes(equacoes);
        string[] variaveis = null;
        // A troca de configurações durante o inventário invalida a gravação
        // deste template no mesmo documento, mesmo após reconstrução.
        if (modelo.StartsWith("transposicao_", StringComparison.Ordinal))
            variaveis = Inventariar(template);
        IModelDoc2 doc = null;

        try
        {
            doc = AbrirTemplate(app, template);

            EquacoesModeloCAD.ValidarVariaveis(variaveis ?? EquacoesModeloCAD.VariaveisUsadas(doc), entradas);
            EquacoesModeloCAD.Preparar(doc, equacoes, entradas);
            EquacoesModeloCAD.PercorrerConfiguracoes(doc, gestor =>
                EquacoesModeloCAD.Conferir(gestor, equacoes, entradas));

            int erroAtivacao = 0;
            app.ActivateDoc3(doc.GetTitle(), false, (int)swRebuildOnActivation_e.swDontRebuildActiveDoc, ref erroAtivacao);
            if (!doc.ForceRebuild3(false))
                throw new InvalidOperationException("A reconstrução falhou. Revise as medidas e as equações do template.");

            PropriedadesCAD.Aplicar(doc, propriedades);

            int erros = 0, avisos = 0;
            if (!doc.Extension.SaveAs3(peca, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref erros, ref avisos) || erros != 0)
                throw new InvalidOperationException("O SolidWorks não salvou a peça (código " + erros + ").");

            app.CloseDoc(doc.GetTitle());
            doc = null;
            doc = app.OpenDoc6(peca, (int)swDocumentTypes_e.swDocPART,
                (int)(swOpenDocOptions_e.swOpenDocOptions_Silent | swOpenDocOptions_e.swOpenDocOptions_ReadOnly),
                "", ref erros, ref avisos);
            if (doc == null || erros != 0)
                throw new InvalidOperationException("Não foi possível reabrir a peça para verificar o vínculo.");
            EquacoesModeloCAD.PercorrerConfiguracoes(doc, gestor =>
                EquacoesModeloCAD.Conferir(gestor, equacoes, entradas));
            PropriedadesCAD.Conferir(doc, propriedades);
        }
        finally
        {
            if (doc != null)
                app.CloseDoc(doc.GetTitle());
        }
    }

    private static IModelDoc2 AbrirTemplate(ISldWorks app, string template)
    {
        var doc = (IModelDoc2)app.NewDocument(template, 0, 0, 0);
        if (doc == null)
            throw new InvalidOperationException("O SolidWorks não abriu o template.");
        return doc;
    }

    private static Dictionary<string, string> LerEquacoes(string arquivo)
    {
        var equacoes = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (string linha in File.ReadLines(arquivo))
        {
            int sinal = linha.IndexOf('=');
            if (sinal > 0)
                equacoes.Add(linha.Substring(0, sinal).Trim().Trim('"'), linha);
        }
        return equacoes;
    }
}
