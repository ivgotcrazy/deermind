<script setup lang="ts">
// 树内的一条原页核对记录。选中时展开依据，并与左列原件联动。
import { useResizeObserver } from '@vueuse/core';
import { computed, ref, watch } from 'vue';
import { ElButton, ElTag } from 'element-plus';
import { pendingCheck, type SourceCheck } from './bookOutline';
const props = defineProps<{
  check: SourceCheck;
  page: string;
  nodeName?: string;
  expanded: boolean;
  editable: boolean;
  busy: boolean;
}>();
const emit = defineEmits<{
  locate: [];
  compare: [];
  reveal: [];
  close: [];
  correct: [];
  decide: [decision: 'kept' | 'reopen'];
}>();
const card = ref<HTMLElement>();
// 子树展开时可滚动区域会变大。等相应层级实际取得空间后再次定位。
useResizeObserver(
  computed(() => {
    if (!props.expanded || !card.value) return [];
    const containers: HTMLElement[] = [card.value];
    for (
      let el = card.value.parentElement;
      el && !el.classList.contains('el-tree');
      el = el.parentElement
    ) {
      if (el.classList.contains('el-tree-node__children')) containers.push(el);
    }
    return containers;
  }),
  () => {
    if (props.expanded) emit('reveal');
  },
);
const labels: Record<SourceCheck['state'], string> = {
  text: '文字已对上',
  figure: '图示已对上',
  not_required: '无需补录',
  image_only: '仅在图中可见',
  missing: '可能遗漏',
  conflict: '与原页有出入',
  unclear: '原页难辨',
  unchecked: '依据待核实',
};
const status = computed(() =>
  props.check.resolution === 'resolved'
    ? '已校正'
    : props.check.resolution === 'kept'
      ? '已保留'
      : labels[props.check.state],
);
const showSource = ref(false);
watch(
  () => [props.check.key, props.expanded],
  () => {
    showSource.value = false;
  },
);
</script>
<template>
  <article
    ref="card"
    class="tree-check"
    :class="{ opened: expanded }"
    :data-check-key="check.key"
    @click.stop
    @keydown.enter.stop
    @keydown.space.stop
  >
    <ElButton
      class="check-toggle"
      text
      :aria-expanded="expanded"
      @click="expanded ? emit('close') : emit('locate')"
    >
      <span class="subject">{{ check.subject }}</span>
      <ElTag size="small" effect="plain" :type="pendingCheck(check) ? 'warning' : 'info'">{{
        status
      }}</ElTag>
    </ElButton>
    <div v-if="expanded" class="check-detail">
      <p class="location">{{ page }} · {{ nodeName || '未定位到节点' }}</p>
      <section v-if="check.evidence" class="finding">
        <h4>{{ pendingCheck(check) ? '可能的问题' : '核对结果' }}</h4>
        <p>{{ check.evidence }}</p>
      </section>
      <section v-if="pendingCheck(check)" class="instruction">
        <h4>请核对</h4>
        <p>
          {{
            check.figure_box && check.evidence.startsWith('现有裁图可能截断原图')
              ? '对照橙色虚线，检查蓝框内是否保留了完整的条件、图示和推导。若只少了装饰，可标记原内容正确。'
              : check.instruction ||
                '对照' + check.location + '，检查「' + check.subject + '」的内容。'
          }}
        </p>
      </section>
      <ElButton
        class="source-toggle"
        link
        :aria-expanded="showSource"
        @click="showSource = !showSource"
      >
        <span aria-hidden="true">{{ showSource ? '▾' : '▸' }}</span>
        {{ showSource ? '收起原页依据' : '展开原页依据' }}
      </ElButton>
      <dl v-if="showSource" class="source-notes">
        <template v-if="check.location"
          ><dt>原页位置</dt>
          <dd>{{ check.location }}</dd></template
        >
        <dt>对照内容</dt>
        <dd>{{ check.fact }}</dd>
      </dl>
      <div class="actions">
        <ElButton
          v-if="editable && pendingCheck(check)"
          type="primary"
          size="small"
          :disabled="busy"
          @click="emit('correct')"
          >{{ nodeName ? '编辑节点' : '补内容节点' }}</ElButton
        >
        <ElButton size="small" @click="emit('compare')">对照原页</ElButton>
        <ElButton
          v-if="editable && pendingCheck(check)"
          link
          :disabled="busy"
          @click="emit('decide', 'kept')"
          >标记原内容正确</ElButton
        >
        <ElButton
          v-if="editable && check.resolution"
          link
          :disabled="busy"
          @click="emit('decide', 'reopen')"
          >重新核对</ElButton
        >
      </div>
    </div>
  </article>
</template>
<style scoped>
.tree-check {
  flex: 1;
  min-width: 0;
  white-space: normal;
  color: var(--el-text-color-primary);
  container-type: inline-size;
}
.opened {
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-bg-color);
  margin: 4px 6px 8px 0;
  overflow: hidden;
}
.check-toggle.el-button {
  display: flex;
  justify-content: flex-start;
  width: 100%;
  padding: 6px 8px;
  height: auto;
  min-height: 32px;
  white-space: normal;
  text-align: left;
}
.check-toggle :deep(> span) {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.opened .check-toggle {
  padding: 12px 14px 2px;
}
.subject {
  min-width: 0;
  overflow-wrap: anywhere;
  font-size: 13px;
  line-height: 1.5;
}
.opened .subject {
  font-size: 14px;
  font-weight: 650;
}
.check-detail {
  padding: 0 14px 12px;
  font-size: 13px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.check-detail p,
.check-detail h4 {
  margin: 0;
}
.location {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.finding {
  margin: 14px 0 10px;
}
.check-detail h4 {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-regular);
  margin-bottom: 3px;
}
.finding p {
  font-weight: 500;
}
.instruction {
  background: var(--el-fill-color-light);
  border-radius: 4px;
  padding: 8px 10px;
}
.source-toggle.el-button {
  margin-top: 8px;
  color: var(--el-text-color-regular);
  font-size: 12px;
}
.source-notes {
  margin: 4px 0 0;
  padding: 6px 10px;
  border-left: 2px solid var(--el-border-color);
}
.source-notes dt {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.source-notes dd {
  margin: 0 0 4px;
}
.actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--el-border-color-lighter);
}
.actions .el-button {
  margin: 0;
}
@container (max-width:270px) {
  .check-detail {
    padding-inline: 10px;
  }
  .opened .check-toggle {
    padding-inline: 10px;
  }
  .actions {
    row-gap: 6px;
  }
  .actions .el-button.is-link {
    font-size: 12px;
  }
}
</style>
