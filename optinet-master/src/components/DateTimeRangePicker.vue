<template>
  <v-dialog
    v-model="visibleDialog"
    persistent
    width="600"
  >
    <template v-slot:activator="{ on }">
      <v-text-field
        :value="formattedDateRange"
        :label="label"
        :placeholder="placeholder"
        prepend-inner-icon="mdi-calendar-range"
        readonly
        outlined
        clearable
        hide-details
        v-on="on"
        @click:clear="clear"
      ></v-text-field>
    </template>
    <v-date-picker v-model="dateRange" range>
    </v-date-picker>
    <v-card>
    <v-container class="px-0" fluid>
      <v-row v-if="visiblePickTime" justify="space-around" align="center">
        <v-col sm="6">
          {{dateRange[0]}}
          <v-time-picker v-model="timeRange[0]"></v-time-picker>
        </v-col>
        <v-col sm="6">
          {{dateRange[1]}}
          <v-time-picker v-model="timeRange[1]" ></v-time-picker>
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
import { formatDateTimeRange, sortDateRange } from '../utils'

export default {
  props: {
    returnValue: Array,
    label: String,
    placeholder: {
      type: String,
      default: 'Seleccione un intervalo...'
    }
  },

  data: () => ({
    visibleDialog: false,
    visiblePickTime: false,
    disabled: true,
    dateRange: [],
    timeRange: ['00:00'],
    dateTimeRange: []

  }),

  computed: {
    formattedDateRange () {
      // informacion a mostrar en el campo
      if (this.dateRange.length) {
        let sorted = sortDateRange(this.dateRange)
        // return formatDateRange(sorted).join(' hasta ')
        return formatDateTimeRange(sorted, this.timeRange).join(' hasta ')
      } else {
        return []
      }
    }
  },
  watch: {
    dateRange: function (val) {
      if (val.length >= 2) {
        this.visiblePickTime = true
      } else {
        this.visiblePickTime = false
        this.timeRange = ['00:00']
      }
    },
    timeRange: function (val) {
      if (this.dateRange.length !== 2 || this.timeRange.length !== 2) {
        this.disabled = true
      } else {
        this.disabled = false
      }
    }
  },

  methods: {
    save () {
      this.dateTimeRange[0] = this.dateRange
      this.dateTimeRange[1] = this.timeRange
      this.$emit('update:returnValue', this.dateTimeRange)
      this.visibleDialog = false
    },
    clear () {
      this.dateRange = []
      this.timeRange = ['00:00']
      this.$emit('update:returnValue', [])
    }
  }
}
</script>

<style scoped>

</style>
