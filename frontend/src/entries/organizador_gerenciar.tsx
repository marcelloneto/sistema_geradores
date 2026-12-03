import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { GerenciarDocumentoApp } from '../apps/organizador/gerenciar/GerenciarDocumentoApp'
import type { GerenciarDocumentoInitialData } from '../apps/organizador/gerenciar/types'

const rootEl = document.getElementById('react-organizador-gerenciar-root')
const dataEl = document.getElementById('organizador-gerenciar-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as GerenciarDocumentoInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <GerenciarDocumentoApp initialData={initialData} />
    </StrictMode>
  )
}
