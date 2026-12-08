import React from "react";
import type { InstanciaCondutorInput, RespostaCalculoCondutor } from "../../types";
import type { ResumoLocalCondutor } from "../tipos";
import { CondutorForm } from "./CondutorForm";
import { CondutorResultado } from "./CondutorResultado";

export interface CondutorModuleProps {
  densidadeGlobal: string;
  onChangeDensidadeGlobal: (valor: string) => void;
  instancias: InstanciaCondutorInput[];
  resumoLocal: ResumoLocalCondutor;
  resultado: RespostaCalculoCondutor | null;
  erro: string | null;
  onAdicionarInstancia: () => void;
  onRemoverInstancia: (id: string) => void;
  onAtualizarCampo: (
    id: string,
    campo: keyof Omit<InstanciaCondutorInput, "id">,
    valor: string
  ) => void;
  onCalcular: (e?: React.FormEvent) => void;
}

export const CondutorModule: React.FC<CondutorModuleProps> = ({
  densidadeGlobal,
  onChangeDensidadeGlobal,
  instancias,
  resumoLocal,
  resultado,
  erro,
  onAdicionarInstancia,
  onRemoverInstancia,
  onAtualizarCampo,
  onCalcular,
}) => {
  return (
    <form onSubmit={onCalcular} className="space-y-4">
      <CondutorForm
        densidadeGlobal={densidadeGlobal}
        onChangeDensidadeGlobal={onChangeDensidadeGlobal}
        instancias={instancias}
        resumoLocal={resumoLocal}
        erro={erro}
        onAdicionarInstancia={onAdicionarInstancia}
        onRemoverInstancia={onRemoverInstancia}
        onAtualizarCampo={onAtualizarCampo}
      />
      {resultado && <CondutorResultado resultado={resultado} />}
    </form>
  );
};

export default CondutorModule;
