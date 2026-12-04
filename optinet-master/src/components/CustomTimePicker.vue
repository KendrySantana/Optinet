<template>
      <v-menu
        ref="menu"
        v-model="menu2"
        :close-on-content-click="false"
        :nudge-right="40"
        :return-value.sync="time"
        transition="scale-transition"
        offset-y
        max-width="290px"
        min-width="290px"
      >
        <template v-slot:activator="{ on, attrs }">
          <v-text-field
            v-model="time"
            :label="label"
            :rules="validations.fields.date"
            :error-messages="errors.fields.date"
            readonly
            v-bind="attrs"
            v-on="on"
          ></v-text-field>
        </template>
        <v-time-picker
          v-if="menu2"
          v-model="time"
          format="24hr"
          full-width
          @click:minute="save(time)"
        ></v-time-picker>
      </v-menu>
</template>

<script>
export default {
  props: {
    returnValue: String,
    error: Array,
    label: String,
    placeholder: {
      type: String,
      default: 'Seleccione un intervalo...'
    }
  },
  data: () => ({
    time: null,
    menu2: false,
    validations: {
      isValid: true,
      fields: {
        date: [
          (v) => !!v || 'Debe proporcionar una hora.'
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

  methods: {
    save (value) {
      this.$refs.menu.save(value)
      this.$emit('update:returnValue', value)
    }
  },
  watch: {
    returnValue: function (val) {
      if (val != null) {
        this.time = val
      }
    },
    error: function (val) {
      if (val != null && val.lenght !== 0) {
        this.errors.fields.date = val
      }
    }
  }
}
</script>

<style scoped>

</style>
