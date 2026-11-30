import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { PortalApp, type PortalInitialData } from '../apps/portal/PortalApp'

const rootEl = document.getElementById('react-portal-root')
const dataEl = document.getElementById('portal-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as PortalInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <PortalApp initialData={initialData} />
    </StrictMode>
  )
}
