import { Layers } from 'lucide-react'
import { MaterialCalculationCards } from './MaterialCalculationCards'
import type { CalculosResultado } from './types'

interface Props {
  calculos: CalculosResultado
  isMultiespira: boolean
  materiaisReferencia?: Record<string, string | null>
}

const ITENS_REFERENCIA_BOBINAGEM: { chave: string; rotulo: string; soRoebel?: boolean }[] = [
  { chave: 'massa_enchimento', rotulo: 'Massa de enchimento' },
  { chave: 'fita_sacrificio', rotulo: 'Fita de sacrifício' },
  { chave: 'pavio_central', rotulo: 'Pavio central', soRoebel: true },
  { chave: 'aros_amarracao', rotulo: 'Aros de amarração' },
  { chave: 'calcos_radiais', rotulo: 'Calços radiais' },
  { chave: 'calcos_tangenciais', rotulo: 'Calços tangenciais' },
  { chave: 'conexoes', rotulo: 'Conexões' },
  { chave: 'barramentos_ligacao', rotulo: 'Barramentos de ligação' },
  { chave: 'cunhagem', rotulo: 'Cunhagem' },
  { chave: 'sensor', rotulo: 'Sensor de temperatura' },
]

export function BobinagemCalculosView({
  calculos,
  isMultiespira,
  materiaisReferencia = {},
}: Props) {
  const referencias = ITENS_REFERENCIA_BOBINAGEM.filter(
    (item) => !(item.soRoebel && isMultiespira) && Boolean(materiaisReferencia[item.chave]),
  )

  return (
    <div className="space-y-5">
      <MaterialCalculationCards
        calculos={calculos}
        grupo="bobinagem"
        isMultiespira={isMultiespira}
      />

      {referencias.length > 0 && (
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-5 py-3">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Layers className="h-4 w-4 text-amber-600" />
              Outros materiais cadastrados na Bobinagem (sem cálculo automático)
            </h3>
            <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
              {referencias.length} {referencias.length === 1 ? 'item' : 'itens'}
            </span>
          </div>
          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
            {referencias.map((item) => (
              <div
                key={item.chave}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-3"
              >
                <span className="block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {item.rotulo}
                </span>
                <strong className="mt-1 block text-sm text-slate-900">
                  {materiaisReferencia[item.chave]}
                </strong>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
