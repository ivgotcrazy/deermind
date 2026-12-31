/** JSON 少转义一次会把分数命令的 \f 解码成换页符。只还原该命令，不改原始记录。 */
export function formulaText(text: string): string {
  return text.replaceAll('\u000crac{', '\\frac{');
}
