// 学生端和题库预览共用冻结题卡的项键。空值和照片覆盖范围也决定漏答确认摘要。
import type { components } from '../../../contracts/generated/http/schema';

type Schema = components['schemas'];
export type Part = Schema['AnswerPart'];
export type Question = Schema['QuestionCard']['questions'][number];
export type Response = Question['responses'][number];
export type Value = Part['responses'][number]['value'];

export const questionTypes = {
  judge: '判断题',
  choice: '选择题',
  fill: '填空题',
  solution: '解答题',
};
export const responseKinds = {
  boolean: '判断',
  single: '单选',
  multiple: '多选',
  blank: '填空',
  free: '自由作答',
};

/** 同类采用出示顺序编号，避免把第几空当成第几问。 */
export function responseLabel(items: Response[], item: Response) {
  if (item.label) return item.label;
  const same = items.filter((r) => r.kind === item.kind);
  const n = same.findIndex((r) => r.key === item.key) + 1;
  if (item.kind === 'blank') return '第 ' + n + ' 空';
  if (item.kind === 'free' && items.length > 1 && same.length === 1) return '理由或过程';
  return responseKinds[item.kind] + (same.length > 1 ? ' ' + n : '');
}

/** 图片未指定范围时覆盖本问所有作答项。 */
export function hasAnswerPhoto(part: Part, key: string) {
  return part.image_ids?.some((id) => {
    const range = part.image_targets?.[id];
    return !range || range.includes(key);
  });
}

export function missingResponses(parts: Part[]) {
  return parts.flatMap((part) =>
    part.responses
      .filter(({ key, value }) => value === null && !hasAnswerPhoto(part, key))
      .map(({ key }) => ({ unit_key: part.unit_key, response_key: key })),
  );
}

/** 字节计量和漏答摘要必须使用与服务端相同的缺省照片字段。 */
function withImageDefaults(parts: Part[]) {
  return parts.map((p) => ({
    ...p,
    image_ids: p.image_ids ?? [],
    image_targets: p.image_targets ?? {},
  }));
}

function canonical(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(canonical);
  if (value !== null && typeof value === 'object')
    return Object.fromEntries(
      Object.entries(value)
        .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
        .map(([k, v]) => [k, canonical(v)]),
    );
  return value;
}

/** 仅有留空时将本次用题、完整作答和漏答位置一起签入确认摘要。 */
export async function confirmedAnswer(
  use: Schema['AnswerCommand']['task_use_ref'],
  draft: Part[],
): Promise<Schema['AnswerInput']> {
  const parts = withImageDefaults(draft);
  const blanks = missingResponses(parts);
  if (!blanks.length) return { parts, confirmed_blanks: [], confirmed_digest: null };
  // 引用可省略的字段不参加摘要，作答项的 null 则必须保留。
  const reference = Object.fromEntries(Object.entries(use).filter(([, v]) => v != null));
  const payload = canonical({ task_use_ref: reference, parts, confirmed_blanks: blanks });
  const digest = await crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(JSON.stringify(payload)),
  );
  return {
    parts,
    confirmed_blanks: blanks,
    confirmed_digest: Array.from(new Uint8Array(digest), (byte) =>
      byte.toString(16).padStart(2, '0'),
    ).join(''),
  };
}

/** 与服务端按 Unicode 码点及含摘要的 UTF-8 紧凑 JSON 分别计量。 */
export function answerCapacity(questions: Question[], parts: Part[]) {
  let characters = 0;
  for (const [i, part] of parts.entries()) {
    for (const { key, value } of part.responses) {
      const item = questions[i]?.responses.find((r) => r.key === key);
      if (item?.kind === 'blank' && typeof value === 'string')
        characters += Array.from(value).length;
      if (item?.kind !== 'free' || !Array.isArray(value)) continue;
      for (const block of value) {
        if (typeof block === 'string') continue;
        const text =
          block.type === 'ink'
            ? block.strokes.map((s) => s.map((p) => p.join(',')).join(' ')).join(';')
            : block.value;
        characters += Array.from(text).length;
      }
    }
  }
  const blanks = missingResponses(parts);
  const answer = {
    parts: withImageDefaults(parts),
    confirmed_blanks: blanks,
    confirmed_digest: blanks.length ? '0'.repeat(64) : null,
  };
  const bytes = new TextEncoder().encode(JSON.stringify(answer)).length;
  return { characters: 4096 - characters, bytes: 24000 - bytes };
}

/** 编辑中的即时预览。缺少作答配置时不能猜测题型，保存由服务端复算。 */
export function classify(units: { responses?: Response[] }[]): Schema['QuestionType'] | null {
  if (!units.length || units.some((u) => !u.responses?.length)) return null;
  const kinds = units.flatMap((u) => u.responses?.map((r) => r.kind) ?? []);
  if (kinds.every((k) => k === 'boolean')) return 'judge';
  if (kinds.every((k) => k === 'blank')) return 'fill';
  if (kinds.every((k) => k === 'single' || k === 'multiple')) return 'choice';
  return 'solution';
}

/** 对客观项按出示顺序显示字母。原始选项键不对用户展示。 */
export function answerLabel(row: Response, value?: boolean | string | string[]) {
  if (typeof value === 'boolean') return value ? '正确' : '错误';
  const choices = (row.options ?? []).flatMap((o, i) =>
    (Array.isArray(value) ? value.includes(o.key) : value === o.key)
      ? [String.fromCharCode(65 + i)]
      : [],
  );
  return choices.join('、') || '待补充';
}
