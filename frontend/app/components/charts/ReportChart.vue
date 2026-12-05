<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from "vue";
import { Button } from "../ui/button";
import {
  plainLabel,
  reportLayout,
  reportTraces,
  type ReportFigure,
} from "../../lib/reports";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  figure: ReportFigure;
  language: string;
  days: number | null;
  t: Translate;
}>();
const target = ref<HTMLElement>();
const failed = ref(false);
const hidden = ref<number[]>([]);
const seriesColors = ref<string[]>([]);
const series = computed(() =>
  props.figure.data
    .map((trace, index) => ({
      index,
      label: plainLabel(trace.name),
      show: trace.showlegend !== false && Boolean(trace.name),
    }))
    .filter((item) => item.show),
);
function toggle(index: number) {
  hidden.value = hidden.value.includes(index)
    ? hidden.value.filter((value) => value !== index)
    : [...hidden.value, index];
  void draw();
}
let plotly: any;
let rendered:
  | { data: Record<string, any>[]; layout: Record<string, any>; locale: string }
  | undefined;
let observer: MutationObserver;
let resize: ResizeObserver;
let disposed = false;
let revision = 0;

async function draw() {
  const current = ++revision;
  failed.value = false;
  try {
    const loaded = await import("plotly.js-cartesian-dist-min");
    if (disposed || current !== revision) return;
    plotly = loaded.default;
    const language = props.language.toLowerCase();
    const { default: locales } = await import("plotly.js-locales");
    if (disposed || current !== revision) return;
    const locale = locales[language] ?? locales[language.split("-")[0]!];
    const localeName = locale?.name ?? language;
    if (locale) plotly.register(locale);
    const styles = getComputedStyle(target.value!);
    const color = (key: string) => styles.getPropertyValue(key).trim();
    const colors = {
      foreground: color("--foreground"),
      background: color("--card"),
      muted: color("--muted-foreground"),
      border: color("--border"),
      primary: color("--primary"),
      series: [1, 2, 3, 4, 5].map((index) => color(`--report-series-${index}`)),
    };
    const layout = reportLayout(
      props.figure,
      colors,
      target.value!.clientWidth < 600,
      props.days,
    );
    layout.showlegend = false;
    const traces = reportTraces(props.figure, colors, hidden.value);
    const palette = [colors.primary, ...colors.series];
    seriesColors.value = traces.map(
      (trace: Record<string, any>, index: number) =>
        typeof trace.line?.color === "string"
          ? trace.line.color
          : typeof trace.marker?.color === "string"
            ? trace.marker.color
            : palette[index % palette.length],
    );
    await plotly.react(target.value, traces, layout, {
      responsive: true,
      displayModeBar: false,
      locale: localeName,
    });
    rendered = { data: traces, layout, locale: localeName };
  } catch {
    if (!disposed && current === revision) failed.value = true;
  }
}
function reset() {
  void draw();
}
async function download() {
  if (!rendered) return;
  const exportTarget = document.createElement("div");
  exportTarget.style.cssText =
    "position:fixed;left:-10000px;width:1400px;height:800px";
  document.body.append(exportTarget);
  try {
    const layout = JSON.parse(JSON.stringify(rendered.layout));
    layout.title = props.figure.layout.title;
    layout.showlegend = true;
    layout.margin.t = 80;
    await plotly.newPlot(
      exportTarget,
      JSON.parse(JSON.stringify(rendered.data)),
      layout,
      { staticPlot: true, locale: rendered.locale },
    );
    await plotly.downloadImage(exportTarget, {
      format: "png",
      filename: "babybuddy-report",
      width: 1400,
      height: 800,
    });
  } catch {
    failed.value = true;
  } finally {
    plotly.purge(exportTarget);
    exportTarget.remove();
  }
}
onMounted(() => {
  observer = new MutationObserver(() => {
    void draw();
  });
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  resize = new ResizeObserver(() => {
    if (plotly && target.value) void plotly.Plots.resize(target.value);
  });
  resize.observe(target.value!);
  void draw();
});
watch(
  () => [props.figure, props.language, props.days],
  () => {
    void draw();
  },
);
onBeforeUnmount(() => {
  disposed = true;
  revision++;
  observer.disconnect();
  resize.disconnect();
  if (plotly && target.value) plotly.purge(target.value);
});
</script>
<template>
  <div class="report-chart-actions workspace-actions">
    <Button variant="ghost" @click="reset">{{ t("Reset zoom") }}</Button>
    <Button variant="outline" @click="download">{{
      t("Download chart")
    }}</Button>
  </div>
  <p v-if="failed" role="alert">
    {{ t("Unable to load data. Please try again.") }}
    <Button @click="draw">{{ t("Retry") }}</Button>
  </p>
  <div
    v-if="series.length"
    class="workspace-actions report-series"
    role="group"
    :aria-label="t('Series')"
  >
    <Button
      v-for="item in series"
      :key="item.index"
      variant="outline"
      :aria-pressed="!hidden.includes(item.index)"
      @click="toggle(item.index)"
      ><span
        class="series-dot"
        aria-hidden="true"
        :style="{ background: seriesColors[item.index] }"
      />{{ item.label }}</Button
    >
  </div>
  <div
    ref="target"
    class="report-chart"
    role="img"
    :aria-label="t('Report chart')"
  />
</template>
<style scoped>
.report-chart {
  width: 100%;
  height: 480px;
  min-width: 0;
}
.series-dot {
  width: 0.65rem;
  height: 0.65rem;
  border-radius: 50%;
  display: inline-block;
}
.report-series {
  padding: 0.75rem 0;
  flex-wrap: wrap;
}
.report-series [aria-pressed="true"] {
  background: var(--accent);
  border-color: var(--primary);
}
.report-chart-actions {
  justify-content: flex-end;
}
@media (max-width: 600px) {
  .report-chart {
    height: 440px;
  }
}
</style>
