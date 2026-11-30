import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { CalculosApp } from '../apps/calculos/CalculosApp'
import type { CalculosPayload } from '../apps/calculos/types'

const rootEl = document.getElementById('react-calculos-root')
const dataEl = document.getElementById('calculos-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as CalculosPayload
  createRoot(rootEl).render(
    <StrictMode>
      <CalculosApp initialData={initialData} />
    </StrictMode>
  )
}
