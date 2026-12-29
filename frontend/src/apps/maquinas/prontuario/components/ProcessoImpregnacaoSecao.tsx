import { AlertTriangle, Info, ShieldCheck } from 'lucide-react'
import { PRONTUARIO_INPUT_BASE } from '../helpers'
import { SeletorMaterial } from '../../../../components/selecionarMaterial/SeletorMaterial'
import type { OpcaoMaterialSelecao } from '../../../../components/selecionarMaterial/types'
import type { ImpregnacaoSecaoInfo, ProntuarioField } from '../types'

interface Props {
  info: ImpregnacaoSecaoInfo
  posicaoAtual?: string
  campoIsoPrincipal?: ProntuarioField
  campoIsoPrincipalRef?: ProntuarioField | null
  opcoesIsoPrincipal: OpcaoMaterialSelecao[]
  materiaisEscolhidos: Record<string, OpcaoMaterialSelecao>
  modalValues: Record<string, string | boolean>
  modalErrors: Record<string, string[]>
  onAtualizarValor: (fieldName: string, value: string) => void
  onAbrirBuscaMedidas: (fieldName: string, rotulo: string, tipoFitaExigido: string) => void
}

export function obterTipoFitaParaProcesso(processo: string): string {
  if (processo === 'resin_rich') return 'prepreg'
  if (processo === 'vpi' || processo === 'manual') return 'mica_seca'
  return ''
}

function rotuloTipoFita(codigo: string): string {
  if (codigo === 'prepreg') return 'Prepreg'
  if (codigo === 'mica_seca') return 'Fita de mica seca'
  return 'Não classificada'
}

const ROTEIRO_LOCAL: Record<string, { compactacao: string; roteiro: string }> = {
  resin_rich: {
    compactacao: '65% da espessura nominal calculada permanece após a compactação',
    roteiro: 'Aplicação da fita, preparação, cura e conferência segundo procedimento interno.',
  },
  vpi: {
    compactacao: 'Não aplicável',
    roteiro: 'Aplicação da fita, resina de impregnação, registro da etapa de vácuo e pressão, cura e conferência.',
  },
  manual: {
    compactacao: 'Não aplicável',
    roteiro: 'Aplicação da fita, resina de impregnação, registro da aplicação manual, cura e conferência.',
  },
}

export function ProcessoImpregnacaoSecao({
  info,
  posicaoAtual,
  campoIsoPrincipal,
  campoIsoPrincipalRef,
  opcoesIsoPrincipal,
  materiaisEscolhidos,
  modalValues,
  modalErrors,
  onAtualizarValor,
  onAbrirBuscaMedidas,
}: Props) {
  const matSelecaoRef = campoIsoPrincipal?.material_selecao || campoIsoPrincipalRef?.material_selecao || null
  const processoEditado = info.obrigatorio
    ? info.processo_efetivo
    : String(modalValues.processo_impregnacao ?? '')
  const tipoFitaExigido = obterTipoFitaParaProcesso(processoEditado)
  const roteiroAtivo = ROTEIRO_LOCAL[processoEditado] || null

  const valorIsoAtual = String(modalValues.isolacao_principal ?? '')
  const opcaoIsoAtual = valorIsoAtual
    ? opcoesIsoPrincipal.find((o) => String(o.id) === valorIsoAtual) || null
    : null
  const isoAtualIncompativel = Boolean(
    tipoFitaExigido &&
      valorIsoAtual &&
      opcaoIsoAtual &&
      (opcaoIsoAtual.tipo_fita_isolante || '') !== tipoFitaExigido,
  )

  const outra = info.outra_posicao || null
  const editandoTopoComCopia = Boolean(outra && posicaoAtual === 'topo' && outra.copia_do_topo)
  const editandoFundoComCopia = Boolean(outra && posicaoAtual === 'fundo' && outra.copia_do_topo)
  const outraValorEditado =
    'outra_posicao_isolacao_principal' in modalValues
      ? String(modalValues.outra_posicao_isolacao_principal ?? '')
      : outra?.isolacao_principal_id || ''
  const outraOpcaoAtual = outraValorEditado
    ? opcoesIsoPrincipal.find((o) => String(o.id) === outraValorEditado) || null
    : null
  const outraTipoAtual = outraOpcaoAtual
    ? outraOpcaoAtual.tipo_fita_isolante || ''
    : outra?.isolacao_principal_tipo_fita || ''
  const outraIncompativel = Boolean(
    outra &&
      tipoFitaExigido &&
      outraValorEditado &&
      !editandoTopoComCopia &&
      outraTipoAtual !== tipoFitaExigido,
  )
  const mostrarCorretorOutra = Boolean(
    outra &&
      !editandoTopoComCopia &&
      (outraIncompativel ||
        'outra_posicao_isolacao_principal' in modalValues ||
        Boolean(modalErrors.outra_posicao_isolacao_principal)),
  )

  const erroProcesso = modalErrors.processo_impregnacao
  const erroIso = modalErrors.isolacao_principal
  const erroOutra = modalErrors.outra_posicao_isolacao_principal

  return (
    <div className="space-y-4">
      {/* 1) Processo de impregnação (acima da escolha da fita) */}
      <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
        <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
          <label className="text-xs font-semibold text-slate-800">
            Processo de impregnação
          </label>
          <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
            Tensão nominal: {info.tensao_formatada}
          </span>
        </div>

        {info.obrigatorio ? (
          <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-900">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600" />
            <span>
              {info.processo_efetivo_label} — obrigatório para tensão nominal de {info.tensao_formatada}
            </span>
          </div>
        ) : info.opcoes.length > 0 ? (
          <select
            value={processoEditado}
            onChange={(e) => onAtualizarValor('processo_impregnacao', e.target.value)}
            className={PRONTUARIO_INPUT_BASE}
          >
            <option value="">— Selecione o processo —</option>
            {info.opcoes.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        ) : (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            <div className="flex items-start gap-2">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div>
                <p className="font-semibold">{info.pendencia}</p>
                {info.processo_salvo_label && (
                  <p className="mt-0.5 text-[11px] text-amber-800">
                    Escolha salva anteriormente: <strong>{info.processo_salvo_label}</strong> (preservada para consulta).
                  </p>
                )}
              </div>
            </div>
          </div>
        )}

        {info.aviso_tensao && !info.obrigatorio && info.opcoes.length > 0 && (
          <p className="mt-1.5 text-[11px] text-slate-500">{info.aviso_tensao}</p>
        )}

        {roteiroAtivo && (
          <div className="mt-2.5 rounded-lg border border-indigo-100 bg-indigo-50/70 px-3 py-2 text-[11px] text-indigo-900">
            <div className="flex flex-wrap gap-x-4 gap-y-1 font-semibold">
              <span>Fita exigida: {rotuloTipoFita(tipoFitaExigido)}</span>
              <span>Compactação: {roteiroAtivo.compactacao}</span>
            </div>
            <p className="mt-1 text-indigo-800">{roteiroAtivo.roteiro}</p>
          </div>
        )}

        {erroProcesso && (
          <p className="mt-1.5 text-xs font-medium text-rose-600">{erroProcesso.join(' ')}</p>
        )}
      </div>

      {/* 2) Isolação principal da posição ativa (quando editável; oculta se Fundo copia do Topo) */}
      {campoIsoPrincipal && campoIsoPrincipal.material_selecao && (
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">
            {campoIsoPrincipal.label}
            {tipoFitaExigido ? ` (${rotuloTipoFita(tipoFitaExigido)})` : ''}
          </label>
          <SeletorMaterial
            exibirSelecaoCompleta
            valorAtualExtra={materiaisEscolhidos.isolacao_principal}
            valor={valorIsoAtual}
            valorVazio=""
            aplicacaoLabel={campoIsoPrincipal.label}
            ladoLabel={posicaoAtual === 'fundo' ? 'Barra de Fundo' : posicaoAtual === 'topo' ? 'Barra de Topo' : 'Isolação principal'}
            opcoes={opcoesIsoPrincipal}
            contexto={campoIsoPrincipal.material_selecao.contexto}
            aplicacao={campoIsoPrincipal.material_selecao.aplicacao || 'isolacao_reta'}
            processo={processoEditado || campoIsoPrincipal.material_selecao.processo}
            apiSelecaoUrl={campoIsoPrincipal.material_selecao.api_url}
            suportaBuscaMedidas={campoIsoPrincipal.material_selecao.suporta_busca_medidas}
            tipoFitaIsolante={tipoFitaExigido || undefined}
            onChange={(novoValor) => onAtualizarValor('isolacao_principal', novoValor)}
            onAbrirBuscaMedidas={() =>
              onAbrirBuscaMedidas('isolacao_principal', campoIsoPrincipal.label, tipoFitaExigido)
            }
          />
          {isoAtualIncompativel && (
            <p className="mt-1 flex items-start gap-1.5 text-xs font-medium text-amber-700">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>
                A fita selecionada ({opcaoIsoAtual?.tipo_fita_isolante_label || 'Não classificada'}) é incompatível com o processo escolhido (exige {rotuloTipoFita(tipoFitaExigido)}). Substitua ou limpe o campo para salvar.
              </span>
            </p>
          )}
          {editandoTopoComCopia && (
            <p className="mt-1 flex items-center gap-1.5 text-[11px] text-slate-500">
              <Info className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
              <span>A Barra de Fundo copia esta etapa do Topo e receberá a mesma fita ao salvar.</span>
            </p>
          )}
          {erroIso && <p className="mt-1 text-xs font-medium text-rose-600">{erroIso.join(' ')}</p>}
        </div>
      )}

      {/* 3) Correção cruzada da outra posição Roebel no mesmo modal */}
      {mostrarCorretorOutra && outra && matSelecaoRef && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5">
          <div className="mb-1.5 flex items-start gap-2 text-xs text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="font-semibold">
                {editandoFundoComCopia
                  ? 'Barra de Topo (origem da cópia do Fundo) incompatível com o novo processo'
                  : `${outra.titulo} possui fita incompatível com o novo processo`}
              </p>
              <p className="mt-0.5 text-[11px] text-amber-800">
                {editandoFundoComCopia
                  ? 'Os materiais do Fundo nesta etapa são copiados do Topo. Selecione abaixo a nova fita compatível para atualizar Topo e Fundo juntos.'
                  : `Fita atual em ${outra.titulo}: ${outra.isolacao_principal_nome || '—'} (${outra.isolacao_principal_tipo_fita_label || 'Não classificada'}). Corrija abaixo para gravar na mesma operação.`}
              </p>
            </div>
          </div>

          <SeletorMaterial
            exibirSelecaoCompleta
            valorAtualExtra={materiaisEscolhidos.outra_posicao_isolacao_principal}
            valor={outraValorEditado}
            valorVazio=""
            aplicacaoLabel={`Isolação principal (${outra.titulo})`}
            ladoLabel={outra.titulo}
            opcoes={opcoesIsoPrincipal}
            contexto={matSelecaoRef.contexto}
            aplicacao={matSelecaoRef.aplicacao || 'isolacao_reta'}
            processo={processoEditado || matSelecaoRef.processo}
            apiSelecaoUrl={matSelecaoRef.api_url}
            suportaBuscaMedidas={matSelecaoRef.suporta_busca_medidas}
            tipoFitaIsolante={tipoFitaExigido || undefined}
            onChange={(novoValor) => onAtualizarValor('outra_posicao_isolacao_principal', novoValor)}
            onAbrirBuscaMedidas={() =>
              onAbrirBuscaMedidas(
                'outra_posicao_isolacao_principal',
                `Isolação principal (${outra.titulo})`,
                tipoFitaExigido,
              )
            }
          />
          {erroOutra && <p className="mt-1 text-xs font-medium text-rose-600">{erroOutra.join(' ')}</p>}
        </div>
      )}
    </div>
  )
}
