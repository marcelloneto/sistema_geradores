import { useMemo, useState } from 'react'
import { Edit3, Plus, Search, UserCheck, UserX, Users, X } from 'lucide-react'
import type { FuncionarioPCP, SetorPCP } from '../types'

interface Props {
  funcionarios: FuncionarioPCP[]
  setores: SetorPCP[]
  podeGerenciar: boolean
  salvando: boolean
  onCriar: (payload: Record<string, unknown>) => Promise<void>
  onAtualizar: (funcionarioId: number, payload: Record<string, unknown>) => Promise<void>
}

export function FuncionariosView({
  funcionarios,
  setores,
  podeGerenciar,
  salvando,
  onCriar,
  onAtualizar,
}: Props) {
  const [busca, setBusca] = useState('')
  const [mostrarInativos, setMostrarInativos] = useState(false)
  const [editando, setEditando] = useState<FuncionarioPCP | null>(null)
  const [formAberto, setFormAberto] = useState(false)

  const [nome, setNome] = useState('')
  const [cargo, setCargo] = useState('')
  const [matricula, setMatricula] = useState('')
  const [setorPadraoId, setSetorPadraoId] = useState('')
  const [erro, setErro] = useState<string | null>(null)

  const filtrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    return funcionarios.filter((f) => {
      if (!mostrarInativos && !f.ativo) return false
      if (!termo) return true
      return `${f.nome} ${f.cargo} ${f.matricula} ${f.setor_padrao_nome}`.toLowerCase().includes(termo)
    })
  }, [funcionarios, busca, mostrarInativos])

  function abrirNovo() {
    setEditando(null)
    setNome('')
    setCargo('')
    setMatricula('')
    setSetorPadraoId('')
    setErro(null)
    setFormAberto(true)
  }

  function abrirEdicao(func: FuncionarioPCP) {
    setEditando(func)
    setNome(func.nome)
    setCargo(func.cargo)
    setMatricula(func.matricula || '')
    setSetorPadraoId(func.setor_padrao_id ? String(func.setor_padrao_id) : '')
    setErro(null)
    setFormAberto(true)
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setErro(null)
    const payload = {
      nome,
      cargo,
      matricula,
      setor_padrao_id: setorPadraoId ? Number(setorPadraoId) : null,
    }
    try {
      if (editando) {
        await onAtualizar(editando.id, payload)
      } else {
        await onCriar(payload)
      }
      setFormAberto(false)
      setEditando(null)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao salvar funcionário.')
    }
  }

  async function handleAlternarAtivo(func: FuncionarioPCP) {
    try {
      await onAtualizar(func.id, { ativo: !func.ativo })
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao atualizar status.')
    }
  }

  return (
    <div className="space-y-4">
      {/* Barra de ações e busca */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar por nome, cargo ou setor..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs focus:border-blue-500 focus:bg-white focus:outline-none"
            />
          </div>
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-600">
            <input
              type="checkbox"
              checked={mostrarInativos}
              onChange={(e) => setMostrarInativos(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-blue-600"
            />
            Exibir inativos
          </label>
        </div>

        {podeGerenciar && (
          <button
            type="button"
            onClick={abrirNovo}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Plus className="h-3.5 w-3.5" />
            Cadastrar Funcionário
          </button>
        )}
      </div>

      {/* Formulário inline de cadastro / edição */}
      {formAberto && (
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-blue-200 bg-blue-50/40 p-5 text-xs shadow-2xs"
        >
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              {editando ? `Editar Funcionário — ${editando.nome}` : 'Novo Funcionário / Operador'}
            </h3>
            <button
              type="button"
              onClick={() => setFormAberto(false)}
              className="rounded-lg p-1 text-slate-400 hover:bg-white hover:text-slate-700"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {erro && (
            <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 font-semibold text-rose-700">
              {erro}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block font-bold text-slate-700">Nome Completo *</label>
              <input
                type="text"
                required
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                placeholder="Ex.: João da Silva"
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block font-bold text-slate-700">Cargo / Função *</label>
              <input
                type="text"
                required
                value={cargo}
                onChange={(e) => setCargo(e.target.value)}
                placeholder="Ex.: Torneiro CNC, Soldador TIG, Bobinador..."
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block font-bold text-slate-700">Setor Padrão</label>
              <select
                value={setorPadraoId}
                onChange={(e) => setSetorPadraoId(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              >
                <option value="">Sem setor fixo</option>
                {setores.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.nome}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block font-bold text-slate-700">Matrícula (opcional)</label>
              <input
                type="text"
                value={matricula}
                onChange={(e) => setMatricula(e.target.value)}
                placeholder="Ex.: 0142"
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="mt-4 flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={() => setFormAberto(false)}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {salvando ? 'Salvando...' : editando ? 'Salvar Alterações' : 'Cadastrar'}
            </button>
          </div>
        </form>
      )}

      {/* Listagem de funcionários */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xs">
        {filtrados.length === 0 ? (
          <div className="p-10 text-center">
            <Users className="mx-auto mb-2 h-8 w-8 text-slate-300" />
            <p className="text-sm font-semibold text-slate-700">
              Nenhum funcionário cadastrado{busca ? ` para “${busca}”` : ''}.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Cadastre operadores com nome e cargo para vinculá-los às execuções nas máquinas.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">Nome</th>
                  <th className="px-4 py-3">Cargo</th>
                  <th className="px-4 py-3">Setor Padrão</th>
                  <th className="px-4 py-3">Atuação em Tempo Real</th>
                  <th className="px-4 py-3">Status</th>
                  {podeGerenciar && <th className="px-4 py-3 text-right">Ações</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtrados.map((f) => (
                  <tr key={f.id} className={f.ativo ? '' : 'bg-slate-50/70 opacity-65'}>
                    <td className="px-4 py-3 font-bold text-slate-900">
                      {f.nome}
                      {f.matricula && (
                        <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-500">
                          #{f.matricula}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-700">{f.cargo}</td>
                    <td className="px-4 py-3 text-slate-600">{f.setor_padrao_nome || '—'}</td>
                    <td className="px-4 py-3">
                      {f.em_execucao_agora.length === 0 ? (
                        <span className="text-slate-400">Disponível</span>
                      ) : (
                        <div className="space-y-1">
                          {f.em_execucao_agora.map((ap) => (
                            <span
                              key={ap.id}
                              className="inline-flex items-center gap-1 rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-800"
                            >
                              {ap.recurso_nome} • {ap.os_numero} ({ap.etapa_nome})
                            </span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          f.ativo
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : 'bg-slate-100 text-slate-500 border border-slate-200'
                        }`}
                      >
                        {f.ativo ? 'Ativo' : 'Inativo'}
                      </span>
                    </td>
                    {podeGerenciar && (
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => abrirEdicao(f)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                          >
                            <Edit3 className="h-3 w-3" />
                            Editar
                          </button>
                          <button
                            type="button"
                            onClick={() => handleAlternarAtivo(f)}
                            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-semibold ${
                              f.ativo
                                ? 'border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100'
                                : 'border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                            }`}
                          >
                            {f.ativo ? (
                              <>
                                <UserX className="h-3 w-3" />
                                Inativar
                              </>
                            ) : (
                              <>
                                <UserCheck className="h-3 w-3" />
                                Reativar
                              </>
                            )}
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
