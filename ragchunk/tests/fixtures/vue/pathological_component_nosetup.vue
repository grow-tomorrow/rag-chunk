<!-- Pathological Vue component with non-setup script -->

<template>
  <div>
    <h1>{{ title }}</h1>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref } from 'vue'

export default defineComponent({
  name: 'PathologicalComponentNoSetup',
  setup() {
    const title = ref('Pathological Component No Setup')
    return { title }
  }
})
</script>

