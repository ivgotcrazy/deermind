/** 为任务编辑器补齐空集合，写命令仅提交任务定义、评估要求和必备先修。 */
import { sectionOf, type BookTypes, type Node } from '../../../shared/book/editions';

export type Task = BookTypes['ModelTask'] & {
  requirements: NonNullable<BookTypes['ModelTask']['requirements']>;
  prerequisites: BookTypes['TeachingDependency'][];
  reuse_nodes: string[];
  methods: BookTypes['ModelMethod'][];
};
export type Model = {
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
    knowledge: model.knowledge,
    tasks: model.tasks.map((task) => ({
      ...task,
      requirements: task.requirements ?? [],
      prerequisites: task.prerequisites ?? [],
      methods: task.methods ?? [],
      reuse_nodes: task.reuse_nodes ?? [],
    })),
  };
}

export function commandModel(model: Model): BookTypes['CapabilityModel'] {
  return {
    knowledge: model.knowledge,
    tasks: model.tasks.map((task) => {
      const copy: BookTypes['ModelTask'] = { ...task };
      if (task.requirements.length && task.expected_output === task.completion_conditions)
        copy.expected_output = '';
      delete copy.methods;
      return copy;
    }),
  };
}

export function newTask(chapter: string, knowledge?: BookTypes['ModelKnowledge']): Task {
  return {
    key: crypto.randomUUID(),
    name: knowledge ? '掌握' + knowledge.name : '',
    chapter_id: chapter,
    source_nodes: [],
    task_type: knowledge ? 'knowledge' : 'composite',
    knowledge_key: knowledge?.key ?? null,
    description: '',
    assessment_requirements: null,
    requirements: [],
    expected_output: '',
    completion_conditions: '',
    insufficient_example: '',
    prerequisites: [],
    reuse_nodes: [],
    methods: [],
  };
}

export function dependents(model: Model, task: Task) {
  return model.tasks.filter((t) => t.prerequisites.some((d) => d.task_key === task.key));
}

/** 删除知识任务时，配对知识一起移出；已有先修引用须先由管理员调整。 */
export function withoutTask(model: Model, task: Task) {
  const refs = dependents(model, task);
  if (refs.length)
    throw Error('请先调整引用本任务的先修关系：' + refs.map((r) => r.name).join('、'));
  return commandModel({
    knowledge: model.knowledge.filter((k) => k.key !== task.knowledge_key),
    tasks: model.tasks.filter((t) => t.key !== task.key),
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

/** 审核供选与评价资格分开判断。纯文字教材题可先供练习，评价另需对应判据。 */
export function approvalGap(content: BookTypes['BankItemView']['content']) {
  if (content.missing_materials?.length) return '请先补齐缺失的材料。';
  const presentable = (content.units ?? []).filter((u) => imageStatus(content, u.key) === 'text');
  if (!presentable.length) {
    if (content.units?.some((u) => imageStatus(content, u.key) === 'unverified'))
      return '打开「修订题目」，对照学生题面确认教材原图的用途。';
    return '本题每个小问都依赖未呈现的图表，当前学生题卡无法完整出题。';
  }
  if (content.source.kind === 'textbook' || presentable.some((u) => u.answer_basis?.trim()))
    return '';
  return content.units?.length === 1
    ? '请在「修订题目」中补充这道题的答案或判定依据。'
    : '请在「修订题目」中为至少一个可完整展示的小问补充答案或判定依据。';
}

export function assessmentGap(item?: BookTypes['BankItemView'], key?: string) {
  if (!item || item.status !== 'approved' || item.version !== item.selected_version)
    return '此题目版本尚不可供选。';
  if (item.content.missing_materials?.length)
    return '题目尚缺材料：' + item.content.missing_materials.join('、');
  if (key && imageStatus(item.content, key) === 'required') return '本问作答需要原图，暂不能供选。';
  if (key && imageStatus(item.content, key) === 'unverified') return '本问的原图用途待确认。';
  if (!item.content.units?.find((u) => u.key === key)?.answer_basis) return '本问尚缺判定依据。';
  return '';
}
