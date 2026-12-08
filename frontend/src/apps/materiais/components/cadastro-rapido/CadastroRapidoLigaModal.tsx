import { useEffect, useState, type RefObject } from 'react'
import { Plus, X } from 'lucide-react'
import type { ToastMessage } from '../../hooks/catalogo/useMateriaisCatalogo'
import { lerConfigMecanica, recalcularMassaMecanica } from '../../mecanicaDrawer'

interface CadastroRapidoLigaModalProps {
  aberto: boolean
  onFechar: () => void
  drawerContentRef: RefObject<HTMLDivElement | null>
  csrfToken: string
  onNotificar: (msg: ToastMessage) => void
}

export function CadastroRapidoLigaModal({
  aberto,
  onFechar,
  drawerContentRef,
  csrfToken,
  onNotificar,
}: CadastroRapidoLigaModalProps) {
  const [ligaCodigo, setLigaCodigo] = useState('')
  const [ligaNome, setLigaNome] = useState('')
  const [ligaSigla, setLigaSigla] = useState('')
  const [ligaDensidade, setLigaDensidade] = useState('7850.00')
  const [ligaAliases, setLigaAliases] = useState('')
  const [ligaErro, setLigaErro] = useState<string | null>(null)
  const [salvandoLiga, setSalvandoLiga] = useState(false)

  useEffect(() => {
    if (!aberto) return
    setLigaCodigo('')
    setLigaNome('')
    setLigaSigla('')
    setLigaDensidade('7850.00')
    setLigaAliases('')
    setLigaErro(null)
  }, [aberto])

  if (!aberto) return null

  async function salvarNovaLigaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_liga || '/materiais/api/ligas/criar/'

    setSalvandoLiga(true)
    setLigaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          codigo: ligaCodigo,
          nome: ligaNome,
          sigla_codigo: ligaSigla,
          densidade_kg_m3: ligaDensidade,
          aliases: ligaAliases,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setLigaErro(data.error || 'Não foi possível cadastrar a liga.')
        return
      }

      const nova = data.liga
      if (container && nova) {
        const selLiga = container.querySelector<HTMLSelectElement>('#id_liga_metalica')
        if (selLiga) {
          selLiga.add(new Option(nova.nome, nova.codigo, true, true))
          selLiga.value = nova.codigo
        }
        const scriptCfg = container.querySelector<HTMLScriptElement>('#mat-config-mecanica')
        if (scriptCfg && cfg) {
          cfg.densidades_ligas[nova.codigo] = Number(nova.densidade_kg_m3)
          scriptCfg.textContent = JSON.stringify(cfg)
        }
        const inpDens = container.querySelector<HTMLInputElement>('#id_densidade_kg_m3')
        if (inpDens) {
          inpDens.value = Number(nova.densidade_kg_m3).toFixed(2)
        }
        recalcularMassaMecanica(container)
      }

      onFechar()
      onNotificar({ type: 'success', text: `Liga '${nova.nome}' cadastrada e selecionada.` })
    } catch {
      setLigaErro('Erro de comunicação ao cadastrar a liga.')
    } finally {
      setSalvandoLiga(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!salvandoLiga) onFechar()
      }}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <h2 className="flex items-center gap-2 text-sm font-bold">
            <Plus className="h-4 w-4 text-rose-400" />
            Cadastrar Nova Liga Metálica
          </h2>
          <button
            type="button"
            disabled={salvandoLiga}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="space-y-3 px-5 py-4">
          {ligaErro && (
            <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
              {ligaErro}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Código da Liga <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={ligaCodigo}
                onChange={(e) => setLigaCodigo(e.target.value)}
                placeholder="Ex.: AISI 410"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Sigla no Código
              </label>
              <input
                type="text"
                value={ligaSigla}
                onChange={(e) => setLigaSigla(e.target.value)}
                placeholder="Ex.: 410"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Nome de Exibição
            </label>
            <input
              type="text"
              value={ligaNome}
              onChange={(e) => setLigaNome(e.target.value)}
              placeholder="Ex.: Aço Inox AISI 410"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Densidade (kg/m³) <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={ligaDensidade}
                onChange={(e) => setLigaDensidade(e.target.value)}
                placeholder="7850.00"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Sinônimos PDF (opcional)
              </label>
              <input
                type="text"
                value={ligaAliases}
                onChange={(e) => setLigaAliases(e.target.value)}
                placeholder="Ex.: 410,INOX 410"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
          </div>
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={salvandoLiga}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={salvandoLiga}
            onClick={salvarNovaLigaRapida}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            {salvandoLiga ? 'Salvando...' : 'Criar Liga'}
          </button>
        </div>
      </div>
    </div>
  )
}
