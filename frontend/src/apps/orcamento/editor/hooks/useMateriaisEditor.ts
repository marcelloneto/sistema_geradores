import { useCallback, useEffect, useRef, useState } from "react";
import type { OpcaoMaterial } from "../../editorTypes";
import { buscarMateriaisEditorApi } from "../services/orcamentoEditorApi";

interface UseMateriaisEditorParams {
  urlMateriais: string;
  materiaisIniciais: Record<string, OpcaoMaterial[]>;
  listasNecessarias: string[];
  ativo: boolean;
}

export function useMateriaisEditor({
  urlMateriais,
  materiaisIniciais,
  listasNecessarias,
  ativo,
}: UseMateriaisEditorParams) {
  const [materiaisCache, setMateriaisCache] = useState<Record<string, OpcaoMaterial[]>>(
    () => materiaisIniciais || {}
  );
  const [carregandoMateriais, setCarregandoMateriais] = useState<boolean>(false);
  const [erroMateriais, setErroMateriais] = useState<string>("");

  const carregadosRef = useRef<Set<string>>(new Set(Object.keys(materiaisIniciais || {})));
  const abortControllerRef = useRef<AbortController | null>(null);

  const carregarMateriaisFaltantes = useCallback(async () => {
    const faltantes = listasNecessarias.filter((chave) => !carregadosRef.current.has(chave));
    if (faltantes.length === 0) {
      setErroMateriais("");
      return;
    }

    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setCarregandoMateriais(true);
    setErroMateriais("");

    const res = await buscarMateriaisEditorApi(urlMateriais, faltantes, controller.signal);
    if (controller.signal.aborted) return;

    if (res.ok) {
      for (const chave of faltantes) {
        carregadosRef.current.add(chave);
      }
      setMateriaisCache((prev) => ({ ...prev, ...res.materiais }));
      setCarregandoMateriais(false);
    } else if (!res.abortado) {
      setErroMateriais(res.erro);
      setCarregandoMateriais(false);
    }
  }, [urlMateriais, listasNecessarias]);

  useEffect(() => {
    if (!ativo) return;
    void carregarMateriaisFaltantes();
  }, [ativo, carregarMateriaisFaltantes]);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  return {
    materiaisCache,
    carregandoMateriais,
    erroMateriais,
    recarregarMateriais: carregarMateriaisFaltantes,
  };
}
