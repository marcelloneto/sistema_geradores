import '../index.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { DocumentosProjetosApp } from '../apps/projetos/documentos/DocumentosProjetosApp'
import type { DocumentosInitialData } from '../apps/projetos/documentos/types'

const root = document.getElementById('projetos-documentos-root')
const source = document.getElementById('projetos-documentos-initial-data')
if (root && source?.textContent) {
  const dados = JSON.parse(source.textContent) as DocumentosInitialData
  createRoot(root).render(<StrictMode><DocumentosProjetosApp dados={dados} /></StrictMode>)
}
