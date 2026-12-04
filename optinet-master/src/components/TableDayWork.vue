<template>
  <div>
    <v-data-table
      :headers="headers"
      :items="desserts"
      class="elevation-1"
    >
      <template v-slot:item.glutenfree="{ item }">
        <v-simple-checkbox
          v-model="item.glutenfree"
        ></v-simple-checkbox>
      </template>
      <template v-slot:item.glutenfree="{ item }">
        <v-simple-checkbox
          v-model="item.glutenfree"
        ></v-simple-checkbox>
      </template>
    </v-data-table>
  </div>
</template>

<script>

export default {

  data: function () {
    return ({
      dayrWork: ['Domingo', 'Lunes', 'Martes', 'Miercoles', 'Jueves', 'Viernes', 'sabadp'],
      desserts: this.trabajadores,
      headers: [
        {
          text: 'Nombre',
          align: 'start',
          sortable: false,
          value: 'name'
        },
        { text: 'Domingo', value: 'calories' },
        { text: 'Lunes', value: 'fat' },
        { text: 'Martes', value: 'carbs' },
        { text: 'Miercoles', value: 'protein' },
        { text: 'Jueves', value: 'iron' },
        { text: 'Viernes', value: 'glutenfree' }
      ]
    })
  },

  props: {
    trabajadores: Array
  },
  computed: {
    listTrabajadores: function () {
      return this.trabajadores
    }
  }
}
</script>
