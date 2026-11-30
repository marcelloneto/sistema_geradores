import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { MaquinasApp } from '../apps/maquinas/MaquinasApp'
import type { MaquinasInitialData } from '../apps/maquinas/types'

const rootEl = document.getElementById('react-maquinas-root')
const dataEl = document.getElementById('maquinas-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as MaquinasInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <MaquinasApp initialData={initialData} />
    </StrictMode>
  )
}
