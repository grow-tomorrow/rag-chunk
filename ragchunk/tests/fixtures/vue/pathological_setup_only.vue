<template>
  <div>
    <h1>{{ title }}</h1>
  </div>
</template>

<script setup>
import { ref } from 'vue';

// This is a setup-only script block
const title = ref('Hello World');

function useComposable() {
    return {
        value: 1
    };
}
</script>

<style scoped>
h1 {
  color: red;
}
</style>

