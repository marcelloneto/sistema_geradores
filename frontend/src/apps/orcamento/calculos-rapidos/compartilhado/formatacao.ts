export function parseNumero(valor: string): number {
  const normalizado = valor.replace(",", ".").trim();
  if (!normalizado) return NaN;
  return Number(normalizado);
}

export function getCsrfToken(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}
