<template>
  <v-list two-line>
    <draggable :list="list"
               tag="tbody"
               class="list-group"
               :animation="100"
               @start="isDragging = true"
               @end="isDragging = false"
               @drop="handleDrop"
               @change="onUnpublishedChange"
               :move="checkMove">
      <template v-for="(item,index) in list"  class="list-group-item item" >
        <v-list-item :key="index"
                     :class="item.fixed ? 'fa fa-anchor' : 'glyphicon glyphicon-pushpin'"
                     @click="item.fixed = !item.fixed"
                     aria-hidden="true">
          <v-list-item-icon>
            <v-icon
              small
              class="page__grab-icon"
            >
              mdi-arrow-all
            </v-icon>
          </v-list-item-icon>
          <v-list-item-content>
            <v-list-item-title v-text="item.senal_name"></v-list-item-title>
            <v-list-item-subtitle v-text="item.modo_name"></v-list-item-subtitle>
            <v-list-item-subtitle v-text="item.senal_descripcion"></v-list-item-subtitle>
          </v-list-item-content>
          <v-list-item-action>
            <v-tooltip top>
              <template v-slot:activator="{ on }">
                <v-btn v-if="!readOnly" depressed icon dark color="red" :disabled="loading" @click="deleteMarcadorSenal(item)" v-on="on">
                  <v-icon size="20">mdi-delete</v-icon>
                </v-btn>
              </template>
              <span>Eliminar</span>
            </v-tooltip>
          </v-list-item-action>
        </v-list-item>
        <!--                        <v-divider v-if="index + 1 < fields.lista_senales.length" :key="'divider_' + index"></v-divider>-->
      </template>
    </draggable>
  </v-list>
</template>

<script>
import draggable from 'vuedraggable'

export default {
  props: {
    list: Array,
    readOnly: Boolean,
    loading: Boolean
  },

  components: {
    draggable
  },

  data: () => ({
    dragging: false,
    lista: Array
  }),

  async created () {
  },

  computed: {
  },

  watch: {
  },

  methods: {
    onUnpublishedChange () {
      // le asigna el valor del index al orden
      this.lista = this.list.map(function (item, index) {
        item.orden = index + 1
        return item
      })
      this.$emit('sortlist', this.lista)
    },
    deleteMarcadorSenal (item) {
      this.$emit('delete', item)
    },
    checkMove: function (evt) {
    },
    handleDrop: function (evt) {
    }
  }
}
</script>

<style scoped>
  .flip-list-move {
    transition: transform 0.5s;
  }
  .no-move {
    transition: transform 0s;
  }
</style>
