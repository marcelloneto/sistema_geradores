import '../index.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { FotosOsApp } from '../apps/fotos/FotosOsApp'
import type { FotosOSInitialData } from '../apps/fotos/types'

const root = document.getElementById('fotos-os-root')
const source = document.getElementById('fotos-os-initial-data')
if (root && source?.textContent) {
  const initialData = JSON.parse(source.textContent) as FotosOSInitialData
  createRoot(root).render(<StrictMode><FotosOsApp initialData={initialData} /></StrictMode>)
}