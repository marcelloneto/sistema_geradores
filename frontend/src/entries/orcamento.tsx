import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { OrcamentosApp } from '../apps/orcamento/OrcamentosApp'
import type { OrcamentosInitialData } from '../apps/orcamento/types'

const rootEl = document.getElementById('react-orcamento-root')
const dataEl = document.getElementById('orcamento-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as OrcamentosInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <OrcamentosApp initialData={initialData} />
    </StrictMode>
  )
}
