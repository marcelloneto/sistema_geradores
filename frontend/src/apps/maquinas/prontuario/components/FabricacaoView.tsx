import { useMemo, useState } from 'react'
import { SecoesProntuarioView } from './SecoesProntuarioView'
import type { FabricacaoPositionData, ProntuarioSection, ProntuarioTab } from '../types'

interface Props {
  activeTab: ProntuarioTab
  posicao: FabricacaoPositionData['posicao']
  onPosicaoChange: (posicao: FabricacaoPositionData['posicao']) => void
  onAlternarBarrasIguais: (tabId: string, toggleField: string, novoValor: boolean) => void
  onEditarSecao: (tabId: string, section: ProntuarioSection) => void
  onCopiarMateriais: (etapa: string, ativo: boolean) => Promise<void>
}

function camposEditaveis(section: ProntuarioSection) {
  const copia = section.copia_materiais_topo
  if (!copia?.ativa) return section.fields
  return section.fields.filter((field) => !copia.campos.includes(field.name))
}

export function FabricacaoView({
  activeTab, posicao, onPosicaoChange, onAlternarBarrasIguais, onEditarSecao, onCopiarMateriais,
}: Props) {
  const [salvandoCopia, setSalvandoCopia] = useState(false)
  const [subAba, setSubAba] = useState<'fabricacao' | 'ferramentas'>('fabricacao')
  const posicoes = activeTab.fabricacao_positions || []
  const selecionada = useMemo(() => posicoes.find((item) => item.posicao === posicao) || posicoes[0], [posicoes, posicao])
  const secoes = subAba === 'fabricacao' ? selecionada?.sections || [] : activeTab.ferramentas_sections || []
  const tabVisual = { ...activeTab, sections: secoes }
  const labelFabricacao = 'Fabrica\u00e7\u00e3o'
  const labelFerramentas = 'Ferramentas'

  return (
    <div className="space-y-5">
      {posicoes.length > 1 && (
        <div className="flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-2">
          {posicoes.map((item) => (
            <button key={item.posicao} type="button" onClick={() => onPosicaoChange(item.posicao)}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold ${posicao === item.posicao ? 'bg-emerald-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>
              {item.title}
            </button>
          ))}
        </div>
      )}
      <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1">
        {(['fabricacao', 'ferramentas'] as const).map((item) => (
          <button key={item} type="button" onClick={() => setSubAba(item)}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${subAba === item ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>
            {item === 'fabricacao' ? labelFabricacao : labelFerramentas}
          </button>
        ))}
      </div>
      <SecoesProntuarioView
        activeTab={tabVisual}
        onAlternarBarrasIguais={onAlternarBarrasIguais}
        podeEditarSecao={(section) => !section.copia_materiais_topo ||
          (!salvandoCopia && camposEditaveis(section).length > 0)}
        onEditarSecao={(tabId, section) =>
          onEditarSecao(tabId, {
            ...section,
            campo_iso_principal_ref:
              section.id === 'isolacao_barras'
                ? section.fields.find((f) => f.name === 'isolacao_principal') || null
                : undefined,
            fields: camposEditaveis(section),
          })
        }
        renderAcaoSecao={(section) => section.copia_materiais_topo && (
          <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={section.copia_materiais_topo.ativa}
              disabled={salvandoCopia}
              aria-label={`Copiar materiais do Topo em ${section.title}`}
              onChange={async (event) => {
                const ativo = event.target.checked
                setSalvandoCopia(true)
                try {
                  await onCopiarMateriais(section.id, ativo)
                } finally {
                  setSalvandoCopia(false)
                }
              }}
              className="h-3.5 w-3.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
            />
            <span>Copiar materiais do Topo</span>
          </label>
        )}
      />
    </div>
  )
}
