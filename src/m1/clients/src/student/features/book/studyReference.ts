import type { components } from '../../../../../contracts/generated/http/schema';
import type { Ability } from './goalProgress';
import { aspectNames } from './taskProgress';
type Schema = components['schemas'];
export type Reference = Schema['StudyReference'];
export type Intent = Schema['StudyIntent'];
export type Quote = { title: string; reference: Reference; intent?: Intent };
export type Axis = NonNullable<Schema['AbilityReference']['aspect']>;
export function abilityQuote(row: Ability, aspect?: Axis, intent?: Intent): Quote {
  return {
    title: row.item.title + (aspect ? ' · ' + aspectNames[aspect] : ''),
    reference: { kind: 'ability', item_id: row.item.item_id, task_ref: row.ref, aspect },
    intent,
  };
}
export function suggestedText({ intent, reference }: Quote) {
  const scope =
    reference.kind === 'ability' && reference.aspect
      ? '「' + aspectNames[reference.aspect] + '」'
      : '';
  switch (intent) {
    case 'explain':
      return '请给我讲一讲' + scope + '。';
    case 'practice':
      return '我想练一练' + scope + '。';
    case 'detect':
      return '我想测一测' + scope + '。';
    case 'retest':
      return '我想复测' + scope + '。';
    case 'redo':
      return '我想重做这道题。';
    default:
      return '';
  }
}
