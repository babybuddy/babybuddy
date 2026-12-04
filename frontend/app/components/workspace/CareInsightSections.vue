<script setup lang="ts">
export interface CareInsight {
  kind: string;
  title: string;
  paragraphs: string[];
}
defineProps<{ sections: CareInsight[] }>();
</script>
<template>
  <section
    v-for="section in sections"
    :key="section.kind"
    class="workspace-panel"
  >
    <h3>{{ section.title }}</h3>
    <p v-for="(paragraph, index) in section.paragraphs" :key="index">
      {{ paragraph }}
    </p>
  </section>
</template>
