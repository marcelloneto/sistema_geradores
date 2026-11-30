import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { EnsaiosApp } from '../apps/ensaios/EnsaiosApp'
import type { EnsaiosInitialData } from '../apps/ensaios/types'

const rootEl = document.getElementById('react-ensaios-root')
const dataEl = document.getElementById('ensaios-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as EnsaiosInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <EnsaiosApp initialData={initialData} />
    </StrictMode>
  )
}
