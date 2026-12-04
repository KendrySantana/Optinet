<template>
  <div id="pageDashboard">
    <support-layout v-if="visibleSupportLayout"></support-layout>

    <!-- Agregar un layout para Supervisores -->
    <supervisor-layout v-if="visibleSupervisorLayout"></supervisor-layout>
  </div>
</template>

<script>
export default {
  components: {
    SupportLayout: () => import(/* webpackPrefetch: true */ './layouts/Support'),
    SupervisorLayout: () => import(/* webpackPrefetch: true */ './layouts/Supervisor')
  },

  computed: {
    visibleSupportLayout () {
      return this.$store.getters.HAS_ROLE(['Administrador'])
    },
    visibleSupervisorLayout () {
      return this.$store.getters.HAS_ROLE(['Supervisor'])
    }
  }
}
</script>

<style scoped>

</style>
