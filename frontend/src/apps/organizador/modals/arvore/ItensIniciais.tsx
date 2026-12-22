import { useId } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import type { ArvoreModalOpcoes, CascataItem } from './types'

const BOTAO_ADICIONAR = 'inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700 hover:bg-blue-100'

export function proximoCodigoLocal(linhas: { codigo: string }[], digitos: number) {
  const maior = linhas.reduce((valor, linha) => {
    const codigo = linha.codigo.trim()
    return /^\d+$/.test(codigo) ? Math.max(valor, Number(codigo)) : valor
  }, 0)
  return String(maior + 1).padStart(digitos, '0')
}

interface Props {
  itens: CascataItem[]
  onChange: (itens: CascataItem[]) => void
  opcoes: ArvoreModalOpcoes
  digitos?: 2 | 3
}

export function ItensIniciais({ itens, onChange, opcoes, digitos = 2 }: Props) {
  function adicionar() {
    const uid = itens.reduce((maior, item) => Math.max(maior, item.uid), 0) + 1
    onChange([...itens, { uid, codigo: proximoCodigoLocal(itens, digitos), nome: '', tipos_doc: [], docs_config: {} }])
  }

  function atualizar(uid: number, alteracoes: Partial<CascataItem>) {
    onChange(itens.map((item) => item.uid === uid ? { ...item, ...alteracoes } : item))
  }

  return (
    <section className="space-y-2 border-t border-slate-200 pt-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-xs font-bold text-slate-700">Itens iniciais (opcional)</h3>
        <button type="button" onClick={adicionar} className={BOTAO_ADICIONAR}>
          <Plus className="h-3 w-3" aria-hidden="true" /> Adicionar Item
        </button>
      </div>
      <div className="space-y-3">
        {itens.map((item) => (
          <div key={item.uid} className="space-y-3 rounded-xl border border-blue-100 bg-white p-3">
            <CamposLinhaInicial
              linha={item}
              rotuloCodigo={digitos === 3 ? 'Nº do Item (TTT)' : 'Nº do Item (TT)'}
              rotuloNome="Nome do Item"
              onAlterar={(alteracoes) => atualizar(item.uid, alteracoes)}
              onRemover={() => onChange(itens.filter((linha) => linha.uid !== item.uid))}
              rotuloRemover="Remover Item"
            />
            <DocumentosDoItem item={item} opcoes={opcoes} onAlterar={(alteracoes) => atualizar(item.uid, alteracoes)} />
          </div>
        ))}
      </div>
    </section>
  )
}

export function CamposLinhaInicial({ linha, rotuloCodigo, rotuloNome, rotuloRemover, onAlterar, onRemover }: {
  linha: { codigo: string; nome: string }
  rotuloCodigo: string
  rotuloNome: string
  rotuloRemover: string
  onAlterar: (alteracoes: Partial<{ codigo: string; nome: string }>) => void
  onRemover: () => void
}) {
  return (
    <div className="flex flex-wrap items-end gap-2">
      <label className="w-28 text-xs font-semibold text-slate-700">
        {rotuloCodigo} *
        <input required maxLength={10} value={linha.codigo} onChange={(e) => onAlterar({ codigo: e.target.value })}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs" />
      </label>
      <label className="min-w-32 flex-1 text-xs font-semibold text-slate-700">
        {rotuloNome}
        <input maxLength={150} value={linha.nome} onChange={(e) => onAlterar({ nome: e.target.value })}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-normal" />
      </label>
      <button type="button" onClick={onRemover} aria-label={rotuloRemover}
        className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50">
        <Trash2 className="h-4 w-4" aria-hidden="true" />
      </button>
    </div>
  )
}

function DocumentosDoItem({ item, opcoes, onAlterar }: {
  item: CascataItem
  opcoes: ArvoreModalOpcoes
  onAlterar: (alteracoes: Partial<CascataItem>) => void
}) {
  const labelId = useId()
  function alternarDocumento(tipo: string) {
    const cfg = { ...item.docs_config }
    if (item.tipos_doc.includes(tipo)) {
      delete cfg[tipo]
      onAlterar({ tipos_doc: item.tipos_doc.filter((codigo) => codigo !== tipo), docs_config: cfg })
    } else {
      cfg[tipo] = { disciplina: 'MEC', responsavel: '' }
      onAlterar({ tipos_doc: [...item.tipos_doc, tipo], docs_config: cfg })
    }
  }

  return (
    <div className="space-y-2" role="group" aria-labelledby={labelId}>
      <h4 id={labelId} className="text-xs font-semibold text-slate-600">Documentos do item</h4>
      <div className="flex flex-wrap gap-1.5">
        {opcoes.tipos_documento.map(({ codigo, nome }) => (
          <button key={codigo} type="button" aria-pressed={item.tipos_doc.includes(codigo)} title={nome}
            onClick={() => alternarDocumento(codigo)}
            className="rounded-full border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-700 hover:border-blue-400 aria-pressed:border-blue-600 aria-pressed:bg-blue-600 aria-pressed:text-white">
            {codigo}
          </button>
        ))}
      </div>
      {item.tipos_doc.map((codigo) => {
        const cfg = item.docs_config[codigo]
        return (
          <div key={codigo} className="grid items-center gap-2 rounded-lg bg-slate-50 p-2 sm:grid-cols-[1fr_1fr_1fr]">
            <span className="text-xs font-semibold text-slate-700">
              {codigo} · {opcoes.tipos_documento.find((tipo) => tipo.codigo === codigo)?.nome}
            </span>
            <select aria-label={'Disciplina de ' + codigo} value={cfg.disciplina}
              onChange={(e) => onAlterar({ docs_config: { ...item.docs_config, [codigo]: { ...cfg, disciplina: e.target.value } } })}
              className="min-w-0 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs">
              {opcoes.disciplinas.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
            </select>
            <select aria-label={'Responsável de ' + codigo} value={cfg.responsavel}
              onChange={(e) => onAlterar({ docs_config: { ...item.docs_config, [codigo]: { ...cfg, responsavel: e.target.value } } })}
              className="min-w-0 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs">
              <option value="">Sem responsável</option>
              {opcoes.responsaveis.map((nome) => <option key={nome} value={nome}>{nome}</option>)}
            </select>
          </div>
        )
      })}
    </div>
  )
}
