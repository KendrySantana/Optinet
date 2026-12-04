<template>
  <v-dialog
    :value="true"
    scrollable
    persistent
    max-width="700"
  >
    <v-card>
      <v-card-title>Registrar observación</v-card-title>
      <v-divider></v-divider>
      <v-card-text class="pt-5">
        <v-row>
          <v-col>
            <v-textarea
              v-model="observacion"
              label="Observación"
              rows="14"
              outlined
            ></v-textarea>
          </v-col>
        </v-row>
      </v-card-text>
      <v-divider></v-divider>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn @click="cancelForm()" class="grey--text" light text>Cancelar</v-btn>
        <v-btn @click="saveForm()" color="primary" text>Guardar</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
export default {
  data: () => ({
    observacion: null
  }),

  methods: {
    cancelForm () {
      this.$emit('cancel')
    },
    saveForm () {
      this.$emit('save', this.observacion)
    }
  }
}
</script>

<style scoped>
</style>
