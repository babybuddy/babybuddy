<script setup lang="ts">
import { computed, ref } from "vue";
import { useResource } from "../../composables/useResource";
import { formatDuration } from "../../lib/activityCharts";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import CareInsightSections, {
  type CareInsight,
} from "./CareInsightSections.vue";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
interface Quantity {
  value: number;
  unit: string;
}
interface Food {
  name: string;
  uses: number;
  days_used: number;
  last_day: string;
  rating: number | null;
  rating_count: number;
  volume: Quantity | null;
  weight: Quantity | null;
}
interface Summary {
  insights?: CareInsight[];
  start: string;
  end: string;
  count: number;
  active_days: number;
  breast_count: number;
  breast_seconds: number;
  volume: Quantity | null;
  weight: Quantity | null;
  unspecified_count: number;
  food_count: number;
  foods: Food[];
  leaders: Record<string, string[]>;
}
const props = defineProps<{
  request: Request;
  childId: string;
  day?: string;
  refreshKey: string | number;
  language: string;
  t: Translate;
  compact?: boolean;
}>();
const days = ref(30),
  endDate = ref("");
const { data, busy, error, reload } = useResource(
  () =>
    [
      props.childId,
      props.day,
      props.refreshKey,
      props.language,
      days.value,
      endDate.value,
    ].join("|"),
  () =>
    props.childId
      ? props.request<Summary>(
          `feeding-summary?child_id=${encodeURIComponent(props.childId)}&days=${props.day ? 1 : days.value}${props.day || endDate.value ? "&end_date=" + encodeURIComponent(props.day || endDate.value) : ""}`,
        )
      : Promise.resolve(null),
);
const number = (value: number, digits = 6) =>
  new Intl.NumberFormat(props.language, {
    maximumFractionDigits: digits,
  }).format(value);
const quantity = (value: Quantity | null) =>
  value ? `${number(value.value)} ${value.unit}` : props.t("Not recorded");
const foods = computed(() =>
  props.compact ? data.value?.foods.slice(0, 5) : data.value?.foods,
);
const leaderLabels: Record<string, string> = {
  uses: "Most frequent food",
  rating: "Highest rated food",
  weight: "Largest recorded weight",
  volume: "Largest recorded volume",
};
const leaders = computed(() =>
  Object.entries(data.value?.leaders ?? {})
    .filter(
      ([metric, names]) =>
        names.length && (!props.compact || ["uses", "rating"].includes(metric)),
    )
    .map(([metric, names]) => ({
      metric,
      names,
      foods: data.value!.foods.filter((food) => names.includes(food.name)),
    })),
);
const leaderValue = (food: Food, metric: string) =>
  metric === "uses"
    ? props
        .t("Recorded meals: %(count)s")
        .replace("%(count)s", number(food.uses))
    : metric === "rating"
      ? `${number(food.rating!, 1)}/5 · ${props.t("Ratings: %(count)s").replace("%(count)s", number(food.rating_count))}`
      : quantity(food[metric as "volume" | "weight"]);
</script>
<template>
  <CareInsightSections
    v-if="!compact && data?.insights?.length"
    :sections="data.insights"
  />
  <section
    class="workspace-panel feeding-summary"
    :aria-label="t('Food and feeding summary')"
  >
    <header class="workspace-toolbar">
      <div>
        <h2>
          <ActivityIcon kind="feedings" :size="22" />{{
            t("Food and feeding summary")
          }}
        </h2>
        <p v-if="data" class="workspace-muted">
          {{ localDate(data.start, language, "UTC") }} —
          {{ localDate(data.end, language, "UTC") }}
        </p>
      </div>
      <div v-if="!day" class="feeding-filters">
        <div role="group" :aria-label="t('Period')">
          <button
            v-for="period in [7, 30, 90]"
            :key="period"
            type="button"
            :aria-pressed="days === period"
            @click="days = period"
          >
            {{ t("%(days)s days").replace("%(days)s", number(period)) }}
          </button>
        </div>
        <label
          >{{ t("End date")
          }}<input
            type="date"
            :value="endDate || data?.end"
            @change="endDate = ($event.target as HTMLInputElement).value"
        /></label>
      </div>
    </header>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data">
        <p v-if="!data.count && !data.breast_seconds" class="workspace-empty">
          {{ t("No feedings recorded in this period.") }}
        </p>
        <template v-else>
          <dl class="feeding-metrics">
            <div>
              <dt>{{ t("Feedings started in the period") }}</dt>
              <dd>{{ number(data.count) }}</dd>
            </div>
            <div>
              <dt>{{ t("Different foods") }}</dt>
              <dd>{{ number(data.food_count) }}</dd>
            </div>
            <div>
              <dt>{{ t("Breastfeeding time") }}</dt>
              <dd>
                {{
                  data.breast_count || data.breast_seconds
                    ? formatDuration(data.breast_seconds * 1000, language)
                    : t("Not recorded")
                }}
              </dd>
            </div>
            <div>
              <dt>{{ t("Recorded volume") }}</dt>
              <dd>{{ quantity(data.volume) }}</dd>
            </div>
            <div>
              <dt>{{ t("Recorded weight") }}</dt>
              <dd>{{ quantity(data.weight) }}</dd>
            </div>
          </dl>
          <p v-if="data.unspecified_count" class="workspace-muted">
            {{ t("Amounts with unknown units are excluded from totals.") }}
          </p>
          <div v-if="leaders.length" class="feeding-leaders">
            <section v-for="leader in leaders" :key="leader.metric">
              <h3>{{ t(leaderLabels[leader.metric]!) }}</h3>
              <p v-if="leader.names.length > 1" class="workspace-muted">
                {{ t("Tied results") }}
              </p>
              <ul>
                <li v-for="food in leader.foods.slice(0, 3)" :key="food.name">
                  <strong>{{ food.name }}</strong
                  ><span>{{ leaderValue(food, leader.metric) }}</span>
                </li>
              </ul>
              <p v-if="leader.names.length > 3" class="workspace-muted">
                {{
                  t("Other tied foods: %(count)s").replace(
                    "%(count)s",
                    number(leader.names.length - 3),
                  )
                }}
              </p>
            </section>
          </div>
          <div
            v-if="foods?.length"
            class="food-summary-table"
            role="region"
            :aria-label="t('Foods in this period')"
            tabindex="0"
          >
            <table>
              <thead>
                <tr>
                  <th>{{ t("Food item") }}</th>
                  <th>{{ t("Uses / days") }}</th>
                  <th>{{ t("Recorded quantity") }}</th>
                  <th>{{ t("Average rating") }}</th>
                  <th v-if="!compact">{{ t("Last recorded") }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="food in foods" :key="food.name">
                  <th scope="row">{{ food.name }}</th>
                  <td>
                    {{ number(food.uses) }} / {{ number(food.days_used) }}
                  </td>
                  <td>
                    <span v-if="food.volume">{{ quantity(food.volume) }}</span
                    ><span v-if="food.weight">{{ quantity(food.weight) }}</span
                    ><span v-if="!food.volume && !food.weight">{{
                      t("Not recorded")
                    }}</span>
                  </td>
                  <td>
                    <template v-if="food.rating !== null"
                      ><strong>{{ number(food.rating, 1) }}/5</strong
                      ><small>{{
                        t("Ratings: %(count)s").replace(
                          "%(count)s",
                          number(food.rating_count),
                        )
                      }}</small></template
                    ><span v-else>{{ t("Not rated") }}</span>
                  </td>
                  <td v-if="!compact">
                    {{ localDate(food.last_day, language, "UTC") }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="feeding-note workspace-muted">
            {{
              t(
                "Quantities describe recorded amounts, not confirmed consumption. Ratings reflect the observations entered by caregivers.",
              )
            }}
          </p>
        </template>
        <a v-if="compact" href="#/reports/feeding-foods">{{
          t("View feeding reports")
        }}</a>
      </template>
    </AsyncState>
  </section>
</template>
<style scoped>
.feeding-summary {
  margin-block: 1rem;
  min-width: 0;
}
h2 {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  font-size: 1.1rem;
}
header p {
  margin: 0.35rem 0 0;
  font-size: 0.85rem;
}
.feeding-filters {
  display: flex;
  gap: 0.75rem;
  align-items: end;
  flex-wrap: wrap;
}
.feeding-filters [role="group"] {
  display: flex;
  gap: 0.25rem;
}
.feeding-filters button {
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  padding: 0.5rem 0.65rem;
  background: var(--card);
  color: var(--foreground);
}
.feeding-filters button[aria-pressed="true"] {
  background: var(--accent);
  border-color: var(--primary);
  color: var(--primary);
}
.feeding-filters label {
  display: grid;
  gap: 0.2rem;
  font-size: 0.8rem;
}
.feeding-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(125px, 1fr));
  gap: 0.75rem;
  margin: 1rem 0;
}
.feeding-metrics > div {
  background: var(--muted);
  border-radius: 0.65rem;
  padding: 0.8rem;
}
dt {
  color: var(--muted-foreground);
  font-size: 0.8rem;
  line-height: 1.4;
}
dd {
  margin: 0.35rem 0 0;
  font-size: 1.35rem;
  font-weight: 650;
  color: var(--foreground);
}
.food-summary-table {
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 0.65rem;
}
table {
  width: 100%;
  border-collapse: collapse;
  text-align: start;
  font-size: 0.9rem;
}
th,
td {
  padding: 0.65rem 0.75rem;
  text-align: start;
  border-bottom: 1px solid var(--border);
}
thead {
  background: var(--muted);
  color: var(--muted-foreground);
}
tbody th {
  overflow-wrap: anywhere;
  min-width: 6rem;
}
td span,
td small {
  display: block;
}
td small {
  color: var(--muted-foreground);
  font-size: 0.75rem;
}
.feeding-leaders {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 0.75rem;
  margin: 1rem 0;
}
.feeding-leaders section {
  border: 1px solid var(--border);
  border-radius: 0.65rem;
  padding: 0.8rem;
}
.feeding-leaders h3 {
  margin: 0 0 0.5rem;
  font-size: 0.85rem;
  color: var(--primary);
}
.feeding-leaders p {
  margin: 0.25rem 0;
  font-size: 0.75rem;
}
.feeding-leaders ul {
  list-style: none;
  padding: 0;
  margin: 0;
}
.feeding-leaders li {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  margin-top: 0.35rem;
}
.feeding-leaders li span {
  font-size: 0.8rem;
  color: var(--muted-foreground);
}
.feeding-note {
  font-size: 0.8rem;
  line-height: 1.5;
  margin: 0.75rem 0;
}
button:focus-visible,
.food-summary-table:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
button:hover {
  background: var(--accent);
}
@media (max-width: 600px) {
  .feeding-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .feeding-filters {
    margin-top: 0.75rem;
  }
  th,
  td {
    padding: 0.55rem;
  }
  .food-summary-table table {
    min-width: 460px;
  }
}
</style>
