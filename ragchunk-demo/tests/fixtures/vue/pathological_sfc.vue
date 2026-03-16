<!-- Pathological Vue SFC fixture.

This fixture tests CST robustness with Vue SFC variations:
- <script setup lang="ts">
- <script> (non-setup)
- Template-only sections
- Mixed script blocks
-->

<template>
  <div>
    <h1>{{ title }}</h1>
    <button @click="increment">Count: {{ count }}</button>
    <p v-if="showDetails">{{ details }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const title = ref('Pathological Component')
const count = ref(0)
const showDetails = ref(false)

function increment() {
  count.value++
}
</script>

<script>
// Non-setup script block
export default {
  name: 'PathologicalComponent',
  data() {
    return {
      details: 'This component has mixed script blocks'
    }
  }
}
</script>

<style scoped>
h1 {
  color: #42b983;
}
</style>
