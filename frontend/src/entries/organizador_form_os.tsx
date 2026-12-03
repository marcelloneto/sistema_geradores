import React from 'react'
import { createRoot } from 'react-dom/client'
import '../index.css'
import { OrganizadorFormOsApp } from '../apps/organizador/form_os/OrganizadorFormOsApp'
import type { FormOsInitialData } from '../apps/organizador/form_os/types'

const rootEl = document.getElementById('react-organizador-form-os-root')
const dataEl = document.getElementById('organizador-form-os-initial-data')

if (rootEl && dataEl) {
  const initialData = JSON.parse(dataEl.textContent || '{}') as FormOsInitialData
  createRoot(rootEl).render(
    <React.StrictMode>
      <OrganizadorFormOsApp initialData={initialData} />
    </React.StrictMode>,
  )
}
