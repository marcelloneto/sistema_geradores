import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { OrganizadorListaApp } from '../apps/organizador/OrganizadorListaApp'
import type { OrganizadorListaInitialData } from '../apps/organizador/types'

const rootEl = document.getElementById('react-organizador-lista-root')
const dataEl = document.getElementById('organizador-lista-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as OrganizadorListaInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <OrganizadorListaApp initialData={initialData} />
    </StrictMode>
  )
}
