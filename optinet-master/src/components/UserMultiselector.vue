<template>
  <v-dialog
    v-model="visibleDialog"
    scrollable
    persistent
    max-width="1024"
  >
    <!-- Campo de visualización de elemento seleccionado -->
    <template v-slot:activator="{ on }">
      <v-select
        v-model="computedSelection"
        :items="computedSelection"
        :rules="rules"
        :error-messages="errorMessages"
        :label="label"
        :placeholder="placeholder"
        :menu-props="{ openOnClick: false }"
        :clearable="clearable"
        :dense="dense"
        item-text="first_name"
        item-value="id"
        v-on="on"
        hide-details="auto"
        @change="clearErrors"
        multiple
        chips
        deletable-chips
        outlined
        return-object
      ></v-select>
    </template>

    <!-- Diálogo de selección -->
    <v-card>
      <v-toolbar color="primary" dark flat>
        <v-toolbar-title>Seleccionar usuario...</v-toolbar-title>
        <v-spacer></v-spacer>
        <v-col cols="4" class="mr-3">
          <v-text-field
            v-model="filter.search"
            label="Buscar usuario..."
            prepend-inner-icon="mdi-magnify"
            hide-details
            clearable
            rounded
            single-line
            filled
            dense
            dark
          ></v-text-field>
        </v-col>

        <v-tooltip bottom>
          <template v-slot:activator="{ on }">
            <v-btn icon @click="cancel()" v-on="on" class="mr-0">
              <v-icon>mdi-close</v-icon>
            </v-btn>
          </template>
          <span>Cancelar</span>
        </v-tooltip>
      </v-toolbar>
      <v-card-text class="pa-0">
        <v-data-table
          v-model="selected"
          :headers="headers"
          :items="USERS"
          :options.sync="pagination"
          :server-items-length="totalItems"
          :loading="loadingItems"
          :footer-props="footer"
          class="elevation-1 row-pointer"
          item-key="id"
          multi-sort
          show-select
          @click:row="(item, { select }) => { select(true) }"
        >
        </v-data-table>
      </v-card-text>
      <v-divider></v-divider>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn color="grey darken-1" text @click="cancel()">Cancelar</v-btn>
        <v-btn color="primary darken-1" text @click="confirmDialog()" :disabled="noSelection">Seleccionar</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '../components/FilterMenu'

const STATUS_ENABLED = 1

export default {
  props: {
    value: null,
    organizacion: null, // Integer
    placeholder: String,
    label: {
      type: String,
      default: 'Usuarios'
    },
    dense: Boolean,
    clearable: Boolean,
    rules: Array,
    errorMessages: Array
  },

  components: {
    // eslint-disable-next-line vue/no-unused-components
    FilterMenu
  },

  data: () => ({
    visibleDialog: false,
    selected: [],

    // datatable
    loadingItems: false,
    totalItems: 0,
    headers: [
      { text: 'Nombre', value: 'first_name' },
      { text: 'Apellidos', value: 'last_name' },
      { text: 'Usuario', value: 'username' },
      { text: '', value: 'action', sortable: false, align: 'right' }
    ],
    footer: {
      itemsPerPageOptions: [10, 20, 30, 40, 50]
    },

    // filtro
    filter: {
      search: null,
      organizacion_id: null,
      status: STATUS_ENABLED,
      excluir_user_autentidado: 1,
      rol: ['Tecnólogo', 'Supervisor Tecnología', 'Técnico Automática', 'Supervisor Automática'],
      expand: 'en_uso'
    },
    currentFilter: {
      organizacion_id: null,
      status: STATUS_ENABLED,
      excluir_user_autentidado: 1,
      rol: ['Tecnólogo', 'Supervisor Tecnología', 'Técnico Automática', 'Supervisor Automática']
    }
  }),

  methods: {
    loadData () {
      this.loadingItems = true
      this.$store.dispatch('LOAD_USERS', this.filter).then(result => {
        this.loadingItems = false
        this.totalItems = result
      })
    },
    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 1000),
    cancel () {
      this.visibleDialog = false
      this.$emit('cancel')
    },
    clearErrors () {
      this.$emit('update:errorMessages', [])
    },
    confirmDialog () {
      this.visibleDialog = false
      this.$emit('input', this.selected)
    },

    // filtro
    commitFilter () {
      // eslint-disable-next-line no-unused-vars
      for (let [key, value] of Object.entries(this.currentFilter)) {
        this.currentFilter[key] = this.filter[key]
      }
      this.loadData()
    },
    rollbackFilter () {
      for (let [key, value] of Object.entries(this.currentFilter)) {
        this.filter[key] = value
      }
    }
  },

  created () {
    this.filter.organizacion_id = this.organizacion
    this.currentFilter.organizacion_id = this.organizacion
  },

  computed: {
    ...mapGetters(['USERS']),
    pagination: {
      get: function () {
        return this.$store.getters.USERS_PAG
      },
      set: function (value) {
        this.$store.commit('SET_USERS_PAG', value)
      }
    },
    searchTerm () {
      return this.filter.search
    },
    noSelection () {
      return this.selected === null || this.selected === undefined || this.selected.length === 0
    },
    computedSelection: {
      get: function () {
        return this.value
      },
      set: function (value) {
        this.$emit('input', value)
      }
    }
  },

  watch: {
    pagination: {
      handler () {
        this.loadData()
      },
      deep: true
    },
    value (val) {
      this.selected = val
    },
    searchTerm () {
      this.debouncedLoadData()
    },
    visibleDialog (val) {
      if (val) {
        this.selected = this.value
      }
    }
  }
}
</script>

<style scoped>

</style>
