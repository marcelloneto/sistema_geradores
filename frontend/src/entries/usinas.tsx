import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { UsinasApp } from '../apps/usinas/UsinasApp'
import type { UsinasInitialData } from '../apps/usinas/types'

const rootEl = document.getElementById('react-usinas-root')
const dataEl = document.getElementById('usinas-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as UsinasInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <UsinasApp initialData={initialData} />
    </StrictMode>
  )
}
