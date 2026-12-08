import { useEffect, useState, type RefObject } from 'react'
import { Plus, X } from 'lucide-react'
import type { ToastMessage } from '../../hooks/catalogo/useMateriaisCatalogo'
import type { AbrirOpcaoContext } from '../../hooks/drawer/usePainelMaterial'
import { adicionarNovaRoscaCriada, lerConfigMecanica } from '../../mecanicaDrawer'

interface CadastroRapidoOpcaoModalProps {
  contexto: AbrirOpcaoContext | null
  onFechar: () => void
  drawerContentRef: RefObject<HTMLDivElement | null>
  csrfToken: string
  onNotificar: (msg: ToastMessage) => void
}

export function CadastroRapidoOpcaoModal({
  contexto,
  onFechar,
  drawerContentRef,
  csrfToken,
  onNotificar,
}: CadastroRapidoOpcaoModalProps) {
  const [opcaoNome, setOpcaoNome] = useState('')
  const [opcaoErro, setOpcaoErro] = useState<string | null>(null)
  const [salvandoOpcao, setSalvandoOpcao] = useState(false)

  useEffect(() => {
    if (!contexto) return
    setOpcaoNome('')
    setOpcaoErro(null)
  }, [contexto])

  if (!contexto) return null

  async function salvarNovaOpcaoRapida() {
    if (!contexto) return
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_opcao_tecnica || '/materiais/api/opcoes-tecnicas/criar/'

    setSalvandoOpcao(true)
    setOpcaoErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          grupo: contexto.grupo,
          nome: opcaoNome,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setOpcaoErro(data.error || 'Não foi possível cadastrar a opção.')
        return
      }

      const nova = data.opcao
      if (container && nova) {
        if (contexto.sistemaRosca) {
          adicionarNovaRoscaCriada(container, contexto.sistemaRosca, nova.nome)
        } else if (contexto.selectId) {
          const sel = container.querySelector<HTMLSelectElement>(`#${contexto.selectId}`)
          if (sel) {
            sel.add(new Option(nova.nome, nova.codigo, true, true))
            sel.value = nova.codigo
          }
        }
      }
      onFechar()
      onNotificar({ type: 'success', text: `Opção '${nova.nome}' cadastrada e selecionada.` })
    } catch {
      setOpcaoErro('Erro de comunicação ao cadastrar a opção.')
    } finally {
      setSalvandoOpcao(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!salvandoOpcao) onFechar()
      }}
    >
      <div
        className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <h2 className="flex items-center gap-2 text-sm font-bold">
            <Plus className="h-4 w-4 text-rose-400" />
            {contexto.titulo || 'Cadastrar Nova Opção'}
          </h2>
          <button
            type="button"
            disabled={salvandoOpcao}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="space-y-3 px-5 py-4">
          {opcaoErro && (
            <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
              {opcaoErro}
            </div>
          )}
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Nome / Valor <span className="text-rose-600">*</span>
            </label>
            <input
              type="text"
              value={opcaoNome}
              onChange={(e) => setOpcaoNome(e.target.value)}
              placeholder={contexto.placeholder}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
            />
          </div>
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={salvandoOpcao}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={salvandoOpcao}
            onClick={salvarNovaOpcaoRapida}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            {salvandoOpcao ? 'Salvando...' : 'Cadastrar'}
          </button>
        </div>
      </div>
    </div>
  )
}
