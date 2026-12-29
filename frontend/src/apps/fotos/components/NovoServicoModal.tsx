import { useEffect, useState, type FormEvent } from 'react'
import { useAvisoSaida } from '../../../utils/useAvisoSaida'
import { fotosApi } from '../services/fotosApi'
import type { ServicoFoto } from '../types'

interface Props { apiUrl: string; sugestoes: string[]; servico?: ServicoFoto | null; onClose: () => void; onSaved: () => void }
export function NovoServicoModal({ apiUrl, sugestoes, servico, onClose, onSaved }: Props) {
  const [nome, setNome] = useState(servico?.nome ?? '')
  const [descricao, setDescricao] = useState(servico?.descricao ?? '')
  const [erro, setErro] = useState('')
  const [salvando, setSalvando] = useState(false)
  useAvisoSaida(salvando || nome !== (servico?.nome ?? '') || descricao !== (servico?.descricao ?? ''))
  useEffect(() => { setNome(servico?.nome ?? ''); setDescricao(servico?.descricao ?? '') }, [servico])
  async function salvar(event: FormEvent) {
    event.preventDefault(); setErro(''); setSalvando(true)
    try {
      if (servico) await fotosApi.editarServico('/fotos/api/servicos/' + servico.id + '/', { nome, descricao })
      else await fotosApi.criarServico(apiUrl, nome, descricao)
      onSaved()
    } catch (e) { setErro(e instanceof Error ? e.message : 'Não foi possível salvar o serviço.') }
    finally { setSalvando(false) }
  }
  return <div className="fixed inset-0 z-40 grid place-items-center bg-slate-950/50 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
    <form onSubmit={salvar} className="w-full max-w-lg space-y-4 rounded-2xl bg-white p-6 shadow-2xl">
      <div><h2 className="text-xl font-bold">{servico ? 'Editar serviço' : 'Novo serviço'}</h2><p className="text-sm text-slate-500">As fotos deste serviço ficarão agrupadas em uma pasta própria.</p></div>
      <label className="block text-sm font-medium">Nome<input required maxLength={150} list="sugestoes-servicos-fotos" className="mt-1 w-full rounded-lg border px-3 py-2" value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Ex.: Reforma do estator" /><datalist id="sugestoes-servicos-fotos">{sugestoes.map((item) => <option key={item} value={item} />)}</datalist></label>
      <label className="block text-sm font-medium">Descrição / observações<textarea maxLength={2000} rows={3} className="mt-1 w-full rounded-lg border px-3 py-2" value={descricao} onChange={(e) => setDescricao(e.target.value)} /></label>
      {erro && <p role="alert" className="text-sm text-red-700">{erro}</p>}
      <div className="flex justify-end gap-2"><button type="button" className="rounded-lg border px-4 py-2" onClick={onClose}>Cancelar</button><button disabled={salvando} className="rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white disabled:opacity-50">{salvando ? 'Salvando…' : 'Salvar'}</button></div>
    </form>
  </div>
}