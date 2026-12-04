<template>
    <v-dialog
      v-model="visibleDialog"
      persistent
      width="290"
    >
      <template v-slot:activator="{ on, attrs }">
        <v-text-field
          :value="formattedDatePicker"
          :label="label"
          :rules="validations.fields.date"
          :error-messages="errors.fields.date"
          :placeholder="placeholder"
          outlined
          :clearable="clearable"
          dense
          hide-details
          v-on="readOnly ? {}: on"
          prepend-inner-icon="mdi-calendar"
          readonly
          v-bind="attrs"
        ></v-text-field>
      </template>
      <v-date-picker
        v-model="datePicker"
        type="month"
        scrollable
      >
        <v-spacer></v-spacer>
        <v-btn text color="primary" @click="cancel">Cancelar</v-btn>
        <v-btn text color="primary" @click="save(datePicker)" :disabled="datePicker === null">Seleccionar</v-btn>
      </v-date-picker>
    </v-dialog>
</template>
<script>
import moment from 'moment'

export default {
  props: {
    returnValue: null,
    disableClick: null,
    details: null,
    editDatePicker: null,
    clearable: null,
    label: String,
    placeholder: {
      type: String,
      default: 'Seleccione una fecha..'
    },
    readOnly: {
      type: Boolean,
      default: false
    }
  },
  data: () => ({
    visibleDialog: false,
    datePicker: null,
    // validaciones
    validations: {
      isValid: true,
      fields: {
        date: [
          (v) => !!v || 'Debe proporcionar una fecha.'
        ]
      }
    },
    // errores
    errors: {
      fields: {
        date: []
      }
    }
  }),
  computed: {
    formattedDatePicker () {
      // informacion a mostrar en el campo
      if (this.datePicker) {
        return moment(this.datePicker).locale('es').format('MM/YYYY')
      } else {
        return ''
      }
    }
  },
  methods: {
    save (value) {
      this.$emit('update:returnValue', value)
      this.visibleDialog = false
    },
    cancel () {
      this.datePicker = this.returnValue
      this.visibleDialog = false
    },
    clear () {
      this.datePicker = ''
      this.$emit('update:returnValue', '')
    }
  },
  watch: {
    returnValue: function (val) {
      if (val != null && this.editDatePicker) {
        this.datePicker = val
      }
    }
  }
}
</script>
