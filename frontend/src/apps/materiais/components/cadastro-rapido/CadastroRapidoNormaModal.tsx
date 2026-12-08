import { useEffect, useState, type RefObject } from 'react'
import { Plus, X } from 'lucide-react'
import type { ToastMessage } from '../../hooks/catalogo/useMateriaisCatalogo'
import { adicionarNovaNormaCriada, lerConfigMecanica } from '../../mecanicaDrawer'

interface CadastroRapidoNormaModalProps {
  aberto: boolean
  onFechar: () => void
  drawerContentRef: RefObject<HTMLDivElement | null>
  csrfToken: string
  onNotificar: (msg: ToastMessage) => void
}

export function CadastroRapidoNormaModal({
  aberto,
  onFechar,
  drawerContentRef,
  csrfToken,
  onNotificar,
}: CadastroRapidoNormaModalProps) {
  const [normaCodigo, setNormaCodigo] = useState('')
  const [normaOrgao, setNormaOrgao] = useState('DIN')
  const [normaDescricao, setNormaDescricao] = useState('')
  const [normaErro, setNormaErro] = useState<string | null>(null)
  const [salvandoNorma, setSalvandoNorma] = useState(false)

  useEffect(() => {
    if (!aberto) return
    setNormaCodigo('')
    setNormaOrgao('DIN')
    setNormaDescricao('')
    setNormaErro(null)
  }, [aberto])

  if (!aberto) return null

  async function salvarNovaNormaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_norma || '/materiais/api/normas/criar/'

    setSalvandoNorma(true)
    setNormaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          codigo: normaCodigo,
          orgao: normaOrgao,
          categoria_lm: 'fixador',
          descricao: normaDescricao,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setNormaErro(data.error || 'Não foi possível cadastrar a norma.')
        return
      }

      if (container && data.norma) {
        adicionarNovaNormaCriada(container, data.norma)
      }
      onFechar()
      onNotificar({ type: 'success', text: `Norma '${data.norma.codigo}' cadastrada e selecionada.` })
    } catch {
      setNormaErro('Erro de comunicação ao cadastrar a norma.')
    } finally {
      setSalvandoNorma(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!salvandoNorma) onFechar()
      }}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <h2 className="flex items-center gap-2 text-sm font-bold">
            <Plus className="h-4 w-4 text-rose-400" />
            Cadastrar Nova Norma Técnica
          </h2>
          <button
            type="button"
            disabled={salvandoNorma}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="space-y-3 px-5 py-4">
          {normaErro && (
            <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
              {normaErro}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Código da Norma <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={normaCodigo}
                onChange={(e) => setNormaCodigo(e.target.value)}
                placeholder="Ex.: ISO 4017"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Órgão</label>
              <select
                value={normaOrgao}
                onChange={(e) => setNormaOrgao(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
              >
                <option value="DIN">DIN</option>
                <option value="ISO">ISO</option>
                <option value="ABNT">ABNT / NBR</option>
                <option value="ASTM">ASTM</option>
                <option value="SAE">SAE / AISI</option>
                <option value="ANSI">ANSI / ASME</option>
                <option value="OUTRO">Outro</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Descrição (opcional)
            </label>
            <input
              type="text"
              value={normaDescricao}
              onChange={(e) => setNormaDescricao(e.target.value)}
              placeholder="Ex.: Parafuso Sextavado Rosca Total"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
            />
          </div>
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={salvandoNorma}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={salvandoNorma}
            onClick={salvarNovaNormaRapida}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            {salvandoNorma ? 'Salvando...' : 'Criar Norma'}
          </button>
        </div>
      </div>
    </div>
  )
}
