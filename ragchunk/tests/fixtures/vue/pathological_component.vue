<!-- Pathological Vue component fixture.

This fixture intentionally tries to break the slicer with:
- <script setup lang="ts">
- <script> (non-setup)
- Template-only SFC
-->

<template>
  <div>
    <h1>{{ title }}</h1>
    <button @click="increment">Count: {{ count }}</button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const title = ref('Pathological Component')
const count = ref(0)

function increment() {
  count.value++
}
</script>

