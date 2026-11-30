import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { OrganizadorDetalheApp } from '../apps/organizador/OrganizadorDetalheApp'
import type { OrganizadorDetalheInitialData } from '../apps/organizador/types'

const rootEl = document.getElementById('react-organizador-detalhe-root')
const dataEl = document.getElementById('organizador-detalhe-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as OrganizadorDetalheInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <OrganizadorDetalheApp initialData={initialData} />
    </StrictMode>
  )
}
