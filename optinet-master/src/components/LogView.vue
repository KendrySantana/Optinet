<template>
  <v-card class="mb-5">
    <v-toolbar color="primary" dark flat>
      <v-icon class="mr-2">mdi-history</v-icon>
      <v-toolbar-title>Historial de cambios</v-toolbar-title>
      <v-spacer></v-spacer>
      <slot name="actions"></slot>
    </v-toolbar>
    <v-card-text :class="loading ? '' : 'py-0 pl-0'">
      <custom-progress v-if="loading">Cargando seguimientos</custom-progress>
      <v-timeline v-else align-top dense>
        <v-timeline-item
          v-for="(item, index) in items"
          :key="index"
          :color="getColor(item.tipo)"
          small
        >
          <v-row>
            <v-col cols="3" class="pt-0"><small>{{ item.fecha }}</small></v-col>
            <v-col cols="9" class="pt-0">
              <strong>{{ item.usuario_id }}</strong><br>
              <div class="text-caption" v-html="item.observacion"></div>
            </v-col>
          </v-row>
        </v-timeline-item>
      </v-timeline>
    </v-card-text>
  </v-card>
</template>

<script>
import CustomProgress from './CustomProgress'

const types = ['blue', 'green', 'yellow', 'red']

export default {
  name: 'log-view',

  components: {
    CustomProgress
  },

  props: {
    items: Array,
    loading: {
      type: Boolean,
      default: false
    }
  },

  methods: {
    getColor (type) {
      return types[type]
    }
  }
}
</script>

<style>
  .v-timeline-item__dot {
    box-shadow: none !important;
    -moz-box-shadow: none !important;
    -webkit-box-shadow: none !important;
  }

  .v-timeline-item__dot--small .v-timeline-item__inner-dot {
    height: 15px !important;
    margin: 4px !important;
    width: 15px !important;
  }

  .caption {
    line-height: 1.65rem !important;
  }

  .delta-success {
    border-radius: 2px;
    background: #c7f0d2;
    color: #707070;
    padding: 3px;
  }

  .delta-danger {
    border-radius: 2px;
    background: #fac5cd;
    color: #707070;
    padding: 3px;
  }
</style>
