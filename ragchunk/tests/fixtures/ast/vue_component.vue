<template>
  <div>
    <h1>{{ title }}</h1>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';

const title = ref('Hello');

function useCounter() {
  const count = ref(0);
  return { count };
}
</script>

