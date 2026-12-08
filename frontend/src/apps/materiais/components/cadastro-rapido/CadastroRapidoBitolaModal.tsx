import { useEffect, useState, type RefObject } from 'react'
import { Plus, X } from 'lucide-react'
import type { ToastMessage } from '../../hooks/catalogo/useMateriaisCatalogo'
import type { AbrirBitolaContext } from '../../hooks/drawer/usePainelMaterial'
import { lerConfigMecanica, selecionarNovaBitolaCriada } from '../../mecanicaDrawer'

function sugerirRotuloBitola(
  tipo: string,
  tipoAbas: string,
  formato: string,
  vals: { esp: string; larg: string; abaB: string; alt: string; diam: string }
): string {
  const fmt = (s: string) => {
    const n = parseFloat(s.replace(',', '.'))
    if (!Number.isFinite(n) || n <= 0) return ''
    return Number(n.toFixed(3)).toString().replace('.', ',')
  }
  const e = fmt(vals.esp)
  const l = fmt(vals.larg)
  const ab = fmt(vals.abaB)
  const h = fmt(vals.alt)
  const d = fmt(vals.diam)

  if (tipo === 'chapa') return e ? `${e} mm` : ''
  if (tipo === 'barra_chata') return l && e ? `${l} × ${e} mm` : ''
  if (tipo === 'cantoneira') {
    if (tipoAbas === 'desiguais') return l && ab && e ? `${l} × ${ab} × ${e} mm` : ''
    return l && e ? `${l} × ${e} mm` : ''
  }
  if (tipo === 'tubo_perfil') {
    if (formato === 'barra_redonda') return d ? `Ø ${d} mm` : ''
    if (formato === 'tubo_redondo') return d && e ? `Ø ${d} × ${e} mm` : ''
    if (formato === 'barra_quadrada') return h ? `${h} × ${h} mm` : ''
    if (formato === 'tubo_quadrado') return h && e ? `${h} × ${h} × ${e} mm` : ''
    if (h && l && e) return `${h} × ${l} × ${e} mm`
    if (h && l) return `${h} × ${l} mm`
  }
  return ''
}

interface CadastroRapidoBitolaModalProps {
  contexto: AbrirBitolaContext | null
  onFechar: () => void
  drawerContentRef: RefObject<HTMLDivElement | null>
  csrfToken: string
  onNotificar: (msg: ToastMessage) => void
}

export function CadastroRapidoBitolaModal({
  contexto,
  onFechar,
  drawerContentRef,
  csrfToken,
  onNotificar,
}: CadastroRapidoBitolaModalProps) {
  const [bitolaRotulo, setBitolaRotulo] = useState('')
  const [bitolaRotuloEditado, setBitolaRotuloEditado] = useState(false)
  const [bitolaEspessura, setBitolaEspessura] = useState('')
  const [bitolaLargura, setBitolaLargura] = useState('')
  const [bitolaAbaB, setBitolaAbaB] = useState('')
  const [bitolaAltura, setBitolaAltura] = useState('')
  const [bitolaDiametro, setBitolaDiametro] = useState('')
  const [bitolaErro, setBitolaErro] = useState<string | null>(null)
  const [salvandoBitola, setSalvandoBitola] = useState(false)

  useEffect(() => {
    if (!contexto) return
    setBitolaRotulo('')
    setBitolaRotuloEditado(false)
    setBitolaEspessura('')
    setBitolaLargura('')
    setBitolaAbaB('')
    setBitolaAltura('')
    setBitolaDiametro('')
    setBitolaErro(null)
  }, [contexto])

  if (!contexto) return null

  const { tipo: bitolaTipo, tipoAbas: bitolaTipoAbas, formato: bitolaFormato } = contexto

  function atualizarDimBitolaModal(
    patch: Partial<{ esp: string; larg: string; abaB: string; alt: string; diam: string }>
  ) {
    const next = {
      esp: patch.esp ?? bitolaEspessura,
      larg: patch.larg ?? bitolaLargura,
      abaB: patch.abaB ?? bitolaAbaB,
      alt: patch.alt ?? bitolaAltura,
      diam: patch.diam ?? bitolaDiametro,
    }
    if (patch.esp !== undefined) setBitolaEspessura(patch.esp)
    if (patch.larg !== undefined) setBitolaLargura(patch.larg)
    if (patch.abaB !== undefined) setBitolaAbaB(patch.abaB)
    if (patch.alt !== undefined) setBitolaAltura(patch.alt)
    if (patch.diam !== undefined) setBitolaDiametro(patch.diam)
    if (!bitolaRotuloEditado) {
      setBitolaRotulo(sugerirRotuloBitola(bitolaTipo, bitolaTipoAbas, bitolaFormato, next))
    }
  }

  async function salvarNovaBitolaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_bitola || '/materiais/api/bitolas/criar/'

    setSalvandoBitola(true)
    setBitolaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tipo_material: bitolaTipo,
          tipo_abas: bitolaTipoAbas,
          formato: bitolaFormato,
          rotulo: bitolaRotulo,
          espessura_mm: bitolaEspessura,
          largura_mm: bitolaLargura,
          aba_b_mm: bitolaAbaB,
          altura_mm: bitolaAltura,
          diametro_externo_mm: bitolaDiametro,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setBitolaErro(data.error || 'Não foi possível cadastrar a bitola.')
        return
      }

      if (container && data.bitola) {
        selecionarNovaBitolaCriada(container, data.bitola)
      }
      onFechar()
      onNotificar({ type: 'success', text: `Bitola '${data.bitola.rotulo}' cadastrada e selecionada.` })
    } catch {
      setBitolaErro('Erro de comunicação ao cadastrar a bitola.')
    } finally {
      setSalvandoBitola(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!salvandoBitola) onFechar()
      }}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <h2 className="flex items-center gap-2 text-sm font-bold">
            <Plus className="h-4 w-4 text-rose-400" />
            Cadastrar Nova Bitola Comercial
          </h2>
          <button
            type="button"
            disabled={salvandoBitola}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="space-y-3 px-5 py-4">
          {bitolaErro && (
            <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
              {bitolaErro}
            </div>
          )}

          {bitolaTipo === 'chapa' && (
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Espessura (mm) <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={bitolaEspessura}
                onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                placeholder="Ex.: 6,35"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>
          )}

          {bitolaTipo === 'barra_chata' && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Largura (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={bitolaLargura}
                  onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                  placeholder="Ex.: 50,8"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Espessura (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={bitolaEspessura}
                  onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                  placeholder="Ex.: 6,35"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
            </div>
          )}

          {bitolaTipo === 'cantoneira' && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  {bitolaTipoAbas === 'desiguais' ? 'Aba A (mm)' : 'Aba (mm)'}{' '}
                  <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={bitolaLargura}
                  onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                  placeholder="Ex.: 63,5"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
              {bitolaTipoAbas === 'desiguais' && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Aba B (mm) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaAbaB}
                    onChange={(e) => atualizarDimBitolaModal({ abaB: e.target.value })}
                    placeholder="Ex.: 50,8"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Espessura (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={bitolaEspessura}
                  onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                  placeholder="Ex.: 6,35"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
            </div>
          )}

          {bitolaTipo === 'tubo_perfil' && (
            <div className="grid grid-cols-2 gap-3">
              {['tubo_redondo', 'barra_redonda'].includes(bitolaFormato) && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Diâmetro Externo (mm) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaDiametro}
                    onChange={(e) => atualizarDimBitolaModal({ diam: e.target.value })}
                    placeholder="Ex.: 50,8"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}
              {!['tubo_redondo', 'barra_redonda'].includes(bitolaFormato) && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    {['tubo_quadrado', 'barra_quadrada'].includes(bitolaFormato)
                      ? 'Lado (mm)'
                      : 'Altura (mm)'}{' '}
                    <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaAltura}
                    onChange={(e) => atualizarDimBitolaModal({ alt: e.target.value })}
                    placeholder="Ex.: 50"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}
              {['tubo_retangular', 'perfil_u', 'perfil_i', 'outro', ''].includes(bitolaFormato) && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Largura (mm) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaLargura}
                    onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                    placeholder="Ex.: 30"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}
              {!['barra_redonda', 'barra_quadrada'].includes(bitolaFormato) && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Espessura Parede (mm) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaEspessura}
                    onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                    placeholder="Ex.: 3,0"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Rótulo Comercial (exibição na lista)
            </label>
            <input
              type="text"
              value={bitolaRotulo}
              onChange={(e) => {
                setBitolaRotulo(e.target.value)
                setBitolaRotuloEditado(true)
              }}
              placeholder='Ex.: 2.1/2" × 1/4" ou 63,5 × 6,35 mm'
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
            />
            <p className="mt-1 text-[11px] text-slate-400">
              Preenchido automaticamente em mm; você pode personalizar com a bitola em polegadas se desejar.
            </p>
          </div>
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={salvandoBitola}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={salvandoBitola}
            onClick={salvarNovaBitolaRapida}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            {salvandoBitola ? 'Salvando...' : 'Criar Bitola'}
          </button>
        </div>
      </div>
    </div>
  )
}
