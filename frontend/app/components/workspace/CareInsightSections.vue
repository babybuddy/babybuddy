<script setup lang="ts">
import ActivityIcon from "../ActivityIcon.vue";
export interface CareInsight {
  kind: string;
  title: string;
  paragraphs: string[];
  metrics?: { label: string; value: string; detail: string }[];
  comparison?: {
    title: string;
    status: string;
    label: string;
    lower: string;
    upper: string;
    position: number | null;
    description: string;
    source_label: string;
    source_url: string;
  } | null;
  details_label?: string;
}
withDefaults(defineProps<{ sections?: CareInsight[] }>(), {
  sections: () => [],
});
</script>
<template>
  <div v-if="sections.length" class="care-insight-grid">
    <section
      v-for="section in sections"
      :key="section.kind"
      class="workspace-panel care-infographic"
    >
      <header class="insight-heading">
        <span class="insight-icon" aria-hidden="true"
          ><ActivityIcon
            :kind="section.kind === 'feeding' ? 'feedings' : section.kind"
            :size="24"
        /></span>
        <h3>{{ section.title }}</h3>
      </header>
      <dl v-if="section.metrics?.length" class="insight-metrics">
        <div
          v-for="(metric, index) in section.metrics"
          :key="metric.label"
          :class="{ 'insight-primary': index === 0 }"
        >
          <dt>{{ metric.label }}</dt>
          <dd>{{ metric.value }}</dd>
          <small>{{ metric.detail }}</small>
        </div>
      </dl>
      <div
        v-if="section.comparison"
        class="insight-comparison"
        :data-status="section.comparison.status"
      >
        <p class="insight-eyebrow">{{ section.comparison.title }}</p>
        <strong class="insight-status">{{ section.comparison.label }}</strong>
        <template v-if="section.comparison.position !== null">
          <div class="insight-gauge" aria-hidden="true">
            <span class="insight-band" /><span
              class="insight-marker"
              :style="{ left: `${section.comparison.position}%` }"
            />
          </div>
          <div class="insight-limits">
            <span>{{ section.comparison.lower }}</span
            ><span>{{ section.comparison.upper }}</span>
          </div>
        </template>
        <p class="insight-note">{{ section.comparison.description }}</p>
        <a
          v-if="section.comparison.source_url"
          :href="section.comparison.source_url"
          target="_blank"
          rel="noopener noreferrer"
          >{{ section.comparison.source_label }} ↗</a
        >
      </div>
      <details
        v-if="section.metrics?.length && section.details_label"
        class="insight-details"
      >
        <summary>{{ section.details_label }}</summary>
        <p v-for="(paragraph, index) in section.paragraphs" :key="index">
          {{ paragraph }}
        </p>
      </details>
      <template v-else
        ><p v-for="(paragraph, index) in section.paragraphs" :key="index">
          {{ paragraph }}
        </p></template
      >
    </section>
  </div>
</template>
<style scoped>
.care-insight-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr));
  gap: 16px;
}
.care-infographic {
  overflow: hidden;
  border-top: 3px solid var(--primary);
}
.insight-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}
.insight-heading h3 {
  margin: 0;
  font-size: 1.1rem;
}
.insight-icon {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 14px;
  background: var(--accent);
  color: var(--primary);
  flex-shrink: 0;
}
.insight-metrics {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin: 0 0 22px;
}
.insight-metrics > div {
  min-width: 0;
  border-inline-start: 2px solid var(--border);
  padding-inline-start: 12px;
}
.insight-metrics .insight-primary {
  grid-column: 1 / -1;
  border: 0;
  padding: 0;
}
.insight-metrics dt,
.insight-metrics small {
  color: var(--muted-foreground);
  font-size: 0.8rem;
}
.insight-metrics dd {
  margin: 4px 0;
  font-weight: 750;
  font-size: 1.3rem;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.insight-primary dd {
  font-size: 2.6rem;
  letter-spacing: -0.04em;
  line-height: 1.15;
  color: var(--primary);
}
.insight-comparison {
  border: 1px solid var(--border);
  background: var(--muted);
  border-radius: 12px;
  padding: 16px;
}
.insight-eyebrow {
  font-size: 0.75rem;
  font-weight: 650;
  margin: 0 0 6px;
  color: var(--muted-foreground);
}
.insight-status {
  display: block;
  font-size: 0.95rem;
}
.insight-gauge {
  position: relative;
  margin: 22px 5px 10px;
  height: 9px;
  border-radius: 20px;
  background: var(--border);
  direction: ltr;
}
.insight-band {
  position: absolute;
  left: 20%;
  width: 60%;
  height: 100%;
  background: var(--primary);
  opacity: 0.55;
}
[data-status="history"] .insight-band {
  left: 0;
  width: 100%;
  border-radius: inherit;
}
.insight-marker {
  position: absolute;
  top: -4px;
  width: 6px;
  height: 17px;
  border: 2px solid var(--card);
  border-radius: 4px;
  background: var(--foreground);
  transform: translateX(-50%);
  box-shadow: 0 0 0 1px var(--foreground);
}
.insight-limits {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 0.7rem;
  font-variant-numeric: tabular-nums;
  direction: ltr;
}
.insight-note {
  font-size: 0.78rem;
  line-height: 1.55;
  margin: 12px 0 8px;
  color: var(--muted-foreground);
}
.insight-comparison a {
  font-size: 0.75rem;
  color: var(--primary);
  text-decoration: underline;
}
.insight-details {
  margin-top: 18px;
  font-size: 0.85rem;
}
.insight-details summary {
  cursor: pointer;
  color: var(--primary);
  padding: 4px 0;
  font-weight: 600;
}
.insight-details p {
  color: var(--muted-foreground);
  line-height: 1.6;
}
.insight-details summary:focus-visible,
a:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 4px;
}
@media (max-width: 400px) {
  .insight-comparison {
    padding: 12px;
  }
  .insight-primary dd {
    font-size: 2.2rem;
  }
}
</style>
