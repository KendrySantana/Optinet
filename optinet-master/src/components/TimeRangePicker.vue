<template>
  <v-dialog
    v-model="visibleDialog"
    persistent
    width="700"
  >
    <template v-slot:activator="{ on }">
      <v-text-field
        :value="formattedDateRange"
        :label="label"
        prepend-icon="mdi-clock-time-four-outline"
        readonly
        v-on="on"
        @click:clear="clear"
      ></v-text-field>
    </template>
    <v-card>
    <v-container class="px-0" fluid>
      <v-row justify="space-around" align="center">
        <v-col sm="6">
          <v-time-picker
            ampm-in-title
            :max="timeRange[1]"
            v-model="timeRange[0]"></v-time-picker>
        </v-col>
        <v-col sm="6">
          <v-time-picker
            ampm-in-title
            :min="timeRange[0]"
            v-model="timeRange[1]" ></v-time-picker>
        </v-col>
      </v-row>
    </v-container>
      <v-spacer></v-spacer>
      <v-card-actions>
        <v-btn text color="primary" @click="visibleDialog = false">Cancelar</v-btn>
        <v-btn text color="primary" @click="save()" :disabled="disabled">Seleccionar</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
import moment from 'moment'
export default {
  props: {
    value: [],
    label: String
  },

  data: () => ({
    visibleDialog: false,
    disabled: true,
    timeRange: []

  }),

  computed: {
    formattedDateRange () {
      // informacion a mostrar en el campo
      if (this.timeRange.length > 0) {
        let range = [moment(this.timeRange[0], [moment.ISO_8601, 'HH:mm']).locale('es').format('hh:mm A'), moment(this.timeRange[1], [moment.ISO_8601, 'HH:mm']).locale('es').format('hh:mm A')]
        return range.join(' hasta ')
      } else {
        return []
      }
    }
  },
  watch: {
    timeRange: function (val) {
      if (this.timeRange.length !== 2 || this.timeRange[0] > this.timeRange[1]) {
        this.disabled = true
      } else {
        this.disabled = false
      }
    },
    value: function (val) {
      if (this.value !== []) {
        this.timeRange = this.value
      }
    }
  },

  methods: {
    save () {
      this.$emit('time', { time: this.timeRange })
      this.visibleDialog = false
    },
    clear () {
      this.timeRange = '00:00'
      this.$emit('time', { time: null })
    }
  }
}
</script>

<style scoped>

</style>
