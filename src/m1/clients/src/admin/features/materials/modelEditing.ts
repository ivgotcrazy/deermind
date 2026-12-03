/** 为任务编辑器补齐空集合，写命令仅提交能力、必备先修和配题。 */
import type { BookTypes } from '../../../shared/book/editions';

export type Task = BookTypes['ModelTask'] & {
  prerequisites: BookTypes['TeachingDependency'][];
  reuse_nodes: string[];
  methods: BookTypes['ModelMethod'][];
};
export type Model = {
  knowledge: BookTypes['ModelKnowledge'][];
  tasks: Task[];
  item_links: BookTypes['BankTaskAssignment'][];
};
export type Selection = { kind: 'knowledge' | 'tasks'; key: string };

export function forEditing(model: BookTypes['TeachingModel']): Model {
  return {
    ...model,
    item_links: model.item_links ?? [],
    tasks: model.tasks.map((task) => ({
      ...task,
      prerequisites: task.prerequisites ?? [],
      methods: task.methods ?? [],
      reuse_nodes: task.reuse_nodes ?? [],
    })),
  };
}

export function commandModel(model: Model): BookTypes['CapabilityModel'] {
  return {
    ...model,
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
    name: knowledge ? '掌握' + knowledge.name : '',
    chapter_id: chapter,
    source_nodes: [],
    task_type: knowledge ? 'knowledge' : 'composite',
    knowledge_key: knowledge?.key ?? null,
    description: '',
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

/** 删除知识任务时，配对知识和配题一起移出；已有先修引用须先由管理员调整。 */
export function withoutTask(model: Model, task: Task) {
  const refs = dependents(model, task);
  if (refs.length)
    throw Error('请先调整引用本任务的先修关系：' + refs.map((r) => r.name).join('、'));
  return commandModel({
    item_links: model.item_links.filter((link) => link.task_key !== task.key),
    knowledge: model.knowledge.filter((k) => k.key !== task.knowledge_key),
    tasks: model.tasks.filter((t) => t.key !== task.key),
  });
}
