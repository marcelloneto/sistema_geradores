import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { MateriaisApp } from '../apps/materiais/MateriaisApp'
import type { MateriaisInitialData } from '../apps/materiais/types'

const rootEl = document.getElementById('react-materiais-root')
const dataEl = document.getElementById('materiais-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as MateriaisInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <MateriaisApp initialData={initialData} />
    </StrictMode>
  )
}
