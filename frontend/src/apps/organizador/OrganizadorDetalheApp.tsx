import type React from 'react'
import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2 } from 'lucide-react'
import { ArvoreDocumental } from './components/detalhe/ArvoreDocumental'
import { AtualizacaoLoteModal } from './components/detalhe/AtualizacaoLoteModal'
import { BarraAcoesEstrutura } from './components/detalhe/BarraAcoesEstrutura'
import { CabecalhoOS } from './components/detalhe/CabecalhoOS'
import { DownloadZipModal } from './components/detalhe/DownloadZipModal'
import { FiltrosArvore } from './components/detalhe/FiltrosArvore'
import { IndicadoresOS } from './components/detalhe/IndicadoresOS'
import { ListaDocumental } from './components/detalhe/ListaDocumental'
import {
  MenuArquivosDocumento,
  type MenuArquivosState,
} from './components/detalhe/MenuArquivosDocumento'
import { useArvoreExpandida } from './hooks/useArvoreExpandida'
import { useFiltrosArvore } from './hooks/useFiltrosArvore'
import { useListaDocumentos } from './hooks/useListaDocumentos'
import { usePreferenciasVisualizacao } from './hooks/usePreferenciasVisualizacao'
import { useSelecaoDocumentos } from './hooks/useSelecaoDocumentos'
import { ArvoreEntityModal, type ArvoreModalSpec } from './modals/ArvoreEntityModal'
import { StatusArquivosModal } from './modals/StatusArquivosModal'
import { ProcessosItemModal, type AlvoProcessosModal } from './processos/ProcessosItemModal'
import type { EntidadeProcessoInfo, ResumoProcessoArvore } from './processos/types'
import type { ConjuntoNode, DocumentoItemNode, OrganizadorDetalheInitialData } from './types'
import { getCookie } from './utils/documentos'

interface Props {
  initialData: OrganizadorDetalheInitialData
}

export function OrganizadorDetalheApp({ initialData }: Props) {
  const { os, opcoes, urls, usuario_atual_nome } = initialData
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const [conjuntosState, setConjuntosState] = useState<ConjuntoNode[]>(initialData.conjuntos)
  const [arvoreModal, setArvoreModal] = useState<ArvoreModalSpec | null>(null)
  const [statusModalUrl, setStatusModalUrl] = useState<string | null>(null)
  const [processosModalAlvo, setProcessosModalAlvo] = useState<AlvoProcessosModal | null>(null)

  const [modalLoteAberto, setModalLoteAberto] = useState(false)
  const [loteStatus, setLoteStatus] = useState('')
  const [loteResp, setLoteResp] = useState('')
  const [salvandoLote, setSalvandoLote] = useState(false)

  const [modalZipAberto, setModalZipAberto] = useState(false)
  const [menuHeaderAberto, setMenuHeaderAberto] = useState<'relatorios' | 'lote' | null>(null)
  const [menuArquivosAberto, setMenuArquivosAberto] = useState<MenuArquivosState | null>(null)
  const [toast, setToast] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)
  const searchRef = useRef<HTMLInputElement>(null)

  const filtros = useFiltrosArvore(conjuntosState, initialData.filtros_iniciais, usuario_atual_nome)
  const visualizacao = usePreferenciasVisualizacao(
    initialData.cookie_visualizacao_nome,
    initialData.usuario_atual_id,
    initialData.preferencias_visualizacao,
  )
  const lista = useListaDocumentos(
    filtros.arvoreFiltrada,
    visualizacao.ordenarPor,
    visualizacao.direcao,
    os.modelo_codigo === 'modelo_2',
  )
  const arvore = useArvoreExpandida(
    os.id,
    initialData.conjuntos,
    conjuntosState,
    filtros.temFiltroDoc,
  )
  const selecao = useSelecaoDocumentos(filtros.idsVisiveis)

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  useEffect(() => {
    if (!menuHeaderAberto) return
    function fecharMenuHeader() {
      setMenuHeaderAberto(null)
    }
    window.addEventListener('click', fecharMenuHeader)
    return () => window.removeEventListener('click', fecharMenuHeader)
  }, [menuHeaderAberto])

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchRef.current?.focus()
      }
      if (e.key === 'Escape') {
        setModalLoteAberto(false)
        setModalZipAberto(false)
        setMenuArquivosAberto(null)
        setMenuHeaderAberto(null)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    if (!menuArquivosAberto) return
    function fecharMenu() {
      setMenuArquivosAberto(null)
    }
    window.addEventListener('click', fecharMenu)
    window.addEventListener('scroll', fecharMenu, true)
    window.addEventListener('resize', fecharMenu)
    return () => {
      window.removeEventListener('click', fecharMenu)
      window.removeEventListener('scroll', fecharMenu, true)
      window.removeEventListener('resize', fecharMenu)
    }
  }, [menuArquivosAberto])

  async function copiarCaminhoTexto(caminho: string, rotulo: string) {
    if (!caminho) return
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(caminho)
      } else {
        const ta = document.createElement('textarea')
        ta.value = caminho
        ta.style.position = 'fixed'
        ta.style.opacity = '0'
        document.body.appendChild(ta)
        ta.select()
        document.execCommand('copy')
        ta.remove()
      }
      setToast({ tipo: 'ok', texto: `Caminho de ${rotulo} copiado para a área de transferência.` })
    } catch {
      setToast({ tipo: 'erro', texto: `Não foi possível copiar o caminho: ${caminho}` })
    }
  }

  async function abrirCadNoSolidWorks(
    urlAbrir: string | undefined,
    _atalhoUrl: string | undefined,
    caminho: string | undefined,
    rotulo: string,
  ) {
    setMenuArquivosAberto(null)
    if (caminho) {
      window.location.href = `sgcad://open?path=${encodeURIComponent(caminho)}`
      setToast({
        tipo: 'ok',
        texto: `Solicitando abertura de ${rotulo} no SolidWorks da sua máquina...`,
      })
      return
    }
    if (!urlAbrir) return
    try {
      const resp = await fetch(urlAbrir, { credentials: 'same-origin' })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setToast({ tipo: 'erro', texto: data.error || `Não foi possível abrir ${rotulo}.` })
        return
      }
      if (data.protocolo_url) {
        window.location.href = data.protocolo_url
        setToast({ tipo: 'ok', texto: data.mensagem || `Abrindo ${rotulo} no SolidWorks...` })
      }
    } catch {
      setToast({ tipo: 'erro', texto: `Erro ao preparar abertura de ${rotulo}.` })
    }
  }

  function alternarMenuArquivos(e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) {
    e.stopPropagation()
    if (menuArquivosAberto?.doc.id === doc.id) {
      setMenuArquivosAberto(null)
      return
    }
    const rect = e.currentTarget.getBoundingClientRect()
    const menuWidth = 304
    const left = Math.max(12, Math.min(rect.right - menuWidth, window.innerWidth - menuWidth - 12))
    const espacoAbaixo = window.innerHeight - rect.bottom
    const top = espacoAbaixo < 260 ? Math.max(12, rect.top - 240) : rect.bottom + 6
    setMenuArquivosAberto({ doc, top, left })
  }

  async function confirmarAtualizacaoLote(e: React.FormEvent) {
    e.preventDefault()
    if (selecao.docsSelecionados.size === 0) return
    if (!loteStatus && !loteResp) {
      setToast({ tipo: 'erro', texto: 'Selecione um Novo Status e/ou Novo Responsável.' })
      return
    }

    setSalvandoLote(true)
    try {
      const ids = Array.from(selecao.docsSelecionados)
      const resp = await fetch(urls.atualizar_lote, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          documentos_ids: ids,
          status: loteStatus,
          responsavel: loteResp,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        throw new Error(data.error || 'Erro ao atualizar documentos em lote.')
      }

      const idSet = new Set(ids)
      setConjuntosState((prev) =>
        prev.map((c) => ({
          ...c,
          subconjuntos: c.subconjuntos.map((s) => ({
            ...s,
            itens: s.itens.map((it) => ({
              ...it,
              documentos: it.documentos.map((d) =>
                idSet.has(d.id)
                  ? {
                      ...d,
                      status: loteStatus || d.status,
                      responsavel: loteResp || d.responsavel,
                    }
                  : d,
              ),
            })),
          })),
        })),
      )

      setModalLoteAberto(false)
      setLoteStatus('')
      setLoteResp('')
      selecao.limparSelecao()
      setToast({
        tipo: 'ok',
        texto: `${data.atualizados ?? ids.length} documento(s) atualizado(s) com sucesso.`,
      })
    } catch (err) {
      setToast({
        tipo: 'erro',
        texto: err instanceof Error ? err.message : 'Erro ao atualizar documentos.',
      })
    } finally {
      setSalvandoLote(false)
    }
  }

  const atualizarArvoreAposModal = (
    novosConjuntos: ConjuntoNode[],
    msg?: string,
    abrirNos?: string[],
  ) => {
    setConjuntosState(novosConjuntos)
    if (abrirNos?.length) arvore.abrirNos(abrirNos)
    if (msg) setToast({ tipo: 'ok', texto: msg })
  }

  const atualizarResumoProcessosNo = (
    entidade: EntidadeProcessoInfo,
    resumo: ResumoProcessoArvore,
  ) => {
    setConjuntosState((prev) =>
      prev.map((conj) => {
        if (entidade.alvo_tipo === 'conjunto' && conj.id === entidade.alvo_id) {
          return { ...conj, processos_resumo: resumo }
        }
        return {
          ...conj,
          subconjuntos: conj.subconjuntos.map((sub) => {
            if (entidade.alvo_tipo === 'subconjunto' && sub.id === entidade.alvo_id) {
              return { ...sub, processos_resumo: resumo }
            }
            return {
              ...sub,
              itens: sub.itens.map((it) => {
                if (entidade.alvo_tipo === 'item' && it.id === entidade.alvo_id) {
                  return { ...it, processos_resumo: resumo }
                }
                return it
              }),
            }
          }),
        }
      }),
    )
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <CabecalhoOS
        os={os}
        urls={urls}
        menuHeaderAberto={menuHeaderAberto}
        onAlternarMenuHeader={setMenuHeaderAberto}
        onAbrirModalZip={() => setModalZipAberto(true)}
      />

      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-12 sm:px-6 lg:px-8">
        <IndicadoresOS kpis={filtros.kpis} />

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <FiltrosArvore
            searchRef={searchRef}
            busca={filtros.busca}
            onChangeBusca={filtros.setBusca}
            modoBusca={filtros.modoBusca}
            onChangeModoBusca={filtros.setModoBusca}
            dataEntrega={filtros.dataEntrega}
            onChangeDataEntrega={filtros.setDataEntrega}
            arquivoFiltro={filtros.arquivoFiltro}
            onChangeArquivoFiltro={filtros.setArquivoFiltro}
            prazoFiltro={filtros.prazoFiltro}
            onChangePrazoFiltro={filtros.setPrazoFiltro}
            conjuntos={conjuntosState}
            conjuntosSel={filtros.conjuntosSel}
            onToggleConjunto={filtros.toggleConjunto}
            tiposSel={filtros.tiposSel}
            onToggleTipo={filtros.toggleTipo}
            respSel={filtros.respSel}
            onToggleResp={filtros.toggleResp}
            etapasSel={filtros.etapasSel}
            onToggleEtapa={filtros.toggleEtapa}
            opcoesFiltros={filtros.opcoesFiltros}
            temAlgumFiltro={filtros.temAlgumFiltro}
            onLimparFiltros={filtros.limparFiltros}
          />

          <section className="min-w-0 space-y-4 lg:col-span-9">
            <BarraAcoesEstrutura
              os={os}
              urls={urls}
              conjuntos={conjuntosState}
              usuarioAtualNome={usuario_atual_nome}
              modo={visualizacao.modo}
              ordenarPor={visualizacao.ordenarPor}
              direcao={visualizacao.direcao}
              idsVisiveis={filtros.idsVisiveis}
              docsSelecionados={selecao.docsSelecionados}
              todosVisiveisSelecionados={selecao.todosVisiveisSelecionados}
              meusItensAtivo={Boolean(usuario_atual_nome && filtros.respSel.has(usuario_atual_nome))}
              onChangeModo={visualizacao.setModo}
              onChangeOrdenarPor={visualizacao.setOrdenarPor}
              onAlternarDirecao={visualizacao.alternarDirecao}
              onExpandirTodos={arvore.expandirTodos}
              onFiltrarMeusItens={filtros.filtrarMeusItens}
              onToggleSelecionarTodosVisiveis={selecao.toggleSelecionarTodosVisiveis}
              onAbrirModalLote={() => setModalLoteAberto(true)}
              onAbrirArvoreModal={setArvoreModal}
            />

            {visualizacao.modo === 'hierarquia' ? (
              <ArvoreDocumental
                os={os}
                usuarioAtualNome={usuario_atual_nome}
                arvoreFiltrada={filtros.arvoreFiltrada}
                temAlgumFiltro={filtros.temAlgumFiltro}
                docsSelecionados={selecao.docsSelecionados}
                menuArquivosAbertoDocId={menuArquivosAberto?.doc.id ?? null}
                noEstaAberto={arvore.noEstaAberto}
                onToggleNo={arvore.toggleNo}
                onLimparFiltros={filtros.limparFiltros}
                onToggleSelecaoDoc={selecao.toggleDocumento}
                onAlternarMenuArquivos={alternarMenuArquivos}
                onAbrirStatusModal={setStatusModalUrl}
                onAbrirArvoreModal={setArvoreModal}
                onAbrirProcessosModal={setProcessosModalAlvo}
              />
            ) : (
              <ListaDocumental
                linhas={lista.linhas}
                totalItensSemDocumentos={lista.totalItensSemDocumentos}
                totalConjuntosSemDocumentos={lista.totalConjuntosSemDocumentos}
                temAlgumFiltro={filtros.temAlgumFiltro}
                usuarioAtualNome={usuario_atual_nome}
                ordenarPor={visualizacao.ordenarPor}
                direcao={visualizacao.direcao}
                docsSelecionados={selecao.docsSelecionados}
                todosVisiveisSelecionados={selecao.todosVisiveisSelecionados}
                menuArquivosAbertoDocId={menuArquivosAberto?.doc.id ?? null}
                onAlternarOrdenacaoColuna={visualizacao.alternarOrdenacaoColuna}
                onToggleSelecionarTodosVisiveis={selecao.toggleSelecionarTodosVisiveis}
                onToggleSelecaoDoc={selecao.toggleDocumento}
                onAlternarMenuArquivos={alternarMenuArquivos}
                onAbrirStatusModal={setStatusModalUrl}
                onAbrirArvoreModal={setArvoreModal}
                onLimparFiltros={filtros.limparFiltros}
                onVerHierarquia={() => visualizacao.setModo('hierarquia')}
              />
            )}
          </section>
        </div>
      </main>

      <AtualizacaoLoteModal
        aberto={modalLoteAberto}
        quantidadeSelecionados={selecao.docsSelecionados.size}
        statusOptions={opcoes.status}
        responsaveisOptions={opcoes.responsaveis}
        loteStatus={loteStatus}
        loteResp={loteResp}
        salvando={salvandoLote}
        onChangeStatus={setLoteStatus}
        onChangeResp={setLoteResp}
        onConfirmar={confirmarAtualizacaoLote}
        onFechar={() => setModalLoteAberto(false)}
      />

      <DownloadZipModal
        aberto={modalZipAberto}
        numeroOs={os.numero_os}
        actionUrl={urls.baixar_lote_zip}
        csrfToken={csrfToken}
        conjuntos={conjuntosState}
        tiposDocumento={opcoes.tipos_documento}
        responsaveis={opcoes.responsaveis}
        onFechar={() => setModalZipAberto(false)}
      />

      <MenuArquivosDocumento
        menu={menuArquivosAberto}
        onFechar={() => setMenuArquivosAberto(null)}
        onAbrirCad={abrirCadNoSolidWorks}
        onCopiarCaminho={copiarCaminhoTexto}
      />

      <ArvoreEntityModal
        spec={arvoreModal}
        csrfToken={csrfToken}
        usuarioAtual={usuario_atual_nome}
        opcoes={{
          status: opcoes.status,
          tipos_documento: opcoes.tipos_documento,
          disciplinas: opcoes.disciplinas || [
            { value: 'MEC', label: 'Mecânica' },
            { value: 'ELE', label: 'Elétrica' },
            { value: 'GER', label: 'Geral' },
          ],
          revisoes: opcoes.revisoes || [
            'R00',
            'R01',
            'R02',
            'R03',
            'R04',
            'R05',
            'R06',
            'R07',
            'R08',
            'R09',
          ],
          responsaveis: opcoes.responsaveis,
          componentes_sugeridos: opcoes.componentes_sugeridos || [],
        }}
        onFechar={() => setArvoreModal(null)}
        onSucesso={atualizarArvoreAposModal}
      />

      <StatusArquivosModal
        gerenciarUrl={statusModalUrl}
        csrfToken={csrfToken}
        onFechar={() => setStatusModalUrl(null)}
        onAtualizarArvore={(novosConjuntos, msg) => atualizarArvoreAposModal(novosConjuntos, msg)}
        onNavegarDocumento={(novaUrl) => setStatusModalUrl(novaUrl)}
      />

      <ProcessosItemModal
        alvo={processosModalAlvo}
        csrfToken={csrfToken}
        onFechar={() => setProcessosModalAlvo(null)}
        onResumoAtualizado={atualizarResumoProcessosNo}
      />

      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div
            className={`flex items-center gap-2 rounded-xl px-4 py-3 text-xs font-semibold text-white shadow-lg ${
              toast.tipo === 'ok' ? 'bg-slate-900' : 'bg-rose-600'
            }`}
          >
            {toast.tipo === 'ok' ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-white" />
            )}
            <span>{toast.texto}</span>
          </div>
        </div>
      )}
    </div>
  )
}
