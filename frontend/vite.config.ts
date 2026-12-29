import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { readFileSync } from 'fs'
import { resolve } from 'path'

/**
 * Reescreve `import { Icon } from 'lucide-react'` para imports diretos do arquivo
 * de cada ícone, evitando que o Rollup abra 1.600+ arquivos na unidade de rede (K:\).
 */
function lucideDirectImports(): Plugin {
  const iconMap = new Map<string, string>()

  return {
    name: 'lucide-direct-imports',
    enforce: 'pre',
    buildStart() {
      if (iconMap.size > 0) return
      const entryPath = resolve(
        __dirname,
        'node_modules/lucide-react/dist/esm/lucide-react.js'
      )
      const content = readFileSync(entryPath, 'utf-8')
      const lineRegex = /export\s*\{([^}]+)\}\s*from\s*['"](\.\/icons\/[^'"]+)['"]/g
      let match: RegExpExecArray | null
      while ((match = lineRegex.exec(content)) !== null) {
        const exportsList = match[1]
        const relFile = match[2].replace(/^\.\//, 'lucide-react/dist/esm/')
        for (const part of exportsList.split(',')) {
          const asMatch = part.trim().match(/default\s+as\s+(\w+)/)
          if (asMatch) {
            iconMap.set(asMatch[1], relFile)
          }
        }
      }
    },
    transform(code, id) {
      if (!id.includes('/src/') && !id.includes('\\src\\')) return null
      if (!code.includes("'lucide-react'") && !code.includes('"lucide-react"')) return null

      const importRegex = /import\s*\{([^}]+)\}\s*from\s*['"]lucide-react['"]\s*;?/g
      let changed = false

      const transformed = code.replace(importRegex, (full, specs: string) => {
        const lines: string[] = []
        const remaining: string[] = []

        for (const rawSpec of specs.split(',')) {
          const trimmed = rawSpec.trim()
          if (!trimmed) continue
          if (trimmed.startsWith('type ')) {
            remaining.push(trimmed)
            continue
          }
          const aliasMatch = trimmed.match(/^(\w+)(?:\s+as\s+(\w+))?$/)
          if (aliasMatch) {
            const origName = aliasMatch[1]
            const localName = aliasMatch[2] || origName
            const targetFile = iconMap.get(origName)
            if (targetFile) {
              lines.push(`import ${localName} from '${targetFile}';`)
              changed = true
              continue
            }
          }
          remaining.push(trimmed)
        }

        if (remaining.length > 0) {
          lines.push(`import { ${remaining.join(', ')} } from 'lucide-react';`)
        }
        return lines.length > 0 ? lines.join('\n') : full
      })

      return changed ? { code: transformed, map: null } : null
    },
  }
}

export default defineConfig({
  plugins: [lucideDirectImports(), react(), tailwindcss()],
  build: {
    outDir: resolve(__dirname, '../static/react'),
    emptyOutDir: true,
    cssCodeSplit: false,
    rollupOptions: {
      input: {
        portal: resolve(__dirname, 'src/entries/portal.tsx'),
        projetos_documentos: resolve(__dirname, 'src/entries/projetos_documentos.tsx'),
        fotos_lista: resolve(__dirname, 'src/entries/fotos_lista.tsx'),
        fotos_os: resolve(__dirname, 'src/entries/fotos_os.tsx'),
        listagem: resolve(__dirname, 'src/entries/listagem.tsx'),
        usinas: resolve(__dirname, 'src/entries/usinas.tsx'),
        maquinas: resolve(__dirname, 'src/entries/maquinas.tsx'),
        maquina_prontuario: resolve(__dirname, 'src/entries/maquina_prontuario.tsx'),
        orcamento: resolve(__dirname, 'src/entries/orcamento.tsx'),
        orcamento_editor: resolve(__dirname, 'src/entries/orcamento_editor.tsx'),
        materiais: resolve(__dirname, 'src/entries/materiais.tsx'),
        ensaios: resolve(__dirname, 'src/entries/ensaios.tsx'),
        organizador_lista: resolve(__dirname, 'src/entries/organizador_lista.tsx'),
        organizador_detalhe: resolve(__dirname, 'src/entries/organizador_detalhe.tsx'),
        organizador_gerenciar: resolve(__dirname, 'src/entries/organizador_gerenciar.tsx'),
        organizador_form_os: resolve(__dirname, 'src/entries/organizador_form_os.tsx'),
        pcp: resolve(__dirname, 'src/entries/pcp.tsx'),
        calculos: resolve(__dirname, 'src/entries/calculos.tsx'),
      },
      output: {
        entryFileNames: '[name].js',
        chunkFileNames: 'chunks/[name]-[hash].js',
        manualChunks(id) {
          if (id.includes('node_modules/react') || id.includes('node_modules/react-dom')) {
            return 'vendor-react'
          }
          if (id.includes('node_modules/lucide-react')) {
            return 'vendor-icons'
          }
        },
        assetFileNames: (assetInfo) => {
          const nome = assetInfo.names?.[0] ?? assetInfo.name ?? ''
          if (nome.endsWith('.css')) {
            return 'styles.css'
          }
          return 'assets/[name]-[hash][extname]'
        },
      },
    },
  },
})
