import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { PcpApp } from '../apps/pcp/PcpApp'
import type { PcpInitialData } from '../apps/pcp/types'

const rootEl = document.getElementById('react-pcp-root')
const dataEl = document.getElementById('pcp-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as PcpInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <PcpApp initialData={initialData} />
    </StrictMode>
  )
}
