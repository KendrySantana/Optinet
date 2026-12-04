<template>
  <v-navigation-drawer
    v-model="drawer"
    expand-on-hover
    permanent
    fixed
    app
    width="300px"
  >
    <v-toolbar color="primary darken-1" class="v-toolbar__app" dark>
      <div class="d-inline-flex align-center">
        <v-img :src="require('@/assets/logo-optinet.png')" width="48" height="48" contain></v-img>
        <span class="ml-2 pl-1 title hidden-sm-and-down">
<!--          <v-img :src="require('@/assets/logo-text-white.svg')" width="180" contain></v-img>-->
          OPTINET
        </span>
      </div>
    </v-toolbar>
    <v-list
      nav
      dense
    >
      <template v-for="(item, i) in menu">
        <!-- division -->
        <v-divider v-if="item.divider" :key="i"></v-divider>

        <!-- Items con submenús -->
        <v-list-group
          v-else-if="item.children"
          :key="item.name"
          :value="false"
          no-action
          :prepend-icon="item.icon"
        >
          <template v-slot:activator>
            <v-list-item
              :to="!item.href && item.name ? { name: item.name } : null"
              :href="item.href"
              :disabled="item.disabled"
              :target="item.target"
              rel="noopener"
            >
              <v-list-item-content>
                <v-list-item-title>{{ item.title }}</v-list-item-title>
              </v-list-item-content>
            </v-list-item>
          </template>

          <!-- Subitems -->
          <v-menu
            v-for="(child, childIndex) in item.children"
            :key="childIndex"
            bottom
            right
            open-on-hover
            offset-x
            transition="slide-x-transition"
            nudge-right="15"
          >
            <template v-slot:activator="{ on, attrs }">
              <v-list-item
                :to="genChildTarget(item, child)"
                :href="child.href"
                :disabled="child.disabled"
                :target="child.target"
                rel="noopener"
                v-on="on"
              >
                <v-list-item-icon>
                  <v-icon size="20">{{ child.icon }}</v-icon>
                </v-list-item-icon>
                <v-list-item-content>
                  <v-list-item-title>{{ child.title }}</v-list-item-title>
                </v-list-item-content>
              </v-list-item>
            </template>
            <v-card :max-width="400">
              <v-card-text>
                {{ child.hint }}
              </v-card-text>
            </v-card>
          </v-menu>
        </v-list-group>

        <!-- link -->
        <v-menu
          v-else
          :key="item.name"
          bottom
          right
          open-on-hover
          offset-x
          transition="slide-x-transition"
          nudge-right="15"
        >
          <template v-slot:activator="{ on, attrs }">
            <v-list-item
              :to="!item.href ? { name: item.name } : null"
              :href="item.href"
              :disabled="item.disabled"
              :target="item.target"
              rel="noopener"
              v-on="on"
            >
              <v-list-item-icon>
                <v-icon size="22">{{ item.icon }}</v-icon>
              </v-list-item-icon>
              <v-list-item-title>
                {{ item.title }}
              </v-list-item-title>
            </v-list-item>
          </template>
          <v-card :max-width="400">
            <v-card-text>
              {{ item.hint }}
            </v-card-text>
          </v-card>
        </v-menu>
      </template>
    </v-list>
  </v-navigation-drawer>
</template>

<script>
import menuConfig from '../config/menu'

export default {
  name: 'app-drawer',

  data: () => ({
    drawer: true
  }),

  methods: {
    genChildTarget (item, subItem) {
      if (subItem.href) return
      if (subItem.component) {
        return {
          name: subItem.component
        }
      }
      // Para submenús, usa el nombre directamente
      if (subItem.name) {
        return {
          name: subItem.name
        }
      }
      return { name: `${item.group}/${(subItem.name)}` }
    }
  },

  computed: {
    menu () {
      return menuConfig.filter(el => {
        return !el.roles || (this.$store.getters.HAS_ROLE && this.$store.getters.HAS_ROLE(el.roles))
      })
    }
  }
}
</script>

<style>
  .v-toolbar__app .v-toolbar__content {
    padding: 0 4px !important;
  }

  /* Ninguna opción del menú cambia el color del texto al quedar activa. */
  .v-list .v-list-item--active {
    color: rgba(0, 0, 0, 0.87) !important;
  }

  /* Se elimina la capa semitransparente de Vuetify (::before), que heredaba el
     color del texto y hacía que el hover transitara pasando por un tono oscuro
     (parpadeo). En su lugar el fondo del propio ítem transiciona suave. */
  .v-list .v-list-item--link::before {
    display: none !important;
  }

  .v-list .v-list-item {
    transition: background-color 0.25s ease !important;
  }

  .v-list .v-list-item:hover {
    background-color: rgba(76, 175, 80, 0.1) !important;
  }

  /* La opción activa conserva el verde claro; el hover la intensifica un poco. */
  .v-list .v-list-item--active {
    background-color: rgba(76, 175, 80, 0.16) !important;
  }

  .v-list .v-list-item--active:hover {
    background-color: rgba(76, 175, 80, 0.2) !important;
  }
</style>
