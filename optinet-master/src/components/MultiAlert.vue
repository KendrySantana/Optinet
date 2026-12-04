<template>
    <v-tooltip max-width="250" bottom>
      <template v-slot:activator="{ on }">
        <v-alert
          :type="getAlertType(item.efecto, item.limite_id)"
          :icon="getAlertIcon(item.efecto, item.limite_id)"
          prominent
        >
          <v-row align="center">
            <v-col class="grow">
              <span class="text-subtitle-2 text-uppercase">Límite: {{ item.limite_nombre ? item.limite_nombre : limite_nombre }}
                <v-icon
                  v-on="on"
                  color="rgba(255, 255, 255, 0.75)"
                  small
                  v-show="item.efecto"
                >
                  mdi-help-circle
                </v-icon>
              </span><br>
              <span class="text-h6">{{ item.valor }}</span>
            </v-col>
          </v-row>
        </v-alert>
      </template>
      <span>{{ item.efecto }}</span>
    </v-tooltip>
</template>
<script>

export default {
  name: 'multi-alert',

  components: {
  },

  props: {
    item: Object,
    limite_nombre: String,
    loading: {
      type: Boolean,
      default: false
    }
  },

  methods: {
    getAlertType (efecto, limite) {
      if ((limite === 2 && efecto !== null) || (limite === 4 && efecto !== null)) {
        return 'error'
      }
      return 'warning'
    },
    getAlertIcon (efecto, limite) {
      if ((limite === 2 && efecto !== null) || (limite === 4 && efecto !== null)) {
        return 'mdi-lock'
      }
      return 'mdi-alert'
    }
  }
}
</script>

<style>

</style>
