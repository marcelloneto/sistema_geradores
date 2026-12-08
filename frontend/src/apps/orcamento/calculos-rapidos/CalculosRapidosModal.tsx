import React, { Suspense, lazy, useEffect, useState } from "react";
import type { AbaCalculoRapido } from "./tipos";
import { useCalculoCondutor } from "./condutor/useCalculoCondutor";
import { useCalculoFitas } from "./fitas/useCalculoFitas";
import { useCalculoQuimicos } from "./quimicos/useCalculoQuimicos";

const CondutorModule = lazy(() => import("./condutor/CondutorModule"));
const FitasModule = lazy(() => import("./fitas/FitasModule"));
const QuimicosModule = lazy(() => import("./quimicos/QuimicosModule"));
const ResumoGeralModule = lazy(() => import("./resumo/ResumoGeralModule"));

export interface CalculosRapidosModalProps {
  isOpen: boolean;
  onClose: () => void;
  endpointUrl: string;
}

const CarregandoAba: React.FC = () => (
  <div className="flex items-center justify-center py-10 text-xs text-gray-500">
    Carregando módulo...
  </div>
);

export const CalculosRapidosModal: React.FC<CalculosRapidosModalProps> = ({
  isOpen,
  onClose,
  endpointUrl,
}) => {
  const [aba, setAba] = useState<AbaCalculoRapido>("condutor");

  // Estados mantidos no shell para preservar os dados ao alternar abas e ao fechar/reabrir o modal
  const condutor = useCalculoCondutor(endpointUrl);
  const fitas = useCalculoFitas();
  const quimicos = useCalculoQuimicos();

  // Fechar ao pressionar Esc
  useEffect(() => {
    if (!isOpen) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleLimpar = () => {
    if (aba === "fitas") {
      fitas.limparFitas();
      return;
    }
    if (aba === "quimicos") {
      quimicos.limparQuimicos();
      return;
    }
    condutor.limpar();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="titulo-modal-calculo-condutor"
      onClick={onClose}
    >
      <div
        className="flex max-h-[92vh] w-full max-w-5xl flex-col rounded-lg border border-gray-200 bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho */}
        <div className="flex items-center justify-between border-b border-gray-200 px-5 py-3.5">
          <div>
            <h2
              id="titulo-modal-calculo-condutor"
              className="text-base font-semibold text-gray-900"
            >
              Cálculo Rápido — Condutor, Fitas e Tintas/Resinas/Vernizes
            </h2>
            <p className="text-xs text-gray-500">
              Cálculo preliminar em sessão (nada é salvo no banco de dados).
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded px-2 py-1 text-sm font-medium text-gray-500 hover:bg-gray-100 hover:text-gray-800"
            aria-label="Fechar modal"
          >
            ✕
          </button>
        </div>

        {/* Abas da sessão do modal */}
        <div className="flex flex-wrap items-center gap-2 border-b border-gray-200 bg-gray-50 px-5 py-2">
          <button
            type="button"
            onClick={() => setAba("condutor")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              aba === "condutor"
                ? "bg-blue-600 text-white shadow-xs"
                : "border border-gray-200 bg-white text-gray-600 hover:bg-gray-100"
            }`}
          >
            Condutor ({condutor.resumoLocal.instanciasValidas}/{condutor.instancias.length})
          </button>
          <button
            type="button"
            onClick={() => setAba("fitas")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              aba === "fitas"
                ? "bg-indigo-600 text-white shadow-xs"
                : "border border-gray-200 bg-white text-gray-600 hover:bg-gray-100"
            }`}
          >
            Fitas ({fitas.resumoFitas.validas}/{fitas.instanciasFita.length})
          </button>
          <button
            type="button"
            onClick={() => setAba("quimicos")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              aba === "quimicos"
                ? "bg-amber-600 text-white shadow-xs"
                : "border border-gray-200 bg-white text-gray-600 hover:bg-gray-100"
            }`}
          >
            Tinta / Resina / Verniz ({quimicos.resumoQuimicos.validas}/
            {quimicos.instanciasQuimico.length})
          </button>
          <button
            type="button"
            onClick={() => setAba("resumo")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              aba === "resumo"
                ? "bg-emerald-600 text-white shadow-xs"
                : "border border-gray-200 bg-white text-gray-600 hover:bg-gray-100"
            }`}
          >
            Resumo Geral
          </button>
        </div>

        {/* Corpo */}
        <div className="flex-1 overflow-y-auto px-5 py-4">
          <Suspense fallback={<CarregandoAba />}>
            {aba === "condutor" && (
              <CondutorModule
                densidadeGlobal={condutor.densidadeGlobal}
                onChangeDensidadeGlobal={condutor.setDensidadeGlobal}
                instancias={condutor.instancias}
                resumoLocal={condutor.resumoLocal}
                resultado={condutor.resultado}
                erro={condutor.erro}
                onAdicionarInstancia={condutor.adicionarInstancia}
                onRemoverInstancia={condutor.removerInstancia}
                onAtualizarCampo={condutor.atualizarCampo}
                onCalcular={condutor.calcular}
              />
            )}

            {aba === "fitas" && (
              <FitasModule
                margemFitasPct={fitas.margemFitasPct}
                onChangeMargemFitasPct={fitas.setMargemFitasPct}
                roloPadraoM={fitas.roloPadraoM}
                onChangeRoloPadraoM={fitas.setRoloPadraoM}
                instanciasFita={fitas.instanciasFita}
                resumoFitas={fitas.resumoFitas}
                onAdicionarInstanciaFita={fitas.adicionarInstanciaFita}
                onRemoverInstanciaFita={fitas.removerInstanciaFita}
                onAtualizarCampoFita={fitas.atualizarCampoFita}
              />
            )}

            {aba === "quimicos" && (
              <QuimicosModule
                margemQuimicosPct={quimicos.margemQuimicosPct}
                onChangeMargemQuimicosPct={quimicos.setMargemQuimicosPct}
                embalagemPadraoKg={quimicos.embalagemPadraoKg}
                onChangeEmbalagemPadraoKg={quimicos.setEmbalagemPadraoKg}
                instanciasQuimico={quimicos.instanciasQuimico}
                resumoQuimicos={quimicos.resumoQuimicos}
                onAdicionarInstanciaQuimico={quimicos.adicionarInstanciaQuimico}
                onRemoverInstanciaQuimico={quimicos.removerInstanciaQuimico}
                onAtualizarCampoQuimico={quimicos.atualizarCampoQuimico}
              />
            )}

            {aba === "resumo" && (
              <ResumoGeralModule
                resumoLocalCondutor={condutor.resumoLocal}
                resultadoCondutor={condutor.resultado}
                resumoFitas={fitas.resumoFitas}
                resumoQuimicos={quimicos.resumoQuimicos}
                onIrParaAba={setAba}
              />
            )}
          </Suspense>
        </div>

        {/* Rodapé */}
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-b-lg border-t border-gray-200 bg-gray-50 px-5 py-3">
          <button
            type="button"
            onClick={handleLimpar}
            className="rounded border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-100"
          >
            {aba === "fitas"
              ? "Limpar Fitas"
              : aba === "quimicos"
                ? "Limpar Químicos"
                : "Limpar"}
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-100"
            >
              Fechar
            </button>

            {aba === "condutor" && (
              <button
                type="button"
                disabled={condutor.carregando}
                onClick={() => void condutor.calcular()}
                className="rounded bg-blue-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {condutor.carregando ? "Calculando..." : "Calcular Condutor"}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
