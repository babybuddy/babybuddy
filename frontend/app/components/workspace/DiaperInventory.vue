<script setup lang="ts">
import { ref, watch } from "vue";
import { useResource } from "../../composables/useResource";
import { useAutoRefresh } from "../../composables/useAutoRefresh";
import { useMutation } from "../../composables/useMutation";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
import PushPreferences from "./PushPreferences.vue";
interface Inventory {
  current_size: string | null;
  available: number;
  balance: number;
  alert_days: number;
  daily_average: number | null;
  days_remaining: number | null;
  estimated_end: string | null;
  alert_message: string;
  status: string;
  sample_days: number;
  sample_records: number;
  empty_days: number;
  can_configure: boolean;
  can_adjust: boolean;
  time_zone: string;
  sizes: { id: string; label: string; balance: number }[];
  history: { size: string; changed_at: string }[];
}
const props = defineProps<{
  childId: string;
  request: Request;
  t: Translate;
  language: string;
  refreshKey?: unknown;
}>();
const path = () =>
  `children/${encodeURIComponent(props.childId)}/diaper-inventory`;
const { data, busy, error, reload } = useResource(
  () => props.childId + JSON.stringify(props.refreshKey),
  () => props.request<Inventory>(path()),
  true,
);
useAutoRefresh(() => 60, reload);
const size = ref("size_03"),
  stockSize = ref("size_03"),
  alertDays = ref(3),
  quantity = ref(1),
  operation = ref("add"),
  note = ref("");
watch(
  () => data.value?.current_size,
  (value) => {
    if (value) size.value = stockSize.value = value;
  },
);
watch(
  () => data.value?.alert_days,
  (value) => {
    if (value !== undefined) alertDays.value = value;
  },
);
const { saving, errors, run } = useMutation(props.t);
const number = (value: number | null) =>
  value === null
    ? "—"
    : new Intl.NumberFormat(props.language, {
        maximumFractionDigits: 1,
      }).format(value);
const label = (id: string | null) =>
  data.value?.sizes.find((item) => item.id === id)?.label ?? "—";
const days = (value: number | null) =>
  value === null
    ? "—"
    : new Intl.NumberFormat(props.language, {
        style: "unit",
        unit: "day",
        unitDisplay: "long",
        maximumFractionDigits: 1,
      }).format(value);
async function configure() {
  await run(
    () =>
      props.request(path() + "/profile", {
        size: size.value,
        alert_days: alertDays.value,
      }),
    reload,
  );
}
async function adjust() {
  await run(
    () =>
      props.request(path() + "/stock", {
        size: stockSize.value,
        quantity: quantity.value,
        operation: operation.value,
        note: note.value,
      }),
    reload,
  );
}
</script>
<template>
  <section class="workspace-panel">
    <h2><ActivityIcon kind="changes" /> {{ t("Diaper inventory") }}</h2>
    <AsyncState :busy="busy && !data" :error="error" :t="t" @retry="reload">
      <template v-if="data">
        <p v-if="data.status === 'unconfigured'">
          {{ t("Choose the current size to start tracking stock.") }}
        </p>
        <p
          v-else-if="data.status === 'empty'"
          role="status"
          class="font-semibold text-destructive"
        >
          {{ t("Diaper stock is empty.") }}
        </p>
        <p
          v-else-if="data.status === 'low'"
          role="status"
          class="font-semibold"
        >
          {{ t("Low diaper stock") }}
        </p>
        <p v-if="data.alert_message" role="status">{{ data.alert_message }}</p>
        <dl class="grid grid-cols-2 gap-4 py-4 sm:grid-cols-4">
          <div>
            <dt>{{ t("Current size") }}</dt>
            <dd class="inventory-number">{{ label(data.current_size) }}</dd>
          </div>
          <div>
            <dt>{{ t("Available diapers") }}</dt>
            <dd class="inventory-number">{{ number(data.available) }}</dd>
          </div>
          <div>
            <dt>{{ t("Average daily consumption") }}</dt>
            <dd class="inventory-number">{{ number(data.daily_average) }}</dd>
          </div>
          <div>
            <dt>{{ t("Estimated stock duration") }}</dt>
            <dd class="inventory-number">{{ days(data.days_remaining) }}</dd>
          </div>
        </dl>
        <p>
          {{ t("Estimated depletion date") }}:
          {{
            data.estimated_end
              ? new Intl.DateTimeFormat(language, {
                  timeZone: data.time_zone,
                  dateStyle: "long",
                }).format(new Date(data.estimated_end))
              : "—"
          }}
        </p>
        <p v-if="data.balance < 0" role="status">
          {{ t("Stock needs reconciliation.") }} {{ t("Book balance") }}:
          {{ number(data.balance) }}
        </p>
        <details class="mt-4">
          <summary>{{ t("Stock by size") }}</summary>
          <p>
            {{
              t(
                "Brazilian size labels. Fit and international equivalents vary by manufacturer.",
              )
            }}
          </p>
          <ul class="grid grid-cols-2 gap-2 py-3 sm:grid-cols-4">
            <li v-for="item in data.sizes" :key="item.id">
              {{ item.label }}: {{ number(item.balance) }}
            </li>
          </ul>
          <form
            v-if="data.can_adjust"
            class="grid gap-3"
            @submit.prevent="adjust"
          >
            <label
              >{{ t("Diaper size")
              }}<select v-model="stockSize">
                <option
                  v-for="item in data.sizes"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.label }}
                </option>
              </select></label
            >
            <label
              >{{ t("Stock operation")
              }}<select v-model="operation">
                <option value="add">{{ t("Add diapers") }}</option>
                <option value="set">{{ t("Correct stock total") }}</option>
              </select></label
            >
            <label
              >{{ t("Quantity")
              }}<input
                v-model.number="quantity"
                type="number"
                :min="operation === 'add' ? 1 : 0"
                max="1000000"
                step="1"
                required
            /></label>
            <label
              >{{ t("Correction reason")
              }}<input
                v-model="note"
                :required="operation === 'set'"
                maxlength="255"
            /></label>
            <Button :disabled="saving">{{ t("Save stock") }}</Button>
          </form>
        </details>
        <details class="mt-4">
          <summary>{{ t("Diaper size and alerts") }}</summary>
          <form
            v-if="data.can_configure"
            class="grid gap-3 py-3"
            @submit.prevent="configure"
          >
            <label
              >{{ t("Current size")
              }}<select v-model="size">
                <option
                  v-for="item in data.sizes"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.label }}
                </option>
              </select></label
            >
            <label
              >{{ t("Alert lead time (days)")
              }}<input
                v-model.number="alertDays"
                type="number"
                min="0"
                max="365"
                step="1"
                required
            /></label>
            <Button :disabled="saving">{{
              t("Save diaper preferences")
            }}</Button>
          </form>
          <h3>{{ t("Size history") }}</h3>
          <ul>
            <li v-for="(item, index) in data.history" :key="index">
              {{ label(item.size) }} ·
              {{ localDate(item.changed_at, language, data.time_zone) }}
            </li>
          </ul>
          <PushPreferences :request="request" :t="t" />
        </details>
      </template>
    </AsyncState>
    <p
      v-for="message in Object.values(errors).flat()"
      :key="message"
      role="alert"
    >
      {{ message }}
    </p>
  </section>
</template>

<style scoped>
h2 {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.inventory-number {
  font-size: 1.8rem;
  font-weight: 700;
  line-height: 1.25;
  margin: 0.35rem 0 0;
}
</style>
