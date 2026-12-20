/** 工作台按目录导航；一道题的原解、算式和图保留在同一份详情里。 */
import {
  nodeKinds,
  outline,
  type Node,
  type Edition,
  type BookTypes,
} from '../../../shared/book/editions';

export type BookRow = {
  id: string;
  node: Node;
  label: string;
  kind: string;
  directory: boolean;
  children: BookRow[];
};
export type PageClip = { page_id: string; box: [number, number, number, number] };

// 独立核对提供的是参照，不能用它初始化或覆盖节点截图。
export function referenceClip(check?: SourceCheck): PageClip | undefined {
  if (!check?.figure_box || check.figure_box.length !== 4) return;
  return { page_id: check.page_id, box: check.figure_box as PageClip['box'] };
}

export function sourceClip(node: Node): PageClip | undefined {
  const clip = node.content?.source_clip;
  if (!clip || typeof clip !== 'object' || Array.isArray(clip)) return;
  const { page_id, box } = clip as Record<string, unknown>;
  if (
    typeof page_id !== 'string' ||
    !node.covered_page_ids.includes(page_id) ||
    !Array.isArray(box) ||
    box.length !== 4 ||
    !box.every(
      (v): v is number => typeof v === 'number' && Number.isInteger(v) && v >= 0 && v <= 1000,
    )
  )
    return;
  const bounds = box as PageClip['box'];
  if (bounds[0] >= bounds[2] || bounds[1] >= bounds[3]) return;
  return { page_id, box: bounds };
}

export function bookOutline(nodes: Node[]) {
  const roots: BookRow[] = [],
    byId = new Map<string, BookRow>();
  for (const { node, title } of outline(nodes)) {
    const text = typeof node.content?.text === 'string' ? node.content.text.trim() : '';
    const directory =
      ['book', 'unit', 'chapter', 'section', 'group'].includes(node.node_kind) ||
      (node.node_kind === 'exercise' &&
        /^(练一练|巩固与应用|随堂练习|练习[一二三四五六七八九十\d]*)$/.test(text));
    const parent = node.parent_id ? byId.get(node.parent_id) : undefined;
    const number =
      parent?.directory && node.node_kind === 'subquestion' && text.match(/^\s*(\d+)[.．、]\s*/);
    const words = number ? text.slice(number[0].length) : text;
    const stored = node.content?.short_title;
    const role = node.content?.teaching_role;
    const kind =
      role === 'principle'
        ? '原理讲解'
        : role === 'open_question'
          ? '开放提问'
          : nodeKinds[node.node_kind];
    const source = directory ? title : words;
    // 旧版缺少短标题时只取完整短句；长题不会再用半句话充当名称。
    const clause = source
      .split(/[。！？；，\n]/u)
      .map((part) => part.trim())
      .find((part) => part.length >= 4 && part.length <= 24);
    const label =
      typeof stored === 'string' && stored.trim()
        ? stored.trim()
        : source && source.length <= 26
          ? source
          : clause ||
            (parent ? parent.label + ' · ' + kind + ' ' + (parent.children.length + 1) : '全书');
    const row: BookRow = {
      id: node.node_id,
      node,
      kind,
      label,
      directory,
      children: [],
    };
    byId.set(row.id, row);
    (parent?.children ?? roots).push(row);
  }
  for (const row of byId.values()) {
    if (row.node.node_kind === 'book' && !row.node.content?.short_title) row.label = '教材目录';
  }
  return { roots, byId };
}

export type SourceCheck = BookTypes['SourceCheck'];
export const pendingCheck = (c: SourceCheck) =>
  !c.resolution && !['text', 'figure', 'not_required'].includes(c.state);

/** 无节点的疑点仅定位到原页。若一页跨节，退回共同的章或单元。 */
export function checkAnchor(nodes: Node[], check: SourceCheck): Node | undefined {
  const exact = nodes.find((n) => n.node_id === check.node_id);
  if (exact) return exact;
  for (const kind of ['section', 'chapter', 'unit', 'book']) {
    const matches = nodes.filter(
      (n) => n.node_kind === kind && n.covered_page_ids.includes(check.page_id),
    );
    if (matches.length === 1) return matches[0];
  }
  return nodes.find((n) => !n.parent_id);
}

export type ReviewRow = {
  id: string;
  row?: BookRow;
  check?: SourceCheck;
  label: string;
  children: ReviewRow[];
  pending: SourceCheck[];
};

/** 核对项与内容共用导航。题内细节归到可见题目，精确节点在展开的核对项中标出。 */
export function reviewOutline(
  roots: BookRow[],
  edition: Edition,
  records: boolean,
  active: string,
) {
  const owner = new Map<string, ReviewRow>();
  function visit(row: BookRow, containing?: ReviewRow): ReviewRow {
    const nav: ReviewRow = containing ?? {
      id: row.id,
      row,
      label: row.label,
      children: [],
      pending: [],
    };
    owner.set(row.id, nav);
    for (const child of row.children) {
      if (row.directory && !containing) nav.children.push(visit(child));
      else visit(child, nav);
    }
    return nav;
  }
  const result = roots.map((r) => visit(r));
  for (const check of edition.source_checks ?? []) {
    const id =
      check.node_id && owner.has(check.node_id)
        ? check.node_id
        : checkAnchor(edition.nodes, check)?.node_id;
    const anchor = id && owner.get(id);
    if (!anchor || (!pendingCheck(check) && !records && check.key !== active)) continue;
    const pending = pendingCheck(check) ? [check] : [];
    anchor.children.push({
      id: 'check:' + check.key,
      label: check.subject,
      check,
      children: [],
      pending,
    });
  }
  function collect(nav: ReviewRow): SourceCheck[] {
    if (!nav.check) nav.pending = nav.children.flatMap(collect);
    return nav.pending;
  }
  result.forEach(collect);
  return result;
}

/** 详情沿教材顺序遍历，解法内部的图、算式仍保留原有层级。 */
export function detailParts(root: BookRow) {
  const parts: { row: BookRow; depth: number; heading: string }[] = [];
  function visit(parent: BookRow, depth: number) {
    let method = 0;
    for (const row of parent.children) {
      const heading = row.node.node_kind === 'solution' ? '解法 ' + ++method : row.kind;
      parts.push({ row, depth, heading });
      visit(row, depth + 1);
    }
  }
  visit(root, 0);
  return parts;
}
