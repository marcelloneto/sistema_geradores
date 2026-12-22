import { useEffect, useRef, useState } from 'react'
import { ChevronDown, Plus } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/arvore/types'
import type { ConjuntoNode, OrganizadorDetalheInitialData } from '../../types'

interface Props {
  os: OrganizadorDetalheInitialData['os']
  urls: OrganizadorDetalheInitialData['urls']
  conjuntos: ConjuntoNode[]
  onAbrir: (spec: ArvoreModalSpec) => void
}

export function MenuNovoRegistro({ os, urls, conjuntos, onAbrir }: Props) {
  const [aberto, setAberto] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const gatilho = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!aberto) return
    function fecharFora(event: PointerEvent) {
      if (event.target instanceof Node && !ref.current?.contains(event.target)) setAberto(false)
    }
    function fecharComEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape') return
      setAberto(false)
      gatilho.current?.focus()
    }
    document.addEventListener('pointerdown', fecharFora)
    document.addEventListener('keydown', fecharComEscape)
    return () => {
      document.removeEventListener('pointerdown', fecharFora)
      document.removeEventListener('keydown', fecharComEscape)
    }
  }, [aberto])

  const ehModelo2 = os.modelo_codigo === 'modelo_2'
  const subs = conjuntos.flatMap((conjunto) => conjunto.subconjuntos)
  const temPaiItem = ehModelo2 ? conjuntos.length > 0 : subs.some((sub) => sub.acronimo_uu !== '000')
  const opcoes: { label: string; spec: ArvoreModalSpec; aviso?: string }[] = [{
    label: ehModelo2 ? 'Componente (VVV)' : 'Conjunto (VV)',
    spec: {
      kind: 'conjunto', mode: 'create', url: urls.novo_conjunto,
      title: ehModelo2 ? 'Novo Componente' : 'Novo Conjunto',
      osId: os.id, ehModelo2, numeroDoc: os.numero_doc || 'YYYY',
      nomeOs: os.titulo_documentos || os.nome_os || os.descricao || 'OS', modeloDisplay: os.modelo_codigo_display || '',
    },
  }]
  if (!ehModelo2) {
    opcoes.push({
      label: 'Subconjunto (UU)',
      spec: { kind: 'subconjunto', mode: 'create', url: urls.novo_subconjunto, title: 'Novo Subconjunto' },
      aviso: conjuntos.length ? undefined : 'Cadastre um conjunto primeiro.',
    })
  }
  opcoes.push(
    {
      label: ehModelo2 ? 'Item (TTT)' : 'Item (TT)',
      spec: { kind: 'item', mode: 'create', url: urls.novo_item, title: 'Novo Item', ehModelo2 },
      aviso: temPaiItem ? undefined : ehModelo2 ? 'Cadastre um componente primeiro.' : 'Cadastre um subconjunto primeiro.',
    },
    {
      label: 'Documento',
      spec: { kind: 'documento', mode: 'create', url: urls.novo_documento, title: 'Novo Documento', ehModelo2 },
      aviso: subs.some((sub) => sub.itens.length > 0) ? undefined : 'Cadastre um item primeiro.',
    },
  )

  return (
    <div ref={ref} className="relative">
      <button
        ref={gatilho}
        type="button"
        aria-expanded={aberto}
        onClick={() => setAberto((atual) => !atual)}
        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs hover:bg-emerald-500"
      >
        <Plus className="h-3.5 w-3.5" aria-hidden="true" />
        Novo
        <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
      {aberto && (
        <div className="absolute left-0 z-20 mt-2 w-52 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg sm:left-auto sm:right-0">
          {opcoes.map(({ label, spec, aviso }) => (
            <button
              key={spec.kind}
              type="button"
              disabled={Boolean(aviso)}
              onClick={() => {
                setAberto(false)
                onAbrir(spec)
              }}
              className="block w-full rounded-lg px-3 py-2 text-left text-xs font-semibold text-slate-700 enabled:hover:bg-slate-100 disabled:text-slate-500"
            >
              {label}
              {aviso && <span className="mt-0.5 block text-[11px] font-normal">{aviso}</span>}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
