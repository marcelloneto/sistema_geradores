import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { OrcamentoEditorApp } from '../apps/orcamento/OrcamentoEditorApp'
import type { OrcamentoEditorInitialData } from '../apps/orcamento/editorTypes'

const rootEl = document.getElementById('react-orcamento-editor-root')
const dataEl = document.getElementById('orcamento-editor-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as OrcamentoEditorInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <OrcamentoEditorApp initialData={initialData} />
    </StrictMode>
  )
}
