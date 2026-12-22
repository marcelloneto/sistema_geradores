import type { ArvoreModalSpec, CaminhoVinculo, OpcoesVinculo } from './types'

type TipoVinculo = Exclude<ArvoreModalSpec['kind'], 'conjunto'>

export function subconjuntosDoConjunto(opcoes: OpcoesVinculo, conjunto: string) {
  return opcoes.subconjuntos.filter((sub) => String(sub.conjunto_id) === conjunto)
}

export function itensDoRamo(opcoes: OpcoesVinculo, caminho: CaminhoVinculo, ehModelo2: boolean) {
  return opcoes.itens.filter((item) =>
    ehModelo2 ? String(item.conjunto_id) === caminho.conjunto : String(item.subconjunto_id) === caminho.subconjunto,
  )
}

interface Props {
  tipo: TipoVinculo
  ehModelo2: boolean
  caminho: CaminhoVinculo
  opcoes: OpcoesVinculo
  onAlterar: (nivel: keyof CaminhoVinculo, id: string) => void
}

export function SeletoresHierarquia({ tipo, ehModelo2, caminho, opcoes, onAlterar }: Props) {
  const subs = subconjuntosDoConjunto(opcoes, caminho.conjunto)
  const itens = itensDoRamo(opcoes, caminho, ehModelo2)
  const mostrarSubs = tipo !== 'subconjunto' && !ehModelo2
  const mostrarItens = tipo === 'documento'

  const labelConjunto = ehModelo2 ? 'Componente' : 'Conjunto'
  const conjuntos = opcoes.conjuntos.map((opcao) => ({
    ...opcao,
    label: mostrarSubs && !opcoes.subconjuntos.some((sub) => sub.conjunto_id === opcao.id)
      ? opcao.label + ' (sem subconjuntos)'
      : opcao.label,
  }))

  return (
    <fieldset className="space-y-2 rounded-xl border border-slate-200 p-3">
      <legend className="px-1 text-xs font-bold text-slate-700">Vínculo na estrutura</legend>
      <div className="grid gap-3 sm:grid-cols-[repeat(auto-fit,minmax(9rem,1fr))]">
        <Seletor nivel="conjunto" label={labelConjunto} valor={caminho.conjunto} opcoes={conjuntos} onAlterar={onAlterar} />
        {mostrarSubs && (
          <Seletor nivel="subconjunto" label="Subconjunto" valor={caminho.subconjunto} opcoes={subs} onAlterar={onAlterar} />
        )}
        {mostrarItens && (
          <Seletor nivel="item" label="Item" valor={caminho.item} opcoes={itens} onAlterar={onAlterar} />
        )}
      </div>
      {mostrarSubs && caminho.conjunto && !subs.length && (
        <p role="status" className="text-xs text-amber-800">Cadastre um subconjunto neste conjunto ou selecione outro conjunto.</p>
      )}
      {mostrarItens && (ehModelo2 ? caminho.conjunto : caminho.subconjunto) && !itens.length && (
        <p role="status" className="text-xs text-amber-800">
          {ehModelo2 ? 'Cadastre um item neste componente ou selecione outro componente.' : 'Cadastre um item neste subconjunto ou selecione outro subconjunto.'}
        </p>
      )}
    </fieldset>
  )
}

function Seletor({ nivel, label, valor, opcoes, onAlterar }: {
  nivel: keyof CaminhoVinculo
  label: string
  valor: string
  opcoes: { id: number; label: string }[]
  onAlterar: Props['onAlterar']
}) {
  return (
    <label className="min-w-0 text-xs font-semibold text-slate-700">
      {label} *
      <select
        required
        value={valor}
        disabled={!opcoes.length}
        onChange={(event) => onAlterar(nivel, event.target.value)}
        className="mt-1 w-full min-w-0 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-normal disabled:opacity-60"
      >
        <option value="">{opcoes.length ? 'Selecione…' : 'Sem opções'}</option>
        {opcoes.map((opcao) => <option key={opcao.id} value={String(opcao.id)}>{opcao.label}</option>)}
      </select>
    </label>
  )
}
