import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '../index.css'
import { MaquinaProntuarioApp } from '../apps/maquinas/prontuario/MaquinaProntuarioApp'
import type { ProntuarioInitialData } from '../apps/maquinas/prontuario/types'

const rootEl = document.getElementById('react-maquina-prontuario-root')
const dataEl = document.getElementById('maquina-prontuario-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData: ProntuarioInitialData = JSON.parse(dataEl.textContent)
  createRoot(rootEl).render(
    <StrictMode>
      <MaquinaProntuarioApp initialData={initialData} />
    </StrictMode>
  )
}
