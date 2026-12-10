import '../index.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { FotosListaApp } from '../apps/fotos/FotosListaApp'
import type { FotosListaInitialData } from '../apps/fotos/types'

const root = document.getElementById('fotos-lista-root')
const source = document.getElementById('fotos-lista-initial-data')
if (root && source?.textContent) {
  const initialData = JSON.parse(source.textContent) as FotosListaInitialData
  createRoot(root).render(<StrictMode><FotosListaApp initialData={initialData} /></StrictMode>)
}