/** Click-to-chat link (spec §12.3). Returns null when no number is configured. */
export function whatsappLink(number: string | undefined, text: string): string | null {
  const digits = (number ?? '').replace(/\D/g, '')
  if (!digits) return null
  return `https://wa.me/${digits}?text=${encodeURIComponent(text)}`
}
