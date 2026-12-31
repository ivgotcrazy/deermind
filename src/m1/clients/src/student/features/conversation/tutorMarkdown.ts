/** 将导师回复解析为受限的 Markdown 正文、分数图或条形图。 */
import { katex } from '@mdit/plugin-katex';
import MarkdownIt from 'markdown-it';
import { formulaText } from '../../../shared/content/formulaText';
import type { Chart, DataTable } from '../../../shared/content/types';

type Passage =
  | { kind: 'prose'; html: string }
  | { kind: 'fraction'; caption: string; taken: number; total: number }
  | { kind: 'bars'; chart: Chart; table: DataTable }
  | { kind: 'unplotted'; source: string };

// 模型文本先经 Markdown 转义；数学公式按非信任模式生成 MathML。
const md = new MarkdownIt({ html: false, breaks: true, linkify: false })
  .disable(['link', 'image', 'autolink'])
  .use(katex, { delimiters: 'all', output: 'mathml', trust: false, maxExpand: 150, maxSize: 8 });
md.renderer.rules.table_open = () =>
  '<div class="reading-table" role="region" aria-label="对照表" tabindex="0"><table>';
md.renderer.rules.table_close = () => '</table></div>';

// 历史回复曾把算式单列并加上标签，回看时仍按算式排版。
md.renderer.rules.text = (tokens, index) => {
  const value = tokens[index]!.content;
  const escaped = md.utils.escapeHtml(value);
  return value.length <= 180 &&
    /^([^：:\n]{1,16})[：:]\s*[\d(（][\d\s.,+−\-×*÷/()（）¼½¾％%]*[＝=][\d\s.,+−\-×*÷/()（）¼½¾％%]+[\p{L} ]*$/u.test(
      value,
    )
    ? '<span class="reading-equation">' + escaped + '</span>'
    : escaped;
};

function barChart(caption: string, lines: string[]): Passage | undefined {
  if (lines.length < 2 || lines.length > 8) return;
  const rows: DataTable['rows'] = [];
  const values: number[] = [];
  for (const line of lines) {
    const pair = line.match(/^([^|]{1,24})\s*\|\s*(-?\d{1,9}(?:\.\d{1,4})?)$/u);
    if (!pair) return;
    const label = pair[1]!.trim();
    if (!label) return;
    const value = pair[2]!;
    values.push(Number(value));
    rows.push({
      row_id: String(rows.length + 1),
      cells: { name: { state: 'provided', value: label }, value: { state: 'provided', value } },
    });
  }
  const low = Math.min(0, ...values);
  const high = Math.max(0, ...values);
  const base = 10 ** Math.floor(Math.log10((high - low || 1) / 4));
  const step = ([1, 2, 5, 10].find((n) => n * base >= (high - low) / 4) ?? 10) * base;
  const tick = (n: number) => String(Number(n.toFixed(6)));
  return {
    kind: 'bars',
    chart: {
      kind: 'bar',
      caption,
      category_column: 'name',
      data_ref: 'values',
      unit: '',
      relationship: 'independent',
      legend: false,
      stacked: false,
      axis: {
        min: tick(Math.floor(low / step) * step),
        max: tick(Math.ceil(high / step) * step || (low === 0 ? step : 0)),
        step: tick(step),
        label: '',
      },
      series: [{ column: 'value', label: '数值', color: 'var(--primary)' }],
    },
    table: {
      data_id: 'values',
      provenance: { source_refs: [], note: '', transformation: 'generated' },
      columns: [
        { key: 'name', label: '类别', unit: '', value_type: 'text' },
        { key: 'value', label: '数值', unit: '', value_type: 'decimal' },
      ],
      rows,
    },
  };
}

function figure(kind: string, content: string): Passage {
  const [caption, ...lines] = content
    .trim()
    .split('\n')
    .map((line) => line.trim());
  if (caption && kind === 'fraction' && lines.length === 1) {
    const match = lines[0]?.match(/^(\d{1,2})\s*\/\s*(\d{1,2})$/);
    if (match) {
      const taken = Number(match[1]);
      const total = Number(match[2]);
      if (total >= 1 && total <= 24 && taken <= total) return { kind, caption, taken, total };
    }
  }
  if (caption && kind === 'bars') {
    const chart = barChart(caption, lines);
    if (chart) return chart;
  }
  return { kind: 'unplotted', source: content.trim() };
}

/** 仅顶层特定围栏转换为图形，数据不合规格时返回原文供阅读。 */
export function readTutorText(source: string): Passage[] {
  const env = {};
  const tokens = md.parse(formulaText(source), env);
  const passages: Passage[] = [];
  let start = 0;
  function addProse(end: number) {
    if (start < end)
      passages.push({
        kind: 'prose',
        html: md.renderer.render(tokens.slice(start, end), md.options, env),
      });
  }
  for (const [index, token] of tokens.entries()) {
    const kind = token.info.trim();
    if (token.level === 0 && token.type === 'fence' && (kind === 'fraction' || kind === 'bars')) {
      addProse(index);
      passages.push(figure(kind, token.content));
      start = index + 1;
    }
  }
  addProse(tokens.length);
  return passages;
}
