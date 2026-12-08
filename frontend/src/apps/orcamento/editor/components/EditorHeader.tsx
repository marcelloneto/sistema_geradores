import { AlertTriangle, ArrowLeft, Loader2, Save } from "lucide-react";

interface EditorHeaderProps {
  modo: "novo" | "editar";
  codigo: string;
  listaUrl: string;
  salvando: boolean;
  erroSalvar: string;
  onSalvar: () => void;
}

export function EditorHeader({
  modo,
  codigo,
  listaUrl,
  salvando,
  erroSalvar,
  onSalvar,
}: EditorHeaderProps) {
  return (
    <>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <a
            href={listaUrl}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            <ArrowLeft className="h-4 w-4" />
            Voltar
          </a>
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl font-bold text-slate-900">
                {modo === "novo" ? "Novo Orçamento Modular" : "Editar Orçamento"}
              </h1>
              <span className="rounded-full bg-blue-50 px-3 py-0.5 text-xs font-bold text-blue-700">
                {codigo}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Selecione setores e itens do escopo para preencher somente o necessário.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onSalvar}
            disabled={salvando}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-60"
          >
            {salvando ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Salvar Orçamento
          </button>
        </div>
      </div>

      {erroSalvar && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{erroSalvar}</span>
        </div>
      )}
    </>
  );
}
