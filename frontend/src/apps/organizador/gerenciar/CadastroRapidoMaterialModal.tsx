import { useEffect, useState } from 'react'
import { Loader2, X } from 'lucide-react'
import type { ItemLm, MaterialRapidoCriado, SelectOption } from './types'

interface Props {
  aberto: boolean
  itemAlvo: ItemLm | null
  ligasChoices: SelectOption[]
  tiposFixadorChoices: SelectOption[]
  subtiposTransmissaoChoices: SelectOption[]
  urlCriarMaterialRapido: string
  csrfToken: string
  onCriado: (criado: MaterialRapidoCriado) => void
  onFechar: () => void
}

export function CadastroRapidoMaterialModal({
  aberto,
  itemAlvo,
  ligasChoices,
  tiposFixadorChoices,
  subtiposTransmissaoChoices,
  urlCriarMaterialRapido,
  csrfToken,
  onCriado,
  onFechar,
}: Props) {
  const [tipo, setTipo] = useState('fixador')
  const [codigo, setCodigo] = useState('')
  const [nome, setNome] = useState('')
  const [tipoFixador, setTipoFixador] = useState('parafuso_allen')
  const [norma, setNorma] = useState('')
  const [rosca, setRosca] = useState('')
  const [comprimento, setComprimento] = useState('')
  const [subtipoTm, setSubtipoTm] = useState('rolamento')
  const [codRefTm, setCodRefTm] = useState('')
  const [fabricanteTm, setFabricanteTm] = useState('')
  const [espessura, setEspessura] = useState('')
  const [largura, setLargura] = useState('')
  const [aba, setAba] = useState('')
  const [formatoTubo, setFormatoTubo] = useState('tubo_redondo')
  const [bitola, setBitola] = useState('')
  const [liga, setLiga] = useState('LIGA DE ACO')
  const [acabamentoChapa, setAcabamentoChapa] = useState('laminada_quente')
  const [densidade, setDensidade] = useState('')
  const [pesoEspecifico, setPesoEspecifico] = useState('')
  const [especificacaoTecnica, setEspecificacaoTecnica] = useState('')
  const [dimEsp, setDimEsp] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)

  useEffect(() => {
    if (!aberto || !itemAlvo) return
    const sug = itemAlvo.dados_sugeridos || {}
    const cat = itemAlvo.categoria_item || 'estrutural'

    let tipoInicial = sug.tipo || itemAlvo.familia_sugerida || ''
    if (!tipoInicial || tipoInicial === 'auxiliar') {
      if (cat === 'fixador') tipoInicial = 'fixador'
      else if (cat === 'transmissao') tipoInicial = 'transmissao_movimentacao'
      else if (cat === 'estrutural') tipoInicial = 'chapa'
      else if (cat === 'materia_prima') tipoInicial = 'material_auxiliar'
      else tipoInicial = 'material_auxiliar'
    }

    setTipo(tipoInicial)
    setCodigo(itemAlvo.codigo_interno || sug.codigo_material || itemAlvo.codigo_sugerido || '')
    setNome(sug.nome || itemAlvo.descricao || '')
    setTipoFixador(sug.tipo_fixador || 'parafuso_allen')
    setNorma(sug.norma || (cat === 'fixador' ? itemAlvo.numero_peca : ''))
    setRosca(sug.rosca_bitola || '')
    setComprimento(sug.comprimento_mm || '')
    setSubtipoTm(sug.subtipo || 'rolamento')
    setCodRefTm(sug.codigo_referencia || (cat === 'transmissao' ? itemAlvo.numero_peca : ''))
    setFabricanteTm(sug.fabricante_marca || '')
    setEspessura(sug.espessura_mm || '')
    setLargura(sug.largura_mm || '')
    setAba(sug.aba_a_mm || '')
    setFormatoTubo(sug.formato || 'tubo_redondo')
    setBitola(sug.bitola_comercial || '')
    setLiga(
      sug.liga_metalica ||
        (tipoInicial === 'fixador' || tipoInicial === 'transmissao_movimentacao'
          ? 'LIGA DE ACO'
          : 'AISI 1020')
    )
    setAcabamentoChapa(sug.acabamento || 'laminada_quente')
    setDensidade(sug.densidade_kg_m3 || '')
    setPesoEspecifico(sug.peso_especifico_kg_m2 || '')
    setEspecificacaoTecnica(sug.especificacao_tecnica || '')
    setDimEsp(sug.dimensoes_especificacao || itemAlvo.dimensoes_mm || '')
    setErro(null)
  }, [aberto, itemAlvo])

  if (!aberto || !itemAlvo) return null

  const mostraMaterialLiga = tipo !== 'material_auxiliar'
  const isEstrutural = ['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil'].includes(tipo)

  function recalcularPesoChapa(espStr: string, densStr: string) {
    const e = parseFloat(espStr.replace(',', '.'))
    const d = parseFloat(densStr.replace(',', '.'))
    if (Number.isFinite(e) && e > 0 && Number.isFinite(d) && d > 0) {
      setPesoEspecifico(((e / 1000) * d).toFixed(3))
    }
  }

  async function handleConfirmar() {
    setSalvando(true)
    setErro(null)

    const payload: Record<string, string> = {
      tipo,
      codigo_material: codigo.trim(),
      nome: nome.trim(),
      tipo_fixador: tipoFixador,
      norma: norma.trim(),
      rosca_bitola: rosca.trim(),
      comprimento_mm: comprimento.trim(),
      subtipo: subtipoTm,
      codigo_referencia: codRefTm.trim(),
      fabricante_marca: fabricanteTm.trim(),
      espessura_mm: espessura.trim(),
      largura_mm: largura.trim(),
      aba_a_mm: aba.trim(),
      formato: formatoTubo,
      bitola_comercial: bitola.trim(),
      acabamento: acabamentoChapa,
      densidade_kg_m3: densidade.trim(),
      peso_especifico_kg_m2: pesoEspecifico.trim(),
      especificacao_tecnica: especificacaoTecnica.trim(),
      dimensoes_especificacao: dimEsp.trim(),
    }
    if (mostraMaterialLiga) {
      payload.liga_metalica = liga
    }

    try {
      const resp = await fetch(urlCriarMaterialRapido, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(payload),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        if (data.codigo_sugerido_alternativo) {
          setCodigo(String(data.codigo_sugerido_alternativo))
        }
        setErro(data.error || 'Não foi possível cadastrar o material.')
        return
      }
      onCriado(data.item as MaterialRapidoCriado)
    } catch {
      setErro('Erro de comunicação ao cadastrar o material.')
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!salvando) onFechar()
      }}
    >
      <div
        className="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 bg-amber-100 px-5 py-3.5">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Registrar Item no Catálogo de Materiais</h3>
            <p className="mt-0.5 text-xs text-slate-600">
              Confira ou ajuste os dados sugeridos e clique em <strong>Criar no Catálogo</strong>.
            </p>
          </div>
          <button
            type="button"
            disabled={salvando}
            onClick={onFechar}
            className="rounded-lg p-1 text-slate-600 hover:bg-amber-200/70"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-3 p-5">
          {erro && (
            <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
              {erro}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Tipo de Material</label>
              <select
                value={tipo}
                onChange={(e) => setTipo(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
              >
                <option value="fixador">Fixador</option>
                <option value="transmissao_movimentacao">Transmissão e Movimentação</option>
                <option value="chapa">Chapa Metálica</option>
                <option value="barra_chata">Barra Chata</option>
                <option value="cantoneira">Cantoneira</option>
                <option value="tubo_perfil">Tubo / Perfil / Barra</option>
                <option value="material_auxiliar">Material Auxiliar</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Código (sugerido)</label>
              <input
                type="text"
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                placeholder="Ex.: FIX-PA-M12X50"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Nome no Catálogo <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                placeholder="Nome padrão do material"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
              />
            </div>

            {tipo === 'fixador' && (
              <>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Tipo de Fixador</label>
                  <select
                    value={tipoFixador}
                    onChange={(e) => setTipoFixador(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                  >
                    {tiposFixadorChoices.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Norma</label>
                  <input
                    type="text"
                    value={norma}
                    onChange={(e) => setNorma(e.target.value)}
                    placeholder="Ex.: DIN 912, DIN 471"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Rosca / Bitola</label>
                  <input
                    type="text"
                    value={rosca}
                    onChange={(e) => setRosca(e.target.value)}
                    placeholder="Ex.: M12, E 170"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Comprimento (mm)</label>
                  <input
                    type="text"
                    value={comprimento}
                    onChange={(e) => setComprimento(e.target.value)}
                    placeholder="Opcional"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                  />
                </div>
              </>
            )}

            {tipo === 'transmissao_movimentacao' && (
              <>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Subtipo</label>
                  <select
                    value={subtipoTm}
                    onChange={(e) => setSubtipoTm(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                  >
                    {subtiposTransmissaoChoices.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Cód. Referência / Modelo</label>
                  <input
                    type="text"
                    value={codRefTm}
                    onChange={(e) => setCodRefTm(e.target.value)}
                    placeholder="Ex.: 6312-2Z, NU 224"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Fabricante / Marca</label>
                  <input
                    type="text"
                    value={fabricanteTm}
                    onChange={(e) => setFabricanteTm(e.target.value)}
                    placeholder="Ex.: SKF, FAG, NSK"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                  />
                </div>
              </>
            )}

            {['chapa', 'barra_chata', 'cantoneira'].includes(tipo) && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Espessura (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={espessura}
                  onChange={(e) => {
                    setEspessura(e.target.value)
                    if (tipo === 'chapa') recalcularPesoChapa(e.target.value, densidade)
                  }}
                  placeholder="Ex.: 0.5 ou 6.35"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {tipo === 'barra_chata' && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Largura (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={largura}
                  onChange={(e) => setLargura(e.target.value)}
                  placeholder="Ex.: 50.8"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {tipo === 'cantoneira' && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Aba (mm) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={aba}
                  onChange={(e) => setAba(e.target.value)}
                  placeholder="Ex.: 50.8"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {tipo === 'tubo_perfil' && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Formato</label>
                <select
                  value={formatoTubo}
                  onChange={(e) => setFormatoTubo(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                >
                  <option value="tubo_redondo">Tubo Redondo</option>
                  <option value="tubo_quadrado">Tubo Quadrado / Metalon</option>
                  <option value="tubo_retangular">Tubo Retangular</option>
                  <option value="barra_redonda">Barra Redonda / Tarugo</option>
                  <option value="barra_quadrada">Barra Quadrada</option>
                  <option value="perfil_u">Perfil U</option>
                  <option value="perfil_i">Perfil I / W</option>
                  <option value="outro">Outro Perfil</option>
                </select>
              </div>
            )}

            {['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil'].includes(tipo) && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Bitola Comercial</label>
                <input
                  type="text"
                  value={bitola}
                  onChange={(e) => setBitola(e.target.value)}
                  placeholder='Ex.: 6,35 mm (1/4")'
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {mostraMaterialLiga && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Liga / Material</label>
                <select
                  value={liga}
                  onChange={(e) => setLiga(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                >
                  {ligasChoices.map((op) => (
                    <option key={op.value} value={op.value}>
                      {op.label}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {tipo === 'chapa' && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Acabamento Superficial</label>
                <select
                  value={acabamentoChapa}
                  onChange={(e) => setAcabamentoChapa(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                >
                  <option value="laminada_quente">Laminada a Quente</option>
                  <option value="laminada_frio">Laminada a Frio</option>
                  <option value="galvanizada">Galvanizada</option>
                  <option value="polida">Polida</option>
                  <option value="escovada">Escovada</option>
                  <option value="xadrez">Xadrez / Antiderrapante</option>
                  <option value="outro">Outro</option>
                </select>
              </div>
            )}

            {isEstrutural && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Densidade (kg/m³)</label>
                <input
                  type="text"
                  value={densidade}
                  onChange={(e) => {
                    setDensidade(e.target.value)
                    if (tipo === 'chapa') recalcularPesoChapa(espessura, e.target.value)
                  }}
                  placeholder="Ex.: 7650.00"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {tipo === 'chapa' && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Massa Específica (kg/m²)</label>
                <input
                  type="text"
                  value={pesoEspecifico}
                  onChange={(e) => setPesoEspecifico(e.target.value)}
                  placeholder="Calculado automaticamente"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {isEstrutural && (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Especificação Técnica / Variante (opcional)
                </label>
                <input
                  type="text"
                  value={especificacaoTecnica}
                  onChange={(e) => setEspecificacaoTecnica(e.target.value)}
                  placeholder="Ex.: GNO M250-50A E105"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}

            {(tipo === 'transmissao_movimentacao' || tipo === 'material_auxiliar') && (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-slate-600">Dimensões / Especificação</label>
                <input
                  type="text"
                  value={dimEsp}
                  onChange={(e) => setDimEsp(e.target.value)}
                  placeholder="Ex.: Ø50 × Ø90 × 20 mm"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                />
              </div>
            )}
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={salvando}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={salvando}
            onClick={handleConfirmar}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-60"
          >
            {salvando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {salvando ? 'Criando...' : 'Criar no Catálogo'}
          </button>
        </div>
      </div>
    </div>
  )
}
