<script setup lang="ts">
import { Button } from "../ui/button";
import type { Translate } from "../../lib/workspace";
defineProps<{ busy: boolean; error: boolean; t: Translate }>();
defineEmits<{ retry: [] }>();
</script>
<template>
  <p v-if="busy" role="status" class="workspace-notice">{{ t("Loading") }}</p>
  <div v-else-if="error" role="alert" class="workspace-alert">
    <p>{{ t("Unable to load data. Please try again.") }}</p>
    <Button variant="outline" @click="$emit('retry')">{{ t("Retry") }}</Button>
  </div>
  <slot v-else />
</template>
