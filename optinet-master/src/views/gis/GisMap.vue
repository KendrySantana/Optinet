<template>
  <div id="pageGis">
    <v-container fluid class="pa-6">
      <!-- ===================== Encabezado ===================== -->
      <v-row class="mb-3">
        <v-col cols="12">
          <v-card class="header-card" elevation="2">
            <v-card-text class="pa-4">
              <div class="d-flex align-center flex-wrap">
                <v-avatar color="primary" size="46" class="mr-3">
                  <v-icon dark size="26">mdi-map-marker-radius</v-icon>
                </v-avatar>
                <div class="mr-4">
                  <h1 class="title font-weight-bold primary--text mb-0">
                    Mapa SIG de la Infraestructura
                  </h1>
                  <p class="caption grey--text text--darken-1 mb-0">
                    Cuartos, rutas de fibra, activos y capacidad sobre el mapa
                  </p>
                </div>
                <v-spacer class="hidden-sm-and-down"></v-spacer>
                <div class="mt-2 mt-sm-0">
                  <v-btn
                    color="primary"
                    dark
                    small
                    class="mr-2"
                    :loading="loading"
                    @click="loadAll"
                  >
                    <v-icon left small>mdi-refresh</v-icon>
                    Actualizar
                  </v-btn>
                  <v-btn outlined color="primary" small @click="fitToData">
                    <v-icon left small>mdi-crosshairs-gps</v-icon>
                    Ajustar vista
                  </v-btn>
                  <v-btn
                    outlined
                    color="primary"
                    small
                    class="ml-2"
                    @click="toggleFullscreen"
                  >
                    <v-icon left small>
                      {{ fullscreen ? 'mdi-fullscreen-exit' : 'mdi-fullscreen' }}
                    </v-icon>
                    {{ fullscreen ? 'Salir' : 'Pantalla completa' }}
                  </v-btn>
                </div>
              </div>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- ===================== Tarjetas de resumen ===================== -->
      <v-row class="mb-2 stats-row">
        <v-col
          v-for="card in statsCards"
          :key="card.label"
          cols="6"
          sm="4"
          md="2"
        >
          <v-card outlined class="pa-2 fill-height stat-card">
            <div class="d-flex align-center">
              <v-avatar size="30" :color="card.color" class="mr-2">
                <v-icon x-small dark>{{ card.icon }}</v-icon>
              </v-avatar>
              <div class="overflow-hidden">
                <div class="caption grey--text text--darken-1 stat-label">
                  {{ card.label }}
                </div>
                <div class="body-1 font-weight-bold stat-value">
                  {{ card.value }}
                </div>
                <div v-if="card.sub" class="caption grey--text">
                  {{ card.sub }}
                </div>
              </div>
            </div>
            <v-progress-linear
              v-if="card.progress !== null"
              :value="card.progress"
              :color="card.barColor"
              height="3"
              rounded
              class="mt-1"
            ></v-progress-linear>
          </v-card>
        </v-col>
      </v-row>

      <!-- ===================== Aviso teselas offline ===================== -->
      <v-row v-if="mapReady && !offlineTiles && !vectorBasemap" class="mb-2">
        <v-col cols="12">
          <v-alert dense text type="info" class="mb-0">
            <v-icon left small>mdi-map-outline</v-icon>
            No se detectaron teselas ni mapa base vectorial offline. Se está usando
            OpenStreetMap (requiere conexión). Para trabajar sin Internet, ejecute
            <code>python manage.py import_osm &lt;archivo.osm&gt;</code> o coloque
            <code>tiles/basemap.mbtiles</code>. Ver <code>docs/GIS.md</code>.
          </v-alert>
        </v-col>
      </v-row>

      <!-- ===================== Mapa + panel lateral ===================== -->
      <div :class="['gis-workspace', { 'gis-workspace--fullscreen': fullscreen }]">
        <v-row class="workspace-row">
          <v-col cols="12" lg="9" class="map-col">
            <v-card elevation="2" class="map-card">
              <!-- Barra de herramientas -->
              <div class="map-toolbar">
                <div class="toolbar-group toolbar-group--grow">
                  <v-text-field
                    v-model="search"
                    label="Buscar cuarto..."
                    prepend-inner-icon="mdi-magnify"
                    dense
                    outlined
                    hide-details
                    clearable
                    class="map-search"
                  ></v-text-field>

                  <v-select
                    v-model="colorMode"
                    :items="colorModes"
                    item-text="text"
                    item-value="value"
                    label="Colorear por"
                    dense
                    outlined
                    hide-details
                    class="map-select"
                  ></v-select>

                  <v-switch
                    v-model="showLabels"
                    label="Etiquetas"
                    dense
                    inset
                    hide-details
                    class="map-switch"
                    @change="renderCuartos"
                  ></v-switch>
                </div>

                <div class="toolbar-group">
                  <v-chip-group
                    v-model="enabledLayers"
                    multiple
                    active-class="primary--text"
                    class="toolbar-chips"
                  >
                    <v-chip filter small value="basemap">
                      <v-icon left small>mdi-layers-outline</v-icon>
                      Mapa base
                    </v-chip>
                    <v-chip filter small value="cuartos">
                      <v-icon left small>mdi-home-city-outline</v-icon>
                      Cuartos
                    </v-chip>
                    <v-chip filter small value="conexiones">
                      <v-icon left small>mdi-cable-data</v-icon>
                      Cables
                    </v-chip>
                    <v-chip filter small value="enlaces">
                      <v-icon left small>mdi-link-variant</v-icon>
                      Enlaces
                    </v-chip>
                  </v-chip-group>

                  <v-tooltip v-if="puedeMover" top>
                    <template v-slot:activator="{ on }">
                      <v-btn
                        :color="editMode ? 'warning' : 'primary'"
                        :outlined="!editMode"
                        :dark="editMode"
                        small
                        class="toolbar-action"
                        @click="toggleEditMode"
                        v-on="on"
                      >
                        <v-icon left small>
                          {{ editMode ? 'mdi-check' : 'mdi-cursor-move' }}
                        </v-icon>
                        {{ editMode ? 'Terminar edición' : 'Mover cuartos' }}
                      </v-btn>
                    </template>
                    <span>
                      {{
                        editMode
                          ? 'Terminar la edición y decidir si guardar los cambios'
                          : 'Opcional: arrastrar los cuartos para actualizar sus coordenadas'
                      }}
                    </span>
                  </v-tooltip>

                  <v-tooltip v-if="editMode" top>
                    <template v-slot:activator="{ on }">
                      <v-btn
                        color="success"
                        dark
                        small
                        class="toolbar-action"
                        :disabled="!pendingMoves.length"
                        @click="openSaveDialog"
                        v-on="on"
                      >
                        <v-icon left small>mdi-content-save</v-icon>
                        Guardar ({{ pendingMoves.length }})
                      </v-btn>
                    </template>
                    <span>Guardar los cambios de ubicación</span>
                  </v-tooltip>

                  <v-tooltip top>
                    <template v-slot:activator="{ on }">
                      <v-btn
                        icon
                        small
                        class="toolbar-action"
                        aria-label="Pantalla completa"
                        @click="toggleFullscreen"
                        v-on="on"
                      >
                        <v-icon>
                          {{ fullscreen ? 'mdi-fullscreen-exit' : 'mdi-fullscreen' }}
                        </v-icon>
                      </v-btn>
                    </template>
                    <span>
                      {{ fullscreen ? 'Salir de pantalla completa (Esc)' : 'Pantalla completa' }}
                    </span>
                  </v-tooltip>
                </div>
              </div>

            <v-divider></v-divider>

            <div class="map-wrap">
              <div ref="mapEl" class="map-canvas"></div>

              <!-- Modo reubicación -->
              <div v-if="editMode" class="map-edit-hint elevation-2">
                <v-icon small left color="warning">mdi-cursor-move</v-icon>
                Arrastra uno o varios cuartos para cambiar su ubicación
                <v-chip
                  x-small
                  label
                  class="ml-2"
                  :color="pendingMoves.length ? 'success' : 'grey lighten-1'"
                  :dark="pendingMoves.length > 0"
                >
                  {{ pendingMoves.length }} cambio{{ pendingMoves.length === 1 ? '' : 's' }}
                </v-chip>
                <v-btn
                  text
                  x-small
                  color="success"
                  class="ml-2"
                  :disabled="!pendingMoves.length"
                  @click="openSaveDialog"
                >
                  <v-icon left x-small>mdi-content-save</v-icon>
                  Guardar
                </v-btn>
                <v-btn
                  text
                  x-small
                  color="warning"
                  @click="toggleEditMode"
                >
                  Terminar
                </v-btn>
              </div>

              <!-- Carga -->
              <div v-if="loading" class="map-overlay">
                <v-progress-circular
                  indeterminate
                  color="primary"
                  size="48"
                ></v-progress-circular>
                <div class="mt-3 body-2 primary--text">
                  Cargando información geográfica...
                </div>
              </div>

              <!-- Leyenda (minimizable) -->
              <div
                class="map-legend elevation-2"
                :class="{ 'map-legend--collapsed': !legendOpen }"
              >
                <div
                  class="legend-head"
                  role="button"
                  tabindex="0"
                  :aria-expanded="legendOpen ? 'true' : 'false'"
                  @click="legendOpen = !legendOpen"
                  @keydown.enter.prevent="legendOpen = !legendOpen"
                  @keydown.space.prevent="legendOpen = !legendOpen"
                >
                  <span class="caption font-weight-bold">Leyenda</span>
                  <v-icon x-small class="ml-2">
                    {{ legendOpen ? 'mdi-chevron-down' : 'mdi-chevron-up' }}
                  </v-icon>
                </div>
                <div v-show="legendOpen" class="legend-body">
                  <div v-if="colorMode === 'estado'" class="legend-row">
                    <span class="legend-dot" style="background:#43A047"></span>
                    Habilitado
                  </div>
                  <div v-if="colorMode === 'estado'" class="legend-row">
                    <span class="legend-dot" style="background:#E53935"></span>
                    Deshabilitado
                  </div>
                  <template v-if="colorMode === 'ocupacion'">
                    <div class="legend-row">
                      <span class="legend-dot" style="background:#43A047"></span> &lt; 50%
                    </div>
                    <div class="legend-row">
                      <span class="legend-dot" style="background:#FB8C00"></span> 50–79%
                    </div>
                    <div class="legend-row">
                      <span class="legend-dot" style="background:#E53935"></span> ≥ 80%
                    </div>
                    <div class="legend-row">
                      <span class="legend-dot" style="background:#90A4AE"></span> Sin puertos
                    </div>
                    <div class="legend-row">
                      <span class="legend-dot" style="background:#E53935"></span> Deshabilitado
                    </div>
                  </template>
                  <div class="legend-row caption grey--text text--darken-1 mt-1">
                    <v-icon x-small class="mr-1">mdi-circle-multiple</v-icon>
                    Aleje el mapa: los cuartos cercanos se agrupan (clic para ampliar)
                  </div>
                  <div class="legend-row mt-1">
                    <span class="legend-line" style="background:#1E88E5"></span>
                    Cable
                  </div>
                  <div class="legend-row">
                    <span class="legend-line dashed" style="--leg:#6A1B9A"></span>
                    Enlace completo
                  </div>
                  <div class="legend-row">
                    <span class="legend-line dashed" style="--leg:#FB8C00"></span>
                    Enlace incompleto
                  </div>
                  <div v-if="vectorBasemap" class="legend-sep mt-2 pt-2">
                    <div class="caption font-weight-bold mb-1">
                      Mapa base: {{ basemapName }}
                    </div>
                    <div class="legend-row">
                      <span class="legend-area" style="background:#FFE0B2;border-color:#C62828"></span>
                      Refinería
                    </div>
                    <div class="legend-row">
                      <span class="legend-area" style="background:#E4E4E4;border-color:#8D8D8D"></span>
                      Tanques / edificios
                    </div>
                    <div class="legend-row">
                      <span class="legend-line" style="background:#E8A33D"></span>
                      Vías / ferrocarril
                    </div>
                    <div class="legend-row">
                      <span class="legend-line dashed" style="--leg:#8D6E63"></span>
                      Tuberías
                    </div>
                  </div>
                </div>
              </div>

              <!-- Sin datos -->
              <div
                v-if="mapReady && !loading && geolocalizados === 0"
                class="map-empty"
              >
                <v-icon size="48" color="grey lighten-1">mdi-map-marker-off</v-icon>
                <div class="body-1 grey--text mt-2">
                  No hay cuartos geolocalizados.
                </div>
                <div class="caption grey--text">
                  Añada latitud y longitud a los cuartos o ejecute
                  <code>python manage.py seed_geo --demo</code>.
                </div>
              </div>
            </div>
          </v-card>
        </v-col>

        <!-- ===================== Panel lateral ===================== -->
        <v-col cols="12" lg="3" class="side-col">
          <v-card elevation="2" class="detail-card">
            <v-card-title class="subtitle-1 font-weight-bold">
              <v-icon color="primary" class="mr-2">
                {{ selection ? selectionIcon : 'mdi-information-outline' }}
              </v-icon>
              {{ selection ? selectionTitle : 'Detalle del mapa' }}
              <v-spacer></v-spacer>
              <v-btn v-if="selection" icon small @click="clearSelection">
                <v-icon small>mdi-close</v-icon>
              </v-btn>
            </v-card-title>
            <v-divider></v-divider>

            <v-card-text class="detail-body">
              <!-- Sin selección: ayuda + lista -->
              <template v-if="!selection">
                <p class="body-2 grey--text text--darken-2">
                  Haga clic en un <strong>cuarto</strong>, un <strong>cable</strong>
                  o un <strong>enlace</strong> del mapa para ver su detalle.
                </p>

                <v-divider class="my-3"></v-divider>

                <div class="subtitle-2 font-weight-bold mb-2">
                  Cuartos geolocalizados ({{ geolocalizados }})
                </div>
                <v-list dense class="py-0 list-scroll">
                  <v-list-item
                    v-for="cuarto in cuartosVisibles"
                    :key="cuarto.id"
                    dense
                    @click="focusCuarto(cuarto.id)"
                  >
                    <v-list-item-avatar size="22" :color="markerColor(cuarto.properties)">
                      <v-icon small dark>mdi-home-city</v-icon>
                    </v-list-item-avatar>
                    <v-list-item-content>
                      <v-list-item-title class="body-2">
                        {{ cuarto.properties.codigo }}
                      </v-list-item-title>
                      <v-list-item-subtitle class="caption">
                        {{ cuarto.properties.activos }} activos ·
                        {{ cuarto.properties.odfs }} ODF
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>
                  <v-list-item v-if="!cuartosVisibles.length" dense>
                    <v-list-item-content>
                      <v-list-item-subtitle class="caption">
                        Sin resultados para el filtro actual.
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>
                </v-list>

                <!-- Cuartos nuevos pendientes de ubicar por primera vez -->
                <v-divider class="my-2"></v-divider>

                <button
                  type="button"
                  class="sin-ubicar-head"
                  @click="sinUbicarOpen = !sinUbicarOpen"
                >
                  <span class="subtitle-2 font-weight-bold">
                    Sin ubicar en el mapa ({{ cuartosSinUbicar.length }})
                  </span>
                  <v-spacer></v-spacer>
                  <v-icon x-small>
                    {{ sinUbicarOpen ? 'mdi-chevron-up' : 'mdi-chevron-down' }}
                  </v-icon>
                </button>

                <template v-if="sinUbicarOpen">
                  <div
                    v-if="cuartosSinUbicar.length && puedeMover"
                    class="caption grey--text text--darken-1 mt-1 mb-1"
                  >
                    Pulse <b>Ubicar</b>, arrastre el marcador a su posición y
                    confirme con <b>Guardar</b>.
                  </div>

                  <v-list dense class="py-0 list-scroll list-scroll--tight">
                    <v-list-item
                      v-for="cuarto in cuartosSinUbicar"
                      :key="'sin-ubicar-' + cuarto.id"
                      dense
                    >
                      <v-list-item-avatar size="22" color="grey">
                        <v-icon small dark>mdi-home-city</v-icon>
                      </v-list-item-avatar>
                      <v-list-item-content>
                        <v-list-item-title class="body-2">
                          {{ cuarto.properties.codigo }}
                        </v-list-item-title>
                        <v-list-item-subtitle class="caption">
                          {{ cuarto.properties.descripcion || 'Cuarto nuevo' }}
                        </v-list-item-subtitle>
                      </v-list-item-content>
                      <v-list-item-action v-if="puedeMover">
                        <v-btn
                          x-small
                          depressed
                          color="primary"
                          class="ma-0"
                          :disabled="savingUbicacion"
                          @click="startPlacement(cuarto)"
                        >
                          <v-icon left x-small>mdi-map-marker-plus</v-icon>
                          Ubicar
                        </v-btn>
                      </v-list-item-action>
                    </v-list-item>
                    <v-list-item v-if="!cuartosSinUbicar.length" dense>
                      <v-list-item-content>
                        <v-list-item-subtitle class="caption">
                          Todos los cuartos están ubicados en el mapa.
                        </v-list-item-subtitle>
                      </v-list-item-content>
                    </v-list-item>
                  </v-list>
                </template>
              </template>

              <!-- Detalle de cuarto -->
              <template v-else-if="selection.type === 'cuarto'">
                <div v-if="loadingDetalle" class="text-center py-6">
                  <v-progress-circular indeterminate color="primary"></v-progress-circular>
                </div>
                <template v-else-if="detalleCuarto">
                  <div class="d-flex align-center mb-2">
                    <div class="headline font-weight-bold mr-2">
                      {{ detalleCuarto.codigo }}
                    </div>
                    <v-chip
                      x-small
                      :color="detalleCuarto.estado === 1 ? 'green' : 'red'"
                      dark
                    >
                      {{ detalleCuarto.estado === 1 ? 'Habilitado' : 'Deshabilitado' }}
                    </v-chip>
                  </div>
                  <p class="body-2 grey--text text--darken-2 mb-2">
                    {{ detalleCuarto.descripcion || 'Sin descripción' }}
                  </p>
                  <div class="caption mb-3">
                    <div><strong>Piso:</strong> {{ detalleCuarto.piso || '—' }}</div>
                    <div>
                      <strong>Coordenadas:</strong>
                      {{ formatCoord(detalleCuarto.latitud) }},
                      {{ formatCoord(detalleCuarto.longitud) }}
                    </div>
                  </div>

                  <v-expansion-panels multiple flat>
                    <v-expansion-panel>
                      <v-expansion-panel-header class="px-2 subtitle-2 font-weight-bold">
                        Activos ({{ detalleCuarto.activos.length }})
                      </v-expansion-panel-header>
                      <v-expansion-panel-content>
                        <div
                          v-for="activo in detalleCuarto.activos"
                          :key="activo.id"
                          class="py-1 caption"
                        >
                          <div class="font-weight-medium">{{ activo.codigo }}</div>
                          <div class="grey--text">
                            {{ activo.tipo }} · {{ activo.descripcion || 'Sin descripción' }}
                          </div>
                        </div>
                        <div v-if="!detalleCuarto.activos.length" class="caption grey--text">
                          Sin activos.
                        </div>
                      </v-expansion-panel-content>
                    </v-expansion-panel>

                    <v-expansion-panel>
                      <v-expansion-panel-header class="px-2 subtitle-2 font-weight-bold">
                        ODFs ({{ detalleCuarto.odfs.length }})
                      </v-expansion-panel-header>
                      <v-expansion-panel-content>
                        <div
                          v-for="odf in detalleCuarto.odfs"
                          :key="odf.id"
                          class="py-1 caption"
                        >
                          <div class="d-flex justify-space-between">
                            <span class="font-weight-medium">{{ odf.codigo_odf }}</span>
                            <span class="grey--text">
                              {{ odf.puertos_ocupados }}/{{ odf.cant_puertos }}
                            </span>
                          </div>
                          <v-progress-linear
                            :value="odf.cant_puertos ? (odf.puertos_ocupados / odf.cant_puertos) * 100 : 0"
                            :color="occupancyColor(odf.cant_puertos ? (odf.puertos_ocupados / odf.cant_puertos) * 100 : 0)"
                            height="4"
                            rounded
                            class="mt-1"
                          ></v-progress-linear>
                        </div>
                        <div v-if="!detalleCuarto.odfs.length" class="caption grey--text">
                          Sin ODFs.
                        </div>
                      </v-expansion-panel-content>
                    </v-expansion-panel>

                    <v-expansion-panel>
                      <v-expansion-panel-header class="px-2 subtitle-2 font-weight-bold">
                        Conexiones ({{ detalleCuarto.conexiones.length }})
                      </v-expansion-panel-header>
                      <v-expansion-panel-content>
                        <div
                          v-for="conexion in detalleCuarto.conexiones"
                          :key="conexion.id"
                          class="py-1 caption"
                        >
                          <div class="font-weight-medium">{{ conexion.cable }}</div>
                          <div class="grey--text">
                            {{ conexion.odf_a }} → {{ conexion.odf_b }}
                            <span v-if="conexion.cant_hilos">
                              · {{ conexion.cant_hilos }} hilos
                            </span>
                          </div>
                        </div>
                        <div v-if="!detalleCuarto.conexiones.length" class="caption grey--text">
                          Sin conexiones registradas.
                        </div>
                      </v-expansion-panel-content>
                    </v-expansion-panel>
                  </v-expansion-panels>
                </template>
              </template>

              <!-- Detalle de enlace -->
              <template v-else-if="selection.type === 'enlace'">
                <div v-if="loadingDetalle" class="text-center py-6">
                  <v-progress-circular indeterminate color="primary"></v-progress-circular>
                </div>
                <template v-else-if="detalleEnlace">
                  <div class="headline font-weight-bold mb-1">
                    {{ detalleEnlace.codigo_enlace }}
                  </div>
                  <div class="caption grey--text mb-2">
                    {{ detalleEnlace.servicio || 'Sin servicio' }}
                  </div>

                  <v-chip
                    small
                    :color="detalleEnlace.completo ? 'green' : 'orange'"
                    dark
                    class="mb-3"
                  >
                    <v-icon left small>
                      {{ detalleEnlace.completo ? 'mdi-check-circle' : 'mdi-alert' }}
                    </v-icon>
                    {{ detalleEnlace.completo ? 'Ruta completa' : 'Ruta incompleta' }}
                  </v-chip>

                  <v-alert
                    v-if="!detalleEnlace.completo && detalleEnlace.motivo"
                    dense
                    text
                    type="warning"
                    class="mb-3 caption"
                  >
                    {{ detalleEnlace.motivo }}
                  </v-alert>

                  <div class="caption mb-2">
                    <div><strong>Segmentos:</strong> {{ detalleEnlace.segment_path.length }}</div>
                    <div><strong>Cuartos en la ruta:</strong> {{ detalleEnlace.room_path.length }}</div>
                  </div>

                  <div class="subtitle-2 font-weight-bold mb-1">Pasos de la ruta</div>
                  <v-list dense class="py-0">
                    <v-list-item
                      v-for="(paso, index) in detalleEnlace.pasos"
                      :key="index"
                      dense
                    >
                      <v-list-item-avatar size="22" color="primary">
                        <span class="caption white--text">{{ index + 1 }}</span>
                      </v-list-item-avatar>
                      <v-list-item-content>
                        <v-list-item-subtitle class="caption">
                          Cuarto {{ paso.source_room_id }}
                          <v-icon x-small>mdi-arrow-right</v-icon>
                          Cuarto {{ paso.target_room_id }}
                        </v-list-item-subtitle>
                        <v-list-item-subtitle
                          v-if="paso.reversed"
                          class="caption orange--text"
                        >
                          (segmento recorrido en sentido inverso)
                        </v-list-item-subtitle>
                      </v-list-item-content>
                    </v-list-item>
                  </v-list>
                </template>
              </template>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
      </div>

      <!-- ===================== Diálogo: guardar ubicaciones ===================== -->
      <v-dialog v-model="moveDialog" max-width="560" persistent>
        <v-card>
          <v-card-title class="subtitle-1 font-weight-bold pb-1">
            <v-icon left color="warning">mdi-map-marker-check-outline</v-icon>
            ¿Guardar los cambios de ubicación?
          </v-card-title>
          <v-card-text class="pt-2">
            <div class="body-2 mb-2">
              Se {{ pendingMoves.length === 1 ? 'moverá' : 'moverán' }}
              <b>{{ pendingMoves.length }}</b>
              {{ pendingMoves.length === 1 ? 'cuarto' : 'cuartos' }}:
            </div>
            <v-simple-table dense class="coord-table move-table">
              <thead>
                <tr>
                  <th class="caption">Cuarto</th>
                  <th class="caption">Ubicación anterior</th>
                  <th class="caption">Ubicación nueva</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="move in pendingMoves" :key="move.id">
                  <td class="body-2">
                    <b>{{ move.codigo }}</b>
                    <div v-if="move.descripcion" class="caption grey--text">
                      {{ move.descripcion }}
                    </div>
                  </td>
                  <td class="caption grey--text text--darken-1">
                    <template v-if="move.previous">
                      {{ formatCoord(move.previous.latitud) }},
                      {{ formatCoord(move.previous.longitud) }}
                    </template>
                    <template v-else>
                      Sin ubicación (nuevo)
                    </template>
                  </td>
                  <td class="caption font-weight-medium">
                    {{ formatCoord(move.latitud) }},
                    {{ formatCoord(move.longitud) }}
                  </td>
                </tr>
              </tbody>
            </v-simple-table>
            <v-alert dense text type="info" class="mt-3 mb-0 caption">
              Se guardarán las nuevas posiciones en la base de datos y se
              recalcularán las rutas de fibra y los enlaces.
            </v-alert>
          </v-card-text>
          <v-card-actions class="flex-wrap">
            <v-btn text :disabled="savingUbicacion" @click="cancelSaveDialog">
              Cancelar
            </v-btn>
            <v-btn
              text
              color="error"
              :disabled="savingUbicacion"
              @click="discardMoves"
            >
              Descartar
            </v-btn>
            <v-spacer></v-spacer>
            <v-btn
              color="primary"
              dark
              :loading="savingUbicacion"
              @click="saveMoves"
            >
              <v-icon left small>mdi-content-save</v-icon>
              Guardar cambios
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import GisService from '@/services/GisService'
import PermissionsMixin from '@/mixins/permissions'

const DEFAULT_CENTER = [23.1136, -82.3666]
const DEFAULT_ZOOM = 13

const COLOR_MODE_ESTADO = 'estado'
const COLOR_MODE_OCUPACION = 'ocupacion'

// Agrupación de cuartos: a zoom igual o menor al umbral los marcadores de
// cuartos cercanos se sustituyen por un círculo con el conteo, para que el
// mapa no se sature cuando crece la animación. Se calcula para ~56 px de
// pantalla: grados de una celda = 1.40625 / 2^zoom * 56.
const CLUSTER_MAX_ZOOM = 12
const CLUSTER_MIN_ROOMS = 7

export default {
  name: 'GisMap',

  mixins: [PermissionsMixin],

  data: () => ({
    // Estado general
    loading: false,
    loadingDetalle: false,
    mapReady: false,

    // Configuración del mapa
    meta: null,
    offlineTiles: false,
    basemapMeta: null,
    basemapGeo: null,
    vectorBasemap: false,

    // Datos
    resumen: null,
    cuartosGeo: { type: 'FeatureCollection', features: [] },
    conexionesGeo: { type: 'FeatureCollection', features: [] },
    enlacesGeo: { type: 'FeatureCollection', features: [] },

    // Selección
    selection: null,
    detalleCuarto: null,
    detalleEnlace: null,

    // Filtros y capas
    search: '',
    colorMode: COLOR_MODE_ESTADO,
    enabledLayers: ['basemap', 'cuartos', 'conexiones', 'enlaces'],
    colorModes: [
      { text: 'Estado', value: COLOR_MODE_ESTADO },
      { text: 'Ocupación', value: COLOR_MODE_OCUPACION }
    ],

    // Reubicación de cuartos (arrastrar marcadores)
    editMode: false,
    moveDialog: false,
    pendingMoves: [],
    savingUbicacion: false,

    // Estado de la agrupación de cuartos en el mapa (true = pintado en clusters)
    clusterActive: false,
    clusterZoom: null,

    // Apartado de cuartos pendientes de ubicar (plegado por defecto)
    sinUbicarOpen: false,

    // Presentación del mapa
    fullscreen: false,
    showLabels: false,
    legendOpen: true
  }),

  computed: {
    basemapName () {
      return (this.basemapMeta && this.basemapMeta.name) || 'Mapa base'
    },

    puedeMover () {
      return !this.isSupervisor()
    },

    geolocalizados () {
      return this.cuartosGeo.features.filter(
        feature => feature.geometry && feature.properties.geolocalizado
      ).length
    },

    // Cuartos creados que aún no se han colocado en el mapa por primera vez.
    cuartosSinUbicar () {
      return this.cuartosGeo.features.filter(
        feature => feature.properties.geolocalizado === false
      )
    },

    cuartosVisibles () {
      return this.cuartosGeo.features.filter(
        feature =>
          feature.geometry && this.matchesFilter(feature.properties)
      )
    },

    statsCards () {
      const resumen = this.resumen || {}
      const cuartos = resumen.cuartos || {}
      const activos = resumen.activos || {}
      const odfs = resumen.odfs || {}
      const cables = resumen.cables || {}
      const enlaces = resumen.enlaces || {}

      return [
        {
          label: 'Cuartos geolocalizados',
          icon: 'mdi-home-city-outline',
          color: 'blue darken-2',
          value: `${cuartos.geolocalizados || 0} / ${cuartos.total || 0}`,
          sub: `Cobertura ${cuartos.cobertura_geo || 0}%`,
          progress: cuartos.cobertura_geo || 0,
          barColor: 'blue'
        },
        {
          label: 'Activos',
          icon: 'mdi-server-network',
          color: 'teal darken-2',
          value: `${activos.habilitados || 0} / ${activos.total || 0}`,
          sub: 'Habilitados',
          progress: null,
          barColor: 'teal'
        },
        {
          label: 'Puertos ODF',
          icon: 'mdi-ethernet',
          color: 'indigo darken-2',
          value: `${odfs.puertos_ocupados || 0} / ${odfs.puertos_total || 0}`,
          sub: `Ocupación ${odfs.ocupacion || 0}%`,
          progress: odfs.ocupacion || 0,
          barColor: this.occupancyColor(odfs.ocupacion || 0)
        },
        {
          label: 'Hilos de fibra',
          icon: 'mdi-cable-data',
          color: 'purple darken-2',
          value: `${cables.hilos_ocupados || 0} / ${cables.hilos_total || 0}`,
          sub: `${cables.total || 0} cables · ${cables.ocupacion || 0}%`,
          progress: cables.ocupacion || 0,
          barColor: this.occupancyColor(cables.ocupacion || 0)
        },
        {
          label: 'Enlaces',
          icon: 'mdi-link-variant',
          color: 'deep-orange darken-2',
          value: `${enlaces.completos || 0} / ${enlaces.total || 0}`,
          sub: `${enlaces.incompletos || 0} incompletos`,
          progress: enlaces.total
            ? ((enlaces.completos || 0) / enlaces.total) * 100
            : 0,
          barColor: 'deep-orange'
        }
      ]
    },

    selectionTitle () {
      if (!this.selection) return ''
      return this.selection.type === 'cuarto' ? 'Detalle del cuarto' : 'Detalle del enlace'
    },

    selectionIcon () {
      if (!this.selection) return 'mdi-information-outline'
      return this.selection.type === 'cuarto'
        ? 'mdi-home-city-outline'
        : 'mdi-link-variant'
    }
  },

  watch: {
    search () {
      this.filterChanged()
    },
    colorMode () {
      this.renderCuartos()
    },
    enabledLayers () {
      this.updateLayerVisibility()
    },
    fullscreen (value) {
      document.body.style.overflow = value ? 'hidden' : ''
      // El zoom con la rueda del ratón solo en pantalla completa: así el
      // usuario puede desplazarse normalmente por la página sin que el mapa
      // intercepte el scroll.
      if (this.map && this.map.scrollWheelZoom) {
        if (value) {
          this.map.scrollWheelZoom.enable()
        } else {
          this.map.scrollWheelZoom.disable()
        }
      }
      this.$nextTick(() => {
        if (this.map) this.map.invalidateSize()
      })
      // El navegador aplica el nuevo layout después del siguiente frame.
      setTimeout(() => {
        if (this.map) this.map.invalidateSize()
      }, 250)
    }
  },

  async mounted () {
    this.filterChanged = _.debounce(() => this.renderCuartos(), 250)
    window.addEventListener('keydown', this.onKeydown)
    await this.loadMeta()
    this.initMap()
    await this.loadBasemap()
    await this.loadAll()
  },

  beforeDestroy () {
    window.removeEventListener('keydown', this.onKeydown)
    document.body.style.overflow = ''
    if (this.filterChanged && this.filterChanged.cancel) {
      this.filterChanged.cancel()
    }
    if (this.map) {
      this.map.remove()
      this.map = null
    }
  },

  methods: {
    // ===================== Presentación =====================
    toggleFullscreen () {
      this.fullscreen = !this.fullscreen
    },

    onKeydown (event) {
      if (event.key !== 'Escape') return
      if (this.moveDialog) {
        this.cancelSaveDialog()
        return
      }
      if (this.fullscreen) {
        this.fullscreen = false
      }
    },
    // ===================== Carga de datos =====================
    async loadMeta () {
      try {
        const { data } = await GisService.meta()
        this.meta = data
        this.offlineTiles = Boolean(data.offline_tiles)
        this.basemapMeta = data.basemap || null
        this.vectorBasemap = Boolean(this.basemapMeta && this.basemapMeta.vector)
      } catch (error) {
        console.error('No se pudo obtener la configuración del mapa:', error)
        this.meta = null
        this.offlineTiles = false
        this.basemapMeta = null
        this.vectorBasemap = false
      }
    },

    // ===================== Mapa base vectorial (OSM) =====================
    async loadBasemap () {
      if (!this.vectorBasemap) return
      try {
        const { data } = await GisService.basemap()
        this.basemapGeo = data
        this.renderBasemap()
      } catch (error) {
        console.error('No se pudo cargar el mapa base vectorial:', error)
        this.notify('No se pudo cargar el mapa base offline', 'error')
      }
    },

    renderBasemap () {
      if (!this.map || !this.basemapGeo) return
      if (!this.layerBasemap) {
        this.layerBasemap = L.layerGroup()
      } else {
        this.layerBasemap.clearLayers()
      }

      const features = (this.basemapGeo.features || []).filter(f => f.geometry)
      const polygons = features.filter(
        f => f.geometry.type === 'Polygon' || f.geometry.type === 'MultiPolygon'
      )
      const lines = features.filter(
        f => f.geometry.type === 'LineString' || f.geometry.type === 'MultiLineString'
      )
      const points = features.filter(f => f.geometry.type === 'Point')

      const baseOptions = {
        style: feature => this.basemapStyle(feature),
        onEachFeature: (feature, layer) => this.bindBasemapTooltip(feature, layer)
      }

      if (polygons.length) {
        L.geoJSON(
          { type: 'FeatureCollection', features: polygons },
          { ...baseOptions, pane: 'basemapFill' }
        ).addTo(this.layerBasemap)
      }
      if (lines.length) {
        L.geoJSON(
          { type: 'FeatureCollection', features: lines },
          { ...baseOptions, pane: 'basemapLine' }
        ).addTo(this.layerBasemap)
      }
      if (points.length) {
        L.geoJSON(
          { type: 'FeatureCollection', features: points },
          {
            ...baseOptions,
            pane: 'basemapLine',
            pointToLayer: (feature, latlng) =>
              L.circleMarker(latlng, this.basemapStyle(feature))
          }
        ).addTo(this.layerBasemap)
      }

      this.updateLayerVisibility()
    },

    basemapStyle (feature) {
      const properties = (feature && feature.properties) || {}
      const geometry = (feature && feature.geometry) || {}
      const isArea =
        geometry.type === 'Polygon' || geometry.type === 'MultiPolygon'
      const layer = properties.layer

      switch (layer) {
        case 'refineria':
          return {
            color: '#C62828',
            weight: 2,
            dashArray: '6 4',
            fillColor: '#FFE0B2',
            fillOpacity: 0.35
          }
        case 'agua':
          return isArea
            ? { color: '#7BA7CC', weight: 1, fillColor: '#A9CBE8', fillOpacity: 0.85 }
            : { color: '#7BA7CC', weight: 2, opacity: 0.9 }
        case 'costa':
          return { color: '#5B93C4', weight: 2, opacity: 0.9 }
        case 'vegetacion':
          return { color: '#A9CF99', weight: 1, fillColor: '#CFE8C2', fillOpacity: 0.55 }
        case 'humedal':
          return { color: '#8FC3B2', weight: 1, fillColor: '#B8DCD0', fillOpacity: 0.55 }
        case 'industrial':
          return { color: '#C9B48C', weight: 1, fillColor: '#EFE6D2', fillOpacity: 0.5 }
        case 'parqueo':
          return { color: '#BDBDBD', weight: 0.8, fillColor: '#EEEEEE', fillOpacity: 0.85 }
        case 'edificios':
          return { color: '#B3AA9C', weight: 0.6, fillColor: '#D8D2C8', fillOpacity: 0.9 }
        case 'tanques':
          return { color: '#8D8D8D', weight: 1, fillColor: '#E4E4E4', fillOpacity: 0.95 }
        case 'muelles':
          return { color: '#90A4AE', weight: 1, fillColor: '#CFD8DC', fillOpacity: 0.9 }
        case 'plantas':
          return { color: '#B08D57', weight: 1, fillColor: '#EADFC5', fillOpacity: 0.7 }
        case 'energia_area':
          return { color: '#C62828', weight: 1.5, fillColor: '#FFCDD2', fillOpacity: 0.45 }
        case 'energia':
          return { color: '#C62828', weight: 2, opacity: 0.8 }
        case 'tuberias':
          return { color: '#8D6E63', weight: 2, opacity: 0.85, dashArray: '2 3' }
        case 'ferrocarril':
          return { color: '#455A64', weight: 2, opacity: 0.9, dashArray: '10 4' }
        case 'vias': {
          if (properties.highway === 'trunk' || properties.highway === 'trunk_link') {
            return { color: '#E8A33D', weight: 4, opacity: 0.95 }
          }
          if (properties.highway === 'tertiary') {
            return { color: '#F2C14E', weight: 3, opacity: 0.95 }
          }
          if (properties.highway === 'track') {
            return { color: '#A1887F', weight: 1.5, opacity: 0.9, dashArray: '3 4' }
          }
          return { color: '#FFFFFF', weight: 2.5, opacity: 1 }
        }
        case 'rios':
          return { color: '#7BA7CC', weight: 2, opacity: 0.9 }
        case 'cerca':
          return { color: '#9E9E9E', weight: 1, opacity: 0.9, dashArray: '4 4' }
        case 'etiquetas':
          return {
            radius: 4,
            color: '#616161',
            weight: 1,
            fillColor: '#FFFFFF',
            fillOpacity: 1
          }
        default:
          return { color: '#BDBDBD', weight: 1, fillColor: '#EEEEEE', fillOpacity: 0.4 }
      }
    },

    bindBasemapTooltip (feature, layer) {
      const properties = (feature && feature.properties) || {}
      const label = properties.name || properties.ref
      if (!label) return
      let html = `<b>${this.escapeHtml(label)}</b>`
      if (properties.operator) {
        html += `<br>${this.escapeHtml(properties.operator)}`
      }
      layer.bindTooltip(html, { direction: 'top', sticky: true })
    },

    async loadAll () {
      this.loading = true
      try {
        const results = await Promise.allSettled([
          GisService.resumen(),
          // Incluir sin ubicar: llegan también los cuartos aún sin ubicar
          // (geometry null, geolocalizado false) para poder colocarlos aquí.
          GisService.cuartos({ incluir_sin_geo: 1 }),
          GisService.conexiones(),
          GisService.enlaces()
        ])

        if (results[0].status === 'fulfilled') {
          this.resumen = results[0].value.data
        }
        if (results[1].status === 'fulfilled') {
          this.cuartosGeo = results[1].value.data
        }
        if (results[2].status === 'fulfilled') {
          this.conexionesGeo = results[2].value.data
        }
        if (results[3].status === 'fulfilled') {
          this.enlacesGeo = results[3].value.data
        }

        const failed = results.filter(result => result.status === 'rejected')
        if (failed.length) {
          console.error('Capas con errores:', failed.map(f => f.reason))
          this.notify('Algunas capas no se pudieron cargar', 'error')
        }

        this.renderAll()
      } catch (error) {
        console.error('Error cargando datos SIG:', error)
        this.notify('Error al cargar la información geográfica', 'error')
      } finally {
        this.loading = false
      }
    },

    // ===================== Mapa =====================
    initMap () {
      if (this.map || !this.$refs.mapEl) return

      const center = this.resolveCenter()
      const zoom = this.resolveZoom()

      this.map = L.map(this.$refs.mapEl, {
        center,
        zoom,
        zoomControl: true,
        attributionControl: true,
        preferCanvas: true,
        // El zoom con la rueda se habilita solo en pantalla completa para no
        // robar el desplazamiento de la página.
        scrollWheelZoom: false
      })

      // Capas del mapa base vectorial por debajo de la red de fibra.
      this.map.createPane('basemapFill')
      this.map.getPane('basemapFill').style.zIndex = 210
      this.map.createPane('basemapLine')
      this.map.getPane('basemapLine').style.zIndex = 215

      // Repintar los cuartos cuando el zoom cruza el umbral de agrupación.
      this.map.on('zoomend', this.onZoomEndCluster)

      if (!this.vectorBasemap) {
        L.tileLayer(this.resolveTileUrl(), {
          maxZoom: Number(process.env.VUE_APP_MAP_MAX_ZOOM || 19),
          minZoom: Number(process.env.VUE_APP_MAP_MIN_ZOOM || 1),
          noWrap: process.env.VUE_APP_MAP_NO_WRAP === 'true',
          attribution: this.resolveAttribution()
        }).addTo(this.map)
      }

      this.layerBasemap = L.layerGroup()
      this.layerConexiones = L.layerGroup()
      this.layerEnlaces = L.layerGroup()
      this.layerCuartos = L.layerGroup().addTo(this.map)
      this.highlightLayer = L.layerGroup().addTo(this.map)

      this.markersById = {}
      this.mapReady = true
      this.updateLayerVisibility()

      // Ajustar el tamaño tras renderizar el contenedor.
      this.$nextTick(() => {
        if (this.map) this.map.invalidateSize()
      })
    },

    resolveCenter () {
      // Si hay mapa base vectorial (p. ej. la refinería), centrarse en él.
      if (this.vectorBasemap && this.basemapMeta && Array.isArray(this.basemapMeta.center)) {
        // El backend devuelve [lng, lat]; Leaflet espera [lat, lng].
        return [this.basemapMeta.center[1], this.basemapMeta.center[0]]
      }
      const configured = process.env.VUE_APP_MAP_CENTER
      if (configured) {
        const [lat, lng] = configured.split(',').map(Number)
        if (!Number.isNaN(lat) && !Number.isNaN(lng)) return [lat, lng]
      }
      if (this.meta && Array.isArray(this.meta.center)) {
        // El backend devuelve [lng, lat]; Leaflet espera [lat, lng].
        return [this.meta.center[1], this.meta.center[0]]
      }
      return DEFAULT_CENTER
    },

    resolveZoom () {
      if (this.vectorBasemap && this.basemapMeta && this.basemapMeta.zoom) {
        return Number(this.basemapMeta.zoom)
      }
      return Number(process.env.VUE_APP_MAP_ZOOM || DEFAULT_ZOOM)
    },

    resolveTileUrl () {
      if (process.env.VUE_APP_MAP_TILE_URL) {
        return process.env.VUE_APP_MAP_TILE_URL
      }
      if (this.offlineTiles) {
        return (this.meta && this.meta.tile_url) || '/tiles/{z}/{x}/{y}.png'
      }
      return 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
    },

    resolveAttribution () {
      if (process.env.VUE_APP_MAP_ATTRIBUTION) {
        return process.env.VUE_APP_MAP_ATTRIBUTION
      }
      return this.offlineTiles
        ? 'Mapa base offline · Optinet'
        : '&copy; colaboradores de OpenStreetMap'
    },

    updateLayerVisibility () {
      if (!this.map) return
      const layers = {
        basemap: this.layerBasemap,
        cuartos: this.layerCuartos,
        conexiones: this.layerConexiones,
        enlaces: this.layerEnlaces
      }
      Object.keys(layers).forEach(key => {
        const group = layers[key]
        if (!group) return
        const visible = this.enabledLayers.includes(key)
        const hasLayer = this.map.hasLayer(group)
        if (visible && !hasLayer) group.addTo(this.map)
        if (!visible && hasLayer) this.map.removeLayer(group)
      })
    },

    renderAll () {
      if (!this.map) return
      this.renderCuartos()
      this.renderConexiones()
      this.renderEnlaces()
      this.updateLayerVisibility()
    },

    renderCuartos () {
      if (!this.layerCuartos) return
      this.layerCuartos.clearLayers()
      this.markersById = {}

      const features = this.cuartosGeo.features.filter(feature => {
        const properties = feature.properties
        // Los cuartos sin ubicar solo se dibujan mientras se está colocando
        // (posición provisional marcada con _placing).
        const placed = feature.geometry || properties._placing
        return placed && this.matchesFilter(properties)
      })
      if (!features.length) {
        this.clusterActive = false
        this.clusterZoom = null
        return
      }

      // Agrupación en zoom lejano: evita saturar el mapa cuando hay muchos
      // cuartos. En edición (arrastrando) se ven siempre el uno por uno.
      const zoom = this.map ? this.map.getZoom() : DEFAULT_ZOOM
      const clustering =
        !this.editMode &&
        features.length >= CLUSTER_MIN_ROOMS &&
        zoom <= CLUSTER_MAX_ZOOM
      this.clusterActive = clustering
      this.clusterZoom = clustering ? zoom : null

      if (clustering) {
        this.renderCuartosAgrupados(features, zoom)
        return
      }

      features.forEach(feature => {
        this.renderCuartoIndividual(feature)
      })

      if (this.selectedMarkerId && this.markersById[this.selectedMarkerId]) {
        this.highlightMarker(this.selectedMarkerId)
      }
    },

    // Celda de agrupación: ~56 px de pantalla, en grados.
    clusterCell (zoom) {
      return (1.40625 / Math.pow(2, zoom)) * 56
    },

    renderCuartosAgrupados (features, zoom) {
      const cell = this.clusterCell(zoom)
      const groups = new Map()

      features.forEach((feature) => {
        const lat = feature.properties.latitud
        const lng = feature.properties.longitud
        const key = `${Math.round(lat / cell)}:${Math.round(lng / cell)}`
        if (!groups.has(key)) groups.set(key, [])
        groups.get(key).push(feature)
      })

      groups.forEach((list) => {
        if (list.length === 1) {
          this.renderCuartoIndividual(list[0])
          return
        }

        const latlngs = list.map(
          f => [f.properties.latitud, f.properties.longitud]
        )
        const center = [
          latlngs.reduce((sum, p) => sum + p[0], 0) / latlngs.length,
          latlngs.reduce((sum, p) => sum + p[1], 0) / latlngs.length
        ]
        const cluster = L.marker(center, {
          icon: L.divIcon({
            className: 'cuarto-cluster',
            html: `<span>${list.length}</span>`,
            iconSize: [38, 38]
          }),
          keyboard: false,
          title: `${list.length} cuartos`
        })
        cluster.bindTooltip(
          `<b>${list.length} cuartos</b><br>` +
            'Haga clic para verlos individualmente',
          { direction: 'top', offset: [0, -24], className: 'cuarto-tooltip' }
        )
        cluster.on('click', () => {
          this.map.flyToBounds(L.latLngBounds(latlngs), {
            padding: [60, 60],
            maxZoom: CLUSTER_MAX_ZOOM + 2
          })
        })
        cluster.addTo(this.layerCuartos)
      })
    },

    renderCuartoIndividual (feature) {
      const properties = feature.properties
      const ghost = !feature.geometry
      const latlng = [properties.latitud, properties.longitud]
      let marker

      marker = L.marker(latlng, {
        icon: this.cuartoPinIcon(properties),
        draggable: this.editMode,
        keyboard: false,
        riseOnHover: true,
        autoPan: this.editMode,
        zIndexOffset: this.editMode ? 600 : 0,
        title: properties.codigo
      })
      marker._gisGhost = ghost

      if (this.editMode) {
        marker.on('dragstart', () => {
          marker._gisOrigin = marker.getLatLng()
          marker._gisLast = marker.getLatLng()
        })
        marker.on('drag', () => this.onMarkerDrag(marker))
        marker.on('dragend', () => this.onMarkerMoved(properties, marker))
      }

      marker.bindTooltip(
        `<b>${this.escapeHtml(properties.codigo)}</b><br>` +
          (ghost
            ? '<i>Sin ubicación &mdash; posición provisional</i>'
            : this.escapeHtml(properties.descripcion || 'Sin descripción') +
              `<br>${properties.activos} activos · ${properties.odfs} ODF`) +
          (this.editMode
            ? `<br><i>${ghost ? 'Arrastre y confirme con Guardar' : 'Arrastra para reubicar'}</i>`
            : ''),
        this.showLabels
          ? {
            permanent: true,
            direction: 'bottom',
            offset: [0, 8],
            className: 'cuarto-label'
          }
          : { direction: 'top', offset: [0, -34], className: 'cuarto-tooltip' }
      )

      marker.on('click', () => this.selectCuarto(properties.id))
      marker.addTo(this.layerCuartos)
      this.markersById[properties.id] = marker
    },

    onZoomEndCluster () {
      // Al cruzar el umbral de agrupación —o al cambiar de zoom dentro del
      // modo agrupado (cambia el tamaño de celda)— hay que volver a pintar.
      if (!this.map) return
      const zoom = this.map.getZoom()
      const clustering =
        !this.editMode &&
        this.geolocalizados >= CLUSTER_MIN_ROOMS &&
        zoom <= CLUSTER_MAX_ZOOM
      if (clustering !== this.clusterActive || (clustering && zoom !== this.clusterZoom)) {
        this.renderCuartos()
      }
    },

    cuartoPinIcon (properties) {
      const ghost = properties.geolocalizado === false && properties._placing
      const color = ghost ? '#78909C' : this.markerColor(properties)
      const selected = this.selectedMarkerId === properties.id
      const classes = [
        'cuarto-pin-wrap',
        ghost ? 'cuarto-pin-wrap--ghost' : '',
        this.editMode ? 'cuarto-pin-wrap--editable' : '',
        selected ? 'cuarto-pin-wrap--selected' : ''
      ].filter(Boolean).join(' ')

      return L.divIcon({
        className: classes,
        html:
          `<div class="cuarto-pin" style="--pin-color:${color}">` +
          '<span class="cuarto-pin__dot mdi mdi-home-city"></span>' +
          '<span class="cuarto-pin__tip"></span>' +
          '</div>',
        iconSize: [34, 42],
        iconAnchor: [17, 40]
      })
    },

    // ===================== Reubicación de cuartos =====================
    toggleEditMode () {
      if (!this.puedeMover) {
        this.notify('Tu rol no permite modificar ubicaciones', 'error')
        return
      }
      if (this.editMode) {
        if (this.pendingMoves.length) {
          this.openSaveDialog()
          return
        }
        this.exitEditMode()
        return
      }
      this.editMode = true
      this.pendingMoves = []
      this.renderCuartos()
      this.notify('Arrastra uno o varios cuartos; los enlaces seguirán sus extremos')
    },

    exitEditMode () {
      this.editMode = false
      this.moveDialog = false
      // Los colocados provisionales que no llegaron a guardarse vuelven a
      // "sin ubicar" y desaparecen del mapa.
      const moving = new Set(this.pendingMoves.map(move => move.id))
      this.cuartosGeo.features.forEach((feature) => {
        if (feature.properties._placing && !moving.has(feature.properties.id)) {
          delete feature.properties._placing
        }
      })
      this.pendingMoves = []
      this.renderCuartos()
    },

    // Coloca por primera vez un cuarto que aún no tiene coordenadas.
    startPlacement (feature) {
      if (!this.puedeMover) {
        this.notify('Tu rol no permite modificar ubicaciones', 'error')
        return
      }
      if (!this.map || this.moveDialog) return

      const properties = feature.properties
      if (this.pendingMoves.find(move => move.id === properties.id)) {
        const marker = this.markersById[properties.id]
        if (marker) this.map.panTo(marker.getLatLng())
        this.highlightMarker(properties.id)
        this.notify('Arrastre el marcador de ' + properties.codigo + ' y confirme con Guardar')
        return
      }

      if (!this.editMode) {
        this.editMode = true
      }

      // Se pasa a pantalla completa automáticamente: el mapa entero queda a
      // la vista mientras se arrastra el marcador provisional.
      if (!this.fullscreen) {
        this.fullscreen = true
      }
      this.sinUbicarOpen = true

      const center = this.map.getCenter()
      properties._placing = true
      properties.latitud = this.roundCoord(center.lat)
      properties.longitud = this.roundCoord(center.lng)
      this.renderCuartos()
      this.highlightMarker(properties.id)
      this.notify(
        'Arrastre el marcador de ' + properties.codigo + ' a su ubicación y confirme con Guardar'
      )
    },

    openSaveDialog () {
      if (!this.pendingMoves.length) {
        this.exitEditMode()
        return
      }
      this.moveDialog = true
    },

    cancelSaveDialog () {
      this.moveDialog = false
    },

    onMarkerDrag (marker) {
      const from = marker._gisLast || marker._gisOrigin
      const to = marker.getLatLng()
      if (from) this.moveLinkEndpoints(from, to)
      marker._gisLast = to
    },

    // Mueve el extremo de cada cable/enlace que estaba anclado al cuarto.
    moveLinkEndpoints (from, to) {
      if (!from || !to) return
      const groups = [this.layerConexiones, this.layerEnlaces, this.highlightLayer]
      groups.forEach(group => {
        if (!group || typeof group.getLayers !== 'function') return
        group.getLayers().forEach(layer => {
          if (
            typeof layer.getLatLngs !== 'function' ||
            typeof layer.setLatLngs !== 'function'
          ) {
            return
          }
          const latlngs = layer.getLatLngs()
          if (!Array.isArray(latlngs) || latlngs.length < 2) return
          let changed = false
          const next = latlngs.map((point, index) => {
            if (index !== 0 && index !== latlngs.length - 1) return point
            if (!point || typeof point.lat !== 'number') return point
            if (this.sameLatLng(point, from)) {
              changed = true
              return L.latLng(to.lat, to.lng)
            }
            return point
          })
          if (changed) layer.setLatLngs(next)
        })
      })
    },

    sameLatLng (a, b) {
      return Math.abs(a.lat - b.lat) < 1e-7 &&
        Math.abs(a.lng - b.lng) < 1e-7
    },

    onMarkerMoved (properties, marker) {
      const latlng = marker.getLatLng()
      const anchor = marker._gisLast || marker._gisOrigin || latlng
      this.moveLinkEndpoints(anchor, latlng)

      const origin = marker._gisOrigin || latlng
      const existing = this.pendingMoves.find(item => item.id === properties.id)
      const previous = existing
        ? existing.previous
        : (marker._gisGhost
          // El cuarto todavía no tenía coordenadas: no hay posición anterior.
          ? null
          : {
            latitud: this.roundCoord(origin.lat),
            longitud: this.roundCoord(origin.lng)
          })

      const move = {
        id: properties.id,
        codigo: properties.codigo,
        descripcion: properties.descripcion || '',
        latitud: this.roundCoord(latlng.lat),
        longitud: this.roundCoord(latlng.lng),
        previous
      }

      if (existing) {
        Object.assign(existing, move)
      } else {
        this.pendingMoves.push(move)
      }

      marker._gisLast = latlng
      if (marker._gisGhost) {
        // Se mantiene como sin ubicar hasta confirmar con Guardar.
        properties.latitud = move.latitud
        properties.longitud = move.longitud
      } else {
        this.applyCuartoUbicacion(move)
      }
    },

    revertMove (move) {
      const feature = this.cuartosGeo.features.find(
        item => item.properties.id === move.id
      )
      if (feature) {
        const properties = feature.properties
        delete properties._placing
        if (move.previous) {
          properties.geolocalizado = true
          this.applyCuartoUbicacion({
            id: move.id,
            latitud: move.previous.latitud,
            longitud: move.previous.longitud
          })
        } else {
          // Cuarto sin ubicación: vuelve al estado pendiente de ubicar.
          properties.latitud = null
          properties.longitud = null
          properties.geolocalizado = false
          feature.geometry = null
        }
      }
    },

    discardMoves () {
      this.pendingMoves.forEach(move => this.revertMove(move))
      this.pendingMoves = []
      this.moveDialog = false
      this.editMode = false
      this.renderConexiones()
      this.renderEnlaces()
      this.renderCuartos()
      this.notify('Cambios de ubicación descartados')
    },

    async saveMoves () {
      if (!this.pendingMoves.length || this.savingUbicacion) return
      const moves = this.pendingMoves.slice()
      this.savingUbicacion = true

      // Secuencial con reintento: evita fallos transitorios al guardar varios.
      const failed = []
      for (const move of moves) {
        let saved = false
        let lastError = null
        for (let attempt = 0; attempt < 2 && !saved; attempt++) {
          try {
            await GisService.moverCuarto(move.id, move.latitud, move.longitud)
            saved = true
          } catch (error) {
            lastError = error
          }
        }
        if (saved) {
          this.applyCuartoUbicacion(move)
        } else {
          failed.push(move)
          this.revertMove(move)
          const detail =
            lastError && lastError.response && lastError.response.data &&
            lastError.response.data.detail
          if (detail) this.notify(detail, 'error')
        }
      }

      this.savingUbicacion = false
      this.moveDialog = false

      if (failed.length) {
        this.pendingMoves = failed
        this.notify(
          `No se pudieron guardar ${failed.length} cambio(s) de ubicación`,
          'error'
        )
        await this.refreshRutas()
        this.renderCuartos()
        return
      }

      this.pendingMoves = []
      this.editMode = false
      await this.refreshRutas()
      this.renderCuartos()
      this.notify(
        `Ubicación actualizada: ${moves.map(move => move.codigo).join(', ')}`,
        'success'
      )
    },

    applyCuartoUbicacion (move) {
      const feature = this.cuartosGeo.features.find(
        item => item.properties.id === move.id
      )
      if (feature) {
        feature.properties.latitud = move.latitud
        feature.properties.longitud = move.longitud
        feature.properties.geolocalizado = true
        delete feature.properties._placing
        feature.geometry = {
          type: 'Point',
          coordinates: [move.longitud, move.latitud]
        }
      }
      if (this.detalleCuarto && this.detalleCuarto.id === move.id) {
        this.detalleCuarto.latitud = move.latitud
        this.detalleCuarto.longitud = move.longitud
      }
    },

    async refreshRutas () {
      // Las rutas de fibra dependen de las coordenadas: se recargan.
      const results = await Promise.allSettled([
        GisService.conexiones(),
        GisService.enlaces()
      ])
      if (results[0].status === 'fulfilled') {
        this.conexionesGeo = results[0].value.data
        this.renderConexiones()
      }
      if (results[1].status === 'fulfilled') {
        this.enlacesGeo = results[1].value.data
        this.renderEnlaces()
      }
    },

    renderConexiones () {
      if (!this.layerConexiones) return
      this.layerConexiones.clearLayers()

      this.conexionesGeo.features.forEach(feature => {
        const coordinates = this.toLatLngs(feature.geometry)
        if (coordinates.length < 2) return
        const properties = feature.properties

        // Halo blanco para que el cable resalte sobre el mapa base.
        L.polyline(coordinates, {
          color: '#ffffff',
          weight: Math.min(9, 4 + (Number(properties.cant_hilos) || 0) / 12),
          opacity: 0.75,
          interactive: false
        }).addTo(this.layerConexiones)

        const line = L.polyline(coordinates, {
          color: '#1E88E5',
          weight: Math.min(7, 2 + (Number(properties.cant_hilos) || 0) / 12),
          opacity: 0.85
        })

        line.bindTooltip(
          `Cable <b>${this.escapeHtml(properties.cable || '—')}</b>` +
            `${properties.cant_hilos ? ` · ${properties.cant_hilos} hilos` : ''}<br>` +
            `${this.escapeHtml(properties.odf_a || '—')} → ` +
            `${this.escapeHtml(properties.odf_b || '—')}`
        )
        line.on('click', () => this.selectCuartoPorConexion(properties))
        line.addTo(this.layerConexiones)
      })
    },

    renderEnlaces () {
      if (!this.layerEnlaces) return
      this.layerEnlaces.clearLayers()

      this.enlacesGeo.features.forEach(feature => {
        const coordinates = this.toLatLngs(feature.geometry)
        if (coordinates.length < 2) return
        const properties = feature.properties

        // Halo blanco bajo la línea punteada del enlace.
        L.polyline(coordinates, {
          color: '#ffffff',
          weight: 7,
          opacity: 0.7,
          interactive: false
        }).addTo(this.layerEnlaces)

        const line = L.polyline(coordinates, {
          color: properties.completo ? '#6A1B9A' : '#FB8C00',
          weight: 4,
          opacity: 0.95,
          dashArray: '9 6'
        })

        line.bindTooltip(
          `Enlace <b>${this.escapeHtml(properties.codigo_enlace)}</b><br>` +
            `${this.escapeHtml(properties.servicio || 'Sin servicio')} · ` +
            `${properties.completo ? 'completo' : 'incompleto'}`
        )
        line.on('click', () => this.selectEnlace(properties.id))
        line.addTo(this.layerEnlaces)
      })
    },

    toLatLngs (geometry) {
      if (!geometry || !geometry.coordinates) return []
      // GeoJSON: [lng, lat] -> Leaflet: [lat, lng]
      return geometry.coordinates.map(coord => [coord[1], coord[0]])
    },

    // ===================== Estilos =====================
    markerColor (properties) {
      // Un cuarto deshabilitado siempre se pinta en rojo, sin importar el
      // modo de color (estado u ocupación). Así coincide con la leyenda.
      if (properties.estado !== 1) {
        return '#E53935'
      }
      if (this.colorMode === COLOR_MODE_OCUPACION) {
        if (!properties.puertos_total) return '#90A4AE'
        return this.occupancyColor(properties.ocupacion)
      }
      return '#43A047'
    },

    occupancyColor (value) {
      const percent = Number(value) || 0
      if (percent >= 80) return '#E53935'
      if (percent >= 50) return '#FB8C00'
      return '#43A047'
    },

    // ===================== Filtros =====================
    matchesFilter (properties) {
      if (!this.search) return true
      const term = this.search.toString().toLowerCase()
      return [properties.codigo, properties.descripcion, properties.piso]
        .filter(Boolean)
        .some(value => value.toString().toLowerCase().includes(term))
    },

    // ===================== Selección =====================
    async selectCuarto (id) {
      this.selection = { type: 'cuarto', id }
      this.detalleCuarto = null
      this.detalleEnlace = null
      this.highlightLayer.clearLayers()
      this.highlightMarker(id)

      this.loadingDetalle = true
      try {
        const { data } = await GisService.cuartoDetalle(id)
        this.detalleCuarto = data
        if (this.markersById[id] && this.map) {
          this.map.flyTo(this.markersById[id].getLatLng(), Math.max(this.map.getZoom(), 15), {
            duration: 0.6
          })
        }
      } catch (error) {
        console.error('Error cargando detalle del cuarto:', error)
        this.notify('No se pudo cargar el detalle del cuarto', 'error')
      } finally {
        this.loadingDetalle = false
      }
    },

    selectCuartoPorConexion (properties) {
      // Al hacer clic en un cable, seleccionamos el ODF A si está disponible.
      if (properties.cuarto_a) {
        const feature = this.cuartosGeo.features.find(
          item => item.properties.codigo === properties.cuarto_a
        )
        if (feature) this.selectCuarto(feature.properties.id)
      }
    },

    async selectEnlace (id) {
      this.selection = { type: 'enlace', id }
      this.detalleEnlace = null
      this.detalleCuarto = null
      this.resetMarkerHighlight()

      this.loadingDetalle = true
      try {
        const { data } = await GisService.enlaceRuta(id)
        this.detalleEnlace = data
        this.highlightRoute(data.geometry)
      } catch (error) {
        console.error('Error cargando la ruta del enlace:', error)
        this.notify('No se pudo cargar la ruta del enlace', 'error')
      } finally {
        this.loadingDetalle = false
      }
    },

    highlightMarker (id) {
      this.resetMarkerHighlight()
      this.selectedMarkerId = id
      const marker = this.markersById[id]
      if (!marker) return
      const element = marker.getElement && marker.getElement()
      if (element) element.classList.add('cuarto-pin-wrap--selected')
      if (marker.setZIndexOffset) marker.setZIndexOffset(1000)
      if (typeof marker.bringToFront === 'function') marker.bringToFront()
    },

    resetMarkerHighlight () {
      if (this.selectedMarkerId && this.markersById[this.selectedMarkerId]) {
        const marker = this.markersById[this.selectedMarkerId]
        const element = marker.getElement && marker.getElement()
        if (element) element.classList.remove('cuarto-pin-wrap--selected')
        if (marker.setZIndexOffset) marker.setZIndexOffset(0)
      }
      this.selectedMarkerId = null
    },

    highlightRoute (geometry) {
      if (!this.highlightLayer) return
      this.highlightLayer.clearLayers()
      const coordinates = this.toLatLngs(geometry)
      if (coordinates.length < 2) return

      L.polyline(coordinates, {
        color: '#FFD600',
        weight: 8,
        opacity: 0.65
      }).addTo(this.highlightLayer)

      if (this.map) {
        this.map.fitBounds(L.latLngBounds(coordinates), { padding: [40, 40] })
      }
    },

    clearSelection () {
      this.selection = null
      this.detalleCuarto = null
      this.detalleEnlace = null
      if (this.highlightLayer) this.highlightLayer.clearLayers()
      this.resetMarkerHighlight()
    },

    focusCuarto (id) {
      const marker = this.markersById[id]
      if (marker && this.map) {
        this.map.flyTo(marker.getLatLng(), 16, { duration: 0.6 })
      }
      this.selectCuarto(id)
    },

    fitToData () {
      if (!this.map) return

      // Con mapa base vectorial se encuadra el área completa (p. ej. refinería).
      if (this.vectorBasemap && this.basemapMeta && this.basemapMeta.bounds) {
        const bounds = this.basemapMeta.bounds
        this.map.fitBounds(
          L.latLngBounds(
            [bounds[0][1], bounds[0][0]],
            [bounds[1][1], bounds[1][0]]
          ),
          { padding: [30, 30] }
        )
        return
      }

      const points = this.cuartosGeo.features
        .filter(feature => feature.geometry)
        .map(feature => [
          feature.properties.latitud,
          feature.properties.longitud
        ])

      if (!points.length) {
        this.map.setView(this.resolveCenter(), this.resolveZoom())
        return
      }
      if (points.length === 1) {
        this.map.setView(points[0], 16)
        return
      }
      this.map.fitBounds(L.latLngBounds(points), { padding: [40, 40] })
    },

    // ===================== Utilidades =====================
    formatCoord (value) {
      return value === null || value === undefined ? '—' : Number(value).toFixed(6)
    },

    roundCoord (value) {
      return Number(Number(value).toFixed(7))
    },

    escapeHtml (value) {
      return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;')
    },

    notify (message, type = 'info') {
      if (this.$toast && this.$toast[type]) {
        this.$toast[type](message)
      }
    }
  }
}
</script>

<style scoped>
.header-card {
  border-radius: 12px;
}

.map-card {
  border-radius: 12px;
  overflow: hidden;
}

.gis-workspace {
  /* El mapa ocupa menos espacio en modo normal: la página no crece tanto y
     no hay que desplazarse para ver el panel lateral. En pantalla completa
     el workspace pasa a position: fixed y cubre todo el viewport. */
  --gis-map-height: clamp(440px, calc(100vh - 400px), 620px);
}

.map-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
  padding: 8px 12px;
}

.toolbar-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.toolbar-group--grow {
  flex: 1 1 380px;
}

.toolbar-chips {
  flex-wrap: wrap;
}

.map-search {
  max-width: 240px;
  flex: 1 1 180px;
}

.map-select {
  max-width: 170px;
  flex: 0 0 150px;
}

.map-switch {
  margin: 0;
  padding-top: 0;
  max-width: 132px;
}

.map-wrap {
  position: relative;
  height: var(--gis-map-height);
  background: #e8eef3;
}

.map-canvas {
  width: 100%;
  height: 100%;
  z-index: 1;
}

.map-edit-hint {
  position: absolute;
  top: 12px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 450;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 4px;
  max-width: calc(100% - 24px);
  padding: 4px 6px 4px 12px;
  border-radius: 12px;
  background: #fff8e1;
  border: 1px solid #ffcc80;
  color: #6d4c41;
  font-size: 0.8rem;
}

/* Pines de cuartos (marcadores visibles) */
::v-deep .cuarto-pin-wrap {
  background: transparent;
  border: 0;
}

::v-deep .cuarto-pin {
  position: relative;
  width: 34px;
  height: 42px;
  display: flex;
  justify-content: center;
}

::v-deep .cuarto-pin__dot {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--pin-color, #1E88E5);
  color: #ffffff;
  font-size: 18px;
  line-height: 1;
  border: 2px solid #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.45);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

::v-deep .cuarto-pin__tip {
  position: absolute;
  bottom: 2px;
  width: 0;
  height: 0;
  border-left: 7px solid transparent;
  border-right: 7px solid transparent;
  border-top: 12px solid var(--pin-color, #1E88E5);
  filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.3));
}

::v-deep .cuarto-pin-wrap:hover .cuarto-pin__dot {
  transform: scale(1.12);
  box-shadow: 0 3px 9px rgba(0, 0, 0, 0.5);
}

::v-deep .cuarto-pin-wrap--selected .cuarto-pin__dot {
  transform: scale(1.15);
  box-shadow: 0 0 0 3px #212121, 0 3px 9px rgba(0, 0, 0, 0.55);
}

/* Pin provisional de un cuarto aún sin ubicación en la base de datos */
::v-deep .cuarto-pin-wrap--ghost .cuarto-pin__dot {
  border-style: dashed;
}

/* Círculo de agrupación de cuartos a zoom lejano */
::v-deep .cuarto-cluster {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: rgba(30, 136, 229, 0.85);
  border: 2px solid #ffffff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.4);
  color: #ffffff;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.15s ease;
}

::v-deep .cuarto-cluster:hover {
  transform: scale(1.08);
  background: rgba(21, 101, 192, 0.92);
}

::v-deep .cuarto-pin-wrap--editable .cuarto-pin__dot {
  cursor: grab;
}

::v-deep .cuarto-pin-wrap--editable:active .cuarto-pin__dot {
  cursor: grabbing;
}

/* Etiquetas permanentes de los cuartos.
   La etiqueta se dibuja en un painel sobre el pin (z-index 650) y capturaba el
   mousedown, impidiendo arrastrar el cuarto en modo edición. */
::v-deep .cuarto-label,
::v-deep .cuarto-tooltip {
  pointer-events: none;
}

::v-deep .cuarto-label {
  background: rgba(33, 33, 33, 0.88);
  color: #ffffff;
  border: 0;
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.4);
}

::v-deep .cuarto-label.leaflet-tooltip-top::before,
::v-deep .cuarto-label.leaflet-tooltip-bottom::before {
  display: none;
}

.coord-table {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
}

.move-table {
  max-height: 260px;
  overflow-y: auto;
}

.map-overlay {
  position: absolute;
  inset: 0;
  z-index: 500;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.72);
  backdrop-filter: blur(1px);
}

.map-empty {
  position: absolute;
  inset: 0;
  z-index: 400;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: rgba(255, 255, 255, 0.8);
  padding: 24px;
}

.map-legend {
  position: absolute;
  right: 12px;
  bottom: 24px;
  z-index: 400;
  background: rgba(255, 255, 255, 0.94);
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 12px;
  line-height: 1.5;
  min-width: 140px;
  max-width: calc(100% - 24px);
}

.map-legend--collapsed {
  min-width: 0;
  padding: 4px 10px;
}

.legend-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  user-select: none;
  outline: none;
}

.legend-head:hover {
  color: #1565C0;
}

.legend-body {
  margin-top: 4px;
}

.legend-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.legend-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 1px solid #ffffff;
}

.legend-line {
  display: inline-block;
  width: 18px;
  height: 3px;
  border-radius: 2px;
}

/* La línea punteada se dibuja con el color de su variable --leg (definida
   inline). Antes usaba currentColor, que heredaba el blanco del mapa y las
   rayas se confundían con el fondo de la leyenda. */
.legend-line.dashed {
  background-image: repeating-linear-gradient(
    to right,
    var(--leg, #616161) 0,
    var(--leg, #616161) 4px,
    transparent 4px,
    transparent 7px
  );
  background-color: transparent !important;
}

.legend-area {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 2px;
  border: 1px solid #999999;
}

.legend-sep {
  border-top: 1px solid #e0e0e0;
}

.detail-card {
  border-radius: 12px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.detail-body {
  max-height: var(--gis-map-height);
  overflow-y: auto;
}

/* ===================== Pantalla completa del mapa ===================== */
.gis-workspace--fullscreen {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 2000;
  padding: 10px 14px;
  background: #eef2f6;
  overflow: hidden;
}

.gis-workspace--fullscreen .workspace-row {
  margin: 0;
  height: 100%;
}

.gis-workspace--fullscreen .map-col,
.gis-workspace--fullscreen .side-col {
  height: 100%;
  padding: 6px;
  display: flex;
}

.gis-workspace--fullscreen .map-card,
.gis-workspace--fullscreen .detail-card {
  width: 100%;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.gis-workspace--fullscreen .map-wrap {
  height: auto;
  flex: 1 1 auto;
  min-height: 0;
}

.gis-workspace--fullscreen .detail-body {
  max-height: none;
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
}

@media (min-width: 1264px) {
  .gis-workspace--fullscreen .workspace-row {
    flex-wrap: nowrap;
  }
}

@media (max-width: 1263px) {
  .gis-workspace--fullscreen {
    overflow-y: auto;
  }
  .gis-workspace--fullscreen .map-col {
    height: auto;
  }
  .gis-workspace--fullscreen .map-card {
    height: calc(100vh - 30px);
  }
  .gis-workspace--fullscreen .side-col {
    height: auto;
  }
  .gis-workspace--fullscreen .detail-card {
    height: auto;
  }
  .gis-workspace--fullscreen .detail-body {
    max-height: 420px;
  }
}

.list-scroll {
  max-height: 240px;
  overflow-y: auto;
}

.list-scroll--tight {
  max-height: 200px;
}

/* Cabecera plegable del apartado de cuartos sin ubicar */
.sin-ubicar-head {
  display: flex;
  align-items: center;
  width: 100%;
  padding: 2px 0;
  background: transparent;
  border: 0;
  cursor: pointer;
}

.sin-ubicar-head:hover span {
  color: rgba(0, 0, 0, 0.87);
}

/* Ajustes de Leaflet dentro de Vuetify */
::v-deep .leaflet-container {
  font-family: inherit;
}

::v-deep .leaflet-tooltip {
  font-size: 12px;
  line-height: 1.35;
}

@media (max-width: 1264px) {
  .detail-body {
    max-height: 420px;
  }
}

@media (max-width: 600px) {
  .map-wrap {
    height: 460px;
  }
  .map-search,
  .map-select {
    max-width: none;
    flex: 1 1 100%;
  }
}
</style>

<style>
/* Los overlays de Vuetify (menús, diálogos, avisos y tooltips) se montan fuera
   del workspace del mapa. En pantalla completa (z-index 2000) el diálogo de
   guardar o el aviso de confirmación de ubicación quedaban por debajo y sus
   acciones parecía que no hacían nada. Se elevan sobre el modo pantalla
   completa. */
.v-tooltip__content,
.v-menu__content,
.v-dialog__content,
.v-overlay,
.v-snack {
  z-index: 2005 !important;
}
</style>
