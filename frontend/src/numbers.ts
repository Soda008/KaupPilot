/** Reads what someone typed, allowing a decimal comma. Null when it isn't a number. */
export function parseNumber(text: string) {
  const cleaned = text.trim().replace(',', '.');
  return /^-?(\d+\.?\d*|\.\d+)$/.test(cleaned) ? Number(cleaned) : null;
}
