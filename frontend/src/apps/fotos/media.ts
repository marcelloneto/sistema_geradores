export const ACEITE_UPLOAD_MIDIA = 'image/*,video/mp4,.mp4'

export function ehVideoMp4(arquivo: File): boolean {
  return arquivo.name.toLowerCase().endsWith('.mp4')
}

export function arquivoMidiaAceito(arquivo: File): boolean {
  return arquivo.type.startsWith('image/') || ehVideoMp4(arquivo)
}

export function formatarTamanho(bytes: number): string {
  if (bytes >= 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
  return Math.max(1, Math.ceil(bytes / 1024)) + ' KB'
}
