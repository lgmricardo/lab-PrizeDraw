<template>
  <div ref="container" :style="{ height: height + 'px' }" class="w-full"></div>
</template>

<script setup lang="ts">
// eslint-disable-next-line @typescript-eslint/no-explicit-any
import Plotly from 'plotly.js-dist-min';
import { onMounted, onUnmounted, ref, watch } from 'vue';

const props = withDefaults(
  defineProps<{
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    data: any[];
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    layout?: Record<string, any>;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    config?: Record<string, any>;
    height?: number;
  }>(),
  { height: 380 },
);

const container = ref<HTMLElement>();

const BASE_LAYOUT: Record<string, any> = {
  paper_bgcolor: 'transparent',
  plot_bgcolor: 'transparent',
  font: { color: '#9ca3af', family: 'ui-sans-serif, system-ui, sans-serif', size: 11 },
  margin: { t: 24, r: 16, b: 48, l: 52 },
  xaxis: {
    gridcolor: '#1f2937',
    zerolinecolor: '#374151',
    linecolor: '#374151',
    tickcolor: '#374151',
  },
  yaxis: {
    gridcolor: '#1f2937',
    zerolinecolor: '#374151',
    linecolor: '#374151',
    tickcolor: '#374151',
  },
  legend: { bgcolor: 'transparent', bordercolor: '#374151' },
  hoverlabel: {
    bgcolor: '#111827',
    bordercolor: '#374151',
    font: { color: '#f9fafb', size: 12 },
  },
};

const BASE_CONFIG: Record<string, any> = {
  responsive: true,
  displayModeBar: true,
  displaylogo: false,
  modeBarButtonsToRemove: ['select2d', 'lasso2d', 'autoScale2d'] as any,
};

function render() {
  if (!container.value || !props.data.length) return;

  const mergedLayout = deepMerge(BASE_LAYOUT, props.layout ?? {});
  const mergedConfig = { ...BASE_CONFIG, ...(props.config ?? {}) };

  Plotly.react(container.value, props.data, mergedLayout, mergedConfig);
}

function deepMerge(base: any, override: any): any {
  const result = { ...base };
  for (const key of Object.keys(override)) {
    if (override[key] && typeof override[key] === 'object' && !Array.isArray(override[key])) {
      result[key] = deepMerge(base[key] ?? {}, override[key]);
    } else {
      result[key] = override[key];
    }
  }
  return result;
}

onMounted(render);
watch(() => [props.data, props.layout, props.height], render, { deep: true });
onUnmounted(() => {
  if (container.value) Plotly.purge(container.value);
});
</script>
