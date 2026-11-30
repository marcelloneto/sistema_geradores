import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '../index.css'
import { ListagemApp } from '../apps/listagem/ListagemApp'
import type { ListagemInitialData } from '../apps/listagem/types'

const rootEl = document.getElementById('react-listagem-root')
const dataEl = document.getElementById('listagem-initial-data')

if (rootEl && dataEl?.textContent) {
  const initialData = JSON.parse(dataEl.textContent) as ListagemInitialData
  createRoot(rootEl).render(
    <StrictMode>
      <ListagemApp initialData={initialData} />
    </StrictMode>
  )
}
