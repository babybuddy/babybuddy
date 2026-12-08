<script setup lang="ts">
import { Button } from "../ui/button";
import { interpolate, type Translate } from "../../lib/workspace";
defineProps<{ page: number; count: number; pageSize: number; t: Translate }>();
defineEmits<{ change: [page: number] }>();
</script>
<template>
  <nav class="workspace-pagination" :aria-label="t('Pagination')">
    <Button
      variant="outline"
      :disabled="page <= 1"
      @click="$emit('change', page - 1)"
      >{{ t("Previous") }}</Button
    ><span>{{
      interpolate(t("Page {page} of {pages}"), {
        page,
        pages: Math.max(1, Math.ceil(count / pageSize)),
      })
    }}</span
    ><Button
      variant="outline"
      :disabled="page * pageSize >= count"
      @click="$emit('change', page + 1)"
      >{{ t("Next") }}</Button
    >
  </nav>
</template>
