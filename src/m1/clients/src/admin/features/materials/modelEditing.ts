/** 按任务键编辑教学关系，区分直接考查、关联知识与前置任务。 */
import { sectionOf, type BookTypes, type Node } from '../../../shared/book/editions';

export type Task = BookTypes['ModelTask'] & {
  capability_requirements: NonNullable<BookTypes['ModelTask']['capability_requirements']>;
  related_knowledge: NonNullable<BookTypes['ModelTask']['related_knowledge']>;
  prerequisites: BookTypes['TeachingDependency'][];
  reuse_nodes: string[];
  methods: BookTypes['ModelMethod'][];
};
export type Model = {
  intents?: BookTypes['TeachingIntent'][];
  retired_requirements?: Record<string, string[]>;
  knowledge: BookTypes['ModelKnowledge'][];
  tasks: Task[];
};
export type Selection = { kind: 'knowledge' | 'tasks'; key: string };
export type TaskSources = Pick<Task, 'chapter_id' | 'source_nodes' | 'reuse_nodes'>;

/** 提纲以外的教学点共用一个默认标题，折叠时用首个可定位的教材出处区分。 */
export function reviewTitle(
  title: string,
  ids: string[],
  sourceName: (id: string) => string | undefined,
) {
  if (title === '核对教学覆盖 · 教材中的其他教学内容') {
    for (const id of ids) {
      const label = sourceName(id);
      if (label) return '核对教学覆盖 · ' + label;
    }
  }
  return title;
}

/** 只展开本版已知的独立标识，保留数学环境和算式中的同名变量。 */
export function formatEvidence(text: string, labels: ReadonlyMap<string, string>) {
  const tokens = /\$\$[\s\S]*?\$\$|\$[^$\n]*\$|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\b[A-Za-z_]\w*\b/g;
  const operator = /[=+\-*/÷×<>≤≥^{}]/;
  return text.replace(tokens, (word, index: number) => {
    const label = labels.get(word);
    if (!label) return word === 'peers' ? '本版其他候选' : word;
    const left = text.slice(0, index).trimEnd().at(-1) ?? '';
    const right = text.slice(index + word.length).trimStart()[0] ?? '';
    return operator.test(left) || operator.test(right) ? word : '「' + label + '」';
  });
}

/** 核对项可能同时引用目录和多节正文。第一处可定位正文定主章节，其余章节仅作复用。 */
export function coverageSources(nodes: Node[], ids: string[]): TaskSources | undefined {
  const byId = new Map(nodes.map((node) => [node.node_id, node]));
  let result: TaskSources | undefined;
  for (const id of new Set(ids)) {
    const node = byId.get(id);
    if (
      !node?.content ||
      !Object.keys(node.content).length ||
      ['book', 'unit', 'chapter', 'section', 'heading', 'group'].includes(node.node_kind)
    )
      continue;
    const chapter = sectionOf(nodes, id);
    if (!chapter) continue;
    result ??= { chapter_id: chapter, source_nodes: [], reuse_nodes: [] };
    if (chapter === result.chapter_id) result.source_nodes.push(id);
    else result.reuse_nodes.push(id);
  }
  return result;
}

export function forEditing(model: BookTypes['TeachingModel']): Model {
  return {
    intents: model.intents,
    knowledge: model.knowledge,
    retired_requirements: model.retired_requirements,
    tasks: model.tasks.map((task) => ({
      ...task,
      capability_requirements: task.capability_requirements ?? [],
      related_knowledge: task.related_knowledge ?? [],
      prerequisites: task.prerequisites ?? [],
      methods: task.methods ?? [],
      reuse_nodes: task.reuse_nodes ?? [],
    })),
  };
}

export function commandModel(model: Model): BookTypes['CapabilityModel'] {
  return {
    intents: model.intents,
    knowledge: model.knowledge,
    tasks: model.tasks.map((task) => {
      const copy: BookTypes['ModelTask'] = { ...task };
      delete copy.methods;
      return copy;
    }),
  };
}

export function newTask(chapter: string, knowledge?: BookTypes['ModelKnowledge']): Task {
  return {
    key: crypto.randomUUID(),
    name: '',
    chapter_id: chapter,
    source_nodes: [],
    task_type: knowledge ? 'knowledge_understanding' : 'knowledge_application',
    knowledge_key: knowledge?.key ?? null,
    description: '',
    assessment_requirements: null,
    capability_requirements: [],
    expected_output: '',
    completion_conditions: '',
    insufficient_example: '',
    related_knowledge: [],
    prerequisites: [],
    reuse_nodes: [],
    methods: [],
  };
}

export function dependents(model: Model, task: Task) {
  return model.tasks.filter((t) => t.prerequisites.some((d) => d.task_key === task.key));
}

/** 只有直接考查计入知识覆盖。教学中运用的任务单独列出。 */
export function knowledgeTasks(model: Model, key: string) {
  return {
    direct: model.tasks.filter((t) => t.knowledge_key === key),
    related: model.tasks.filter((t) => t.related_knowledge.some((r) => r.knowledge_key === key)),
  };
}

/** 除自身外，凡直接或间接依赖当前任务的对象均不能反选为它的前置。 */
export function blockedPrerequisites(model: Model, task: Task) {
  const blocked = new Map<string, string>([[task.key, '不能选择自身']]);
  const queue = [task];
  for (const item of queue) {
    for (const owner of dependents(model, item)) {
      if (blocked.has(owner.key)) continue;
      blocked.set(owner.key, '会形成循环前置');
      queue.push(owner);
    }
  }
  return blocked;
}

export function removalIssue(model: Model, task: Task) {
  const refs = dependents(model, task);
  if (refs.length) return '请先调整以下任务对本项的前置引用：' + refs.map((r) => r.name).join('、');
  if (task.knowledge_key && knowledgeTasks(model, task.knowledge_key).direct.length === 1)
    return '这是该知识唯一的理解任务。请从知识详情核对一并移除的影响。';
  return '';
}

/** 单项移除永远保留知识和同组其他任务。 */
export function withoutTask(model: Model, task: Task) {
  const issue = removalIssue(model, task);
  if (issue) throw Error(issue);
  return commandModel({
    intents: model.intents,
    knowledge: model.knowledge,
    retired_requirements: model.retired_requirements,
    tasks: model.tasks.filter((t) => t.key !== task.key),
  });
}

/** 整组移除只涉及明确列出的知识及其直接考查任务，拒绝向外级联。 */
export function withoutKnowledge(model: Model, key: string) {
  const { direct, related } = knowledgeTasks(model, key);
  const removed = new Set(direct.map((t) => t.key));
  const remaining = model.tasks.filter((t) => !removed.has(t.key));
  const refs = remaining.filter(
    (t) => related.includes(t) || t.prerequisites.some((d) => removed.has(d.task_key)),
  );
  if (refs.length)
    throw Error('请先调整以下任务的关联知识或前置任务：' + refs.map((t) => t.name).join('、'));
  return commandModel({
    intents: model.intents,
    knowledge: model.knowledge.filter((k) => k.key !== key),
    retired_requirements: model.retired_requirements,
    tasks: remaining,
  });
}

type BankContent = BookTypes['BankItemView']['content'];
export function hasQuestionClip(content: BankContent, key: string) {
  return (
    content.source.kind === 'textbook' &&
    !!content.source.clips?.some(
      (c) => c.role === 'statement' || (c.role === 'unit' && c.unit_key === key),
    )
  );
}

/** 与供题服务一致，题面明确需要配图时，不能只靠修改裁图用途解除限制。 */
export function imageStatus(content: BankContent, key: string) {
  const unit = content.units?.find((u) => u.key === key);
  if (content.structured)
    return unit?.requires_source_image &&
      !content.pictures?.some((p) => (!p.unit_key || p.unit_key === key) && p.usage !== 'optional')
      ? 'required'
      : 'text';
  if (
    unit?.requires_source_image === true ||
    /如图|看图|下图|右图|左图|图中|下表|上表|如下表/.test(
      content.statement + '\n' + (unit?.prompt ?? ''),
    )
  )
    return 'required';
  if (hasQuestionClip(content, key) && unit?.requires_source_image !== false) return 'unverified';
  return 'text';
}

/** 仅检查核验所需的材料是否齐全，答案和解法是否正确由管理员判断。 */
export function approvalGaps(content: BankContent): string[] {
  const gaps = [...(content.missing_materials ?? [])];
  if (!content.structured) return ['请将公共题干和各问分开填写', ...gaps];
  if (!content.units?.length) return ['请至少添加一个设问', ...gaps];
  for (const [i, unit] of content.units.entries()) {
    const missing = [];
    if (!unit.prompt.trim()) missing.push('设问');
    if (imageStatus(content, unit.key) !== 'text') missing.push('必要配图');
    if (!unit.responses?.length) missing.push('作答项');
    if (unit.responses?.some((r) => ['blank', 'free'].includes(r.kind)) && !unit.answer?.trim())
      missing.push('参考答案');
    if (
      unit.responses?.some(
        (r) =>
          ['single', 'multiple', 'boolean'].includes(r.kind) &&
          unit.answer_key?.[r.key] === undefined,
      )
    )
      missing.push('正确答案');
    if (!unit.answer_basis?.trim()) missing.push('判定依据');
    if (!unit.solutions?.length) missing.push('参考解法');
    if (missing.length) gaps.push(`第 ${i + 1} 问缺少${missing.join('、')}`);
  }
  return gaps;
}

export function assessmentGap(item?: BookTypes['BankItemView'], key?: string) {
  if (!item || item.status !== 'approved' || item.version !== item.selected_version)
    return '此题尚不可供选。';
  if (item.content.missing_materials?.length)
    return '题目尚缺材料：' + item.content.missing_materials.join('、');
  if (key && imageStatus(item.content, key) === 'required') return '本问作答需要原图，暂不能供选。';
  if (key && imageStatus(item.content, key) === 'unverified') return '本问的原图用途待确认。';
  if (!item.content.units?.find((u) => u.key === key)?.answer_basis) return '本问尚缺判定依据。';
  return '';
}
