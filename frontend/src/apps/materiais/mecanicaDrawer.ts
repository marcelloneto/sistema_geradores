/**
 * Fachada pública da lógica dinâmica dos formulários no Drawer do Catálogo de Materiais.
 *
 * A implementação está organizada por responsabilidade em `./mecanica_drawer/`:
 *  - `comuns.ts`    — tipos, leitura/gravação da config JSON e resumo derivado
 *  - `dimensoes.ts` — bitola comercial, densidade por liga e cálculo de massa
 *  - `fixadores.ts` — cascata progressiva de fixadores, normas e roscas
 *  - `condutor.ts`  — densidade automática pelo metal base e seção estimada
 *  - `codigos.ts`   — sugestão automática de código interno
 *  - `precos.ts`    — formset inline de preços por fornecedor / cotações
 */

import { inicializarSugestaoCodigo } from './mecanica_drawer/codigos'
import { lerConfigMecanica } from './mecanica_drawer/comuns'
import { inicializarCondutor } from './mecanica_drawer/condutor'
import { TIPOS_ESTRUTURAIS, inicializarEstruturais } from './mecanica_drawer/dimensoes'
import { inicializarCascataFixador } from './mecanica_drawer/fixadores'

export type {
  BitolaOption,
  ConfigMecanicaDrawer,
  NormaFixadorOption,
  RegraCodificacaoOption,
} from './mecanica_drawer/comuns'

export { lerConfigMecanica, salvarConfigMecanica } from './mecanica_drawer/comuns'
export {
  atualizarResumoDerivadoEstrutural,
  recalcularMassaMecanica,
  selecionarNovaBitolaCriada,
  sincronizarDensidadePorLiga,
} from './mecanica_drawer/dimensoes'
export {
  adicionarNovaNormaCriada,
  adicionarNovaRoscaCriada,
} from './mecanica_drawer/fixadores'
export { montarSugestaoCodigo } from './mecanica_drawer/codigos'
export { inicializarFormsetPrecosFornecedores } from './mecanica_drawer/precos'

export function inicializarWidgetsMecanicos(container: HTMLElement) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return

  // 0) Sugestão automática de Código Interno quando o campo está vazio + botão "Sugerir"
  inicializarSugestaoCodigo(container)

  // 1) Materiais estruturais: trava/oculta campos derivados e exibe resumo somente leitura
  if (TIPOS_ESTRUTURAIS.includes(cfg.tipo_material)) {
    inicializarEstruturais(container, cfg)
    return
  }

  // 2) Cascata de Fixadores
  if (cfg.tipo_material === 'fixador') {
    inicializarCascataFixador(container, cfg)
    return
  }

  // 3) Condutor (densidade automática e resumo)
  if (cfg.tipo_material === 'condutor') {
    inicializarCondutor(container)
  }
}
