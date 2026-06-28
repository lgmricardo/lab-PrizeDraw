<template>
  <div class="space-y-4">
    <div class="card border-dashed text-center py-12">
      <p class="text-4xl mb-3">{{ icon }}</p>
      <h2 class="text-lg font-semibold text-white mb-1">{{ title }}</h2>
      <p class="text-gray-400 text-sm max-w-md mx-auto">{{ description }}</p>
      <div class="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-800 text-gray-400 text-xs">
        Disponível na {{ phase }}
      </div>
    </div>

    <div class="card border-brand-900/30 bg-brand-950/10">
      <h3 class="text-brand-400 font-semibold text-sm mb-2">O que será implementado</h3>
      <ul class="space-y-1.5">
        <li v-for="item in roadmap" :key="item" class="text-sm text-gray-400 flex items-start gap-2">
          <span class="text-gray-600 mt-0.5">○</span>
          {{ item }}
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  icon: string;
  title: string;
  description: string;
  phase: string;
  roadmap: string[];
}>();
</script>
