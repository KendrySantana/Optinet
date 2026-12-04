<template>
  <v-dialog
    :value="visible"
    max-width="1480"
    persistent
    scrollable
    @input="handleDialogInput"
  >
    <v-card class="topology-dialog">
      <v-toolbar flat color="white">
        <v-toolbar-title class="d-flex align-center">
          <v-icon color="primary" class="mr-3">mdi-graph-outline</v-icon>
          Topologia del Enlace
        </v-toolbar-title>
        <v-spacer></v-spacer>
        <v-chip
          v-if="topology.enlace"
          color="primary"
          text-color="white"
          class="mr-3"
        >
          {{ topology.enlace.codigo_enlace }}
        </v-chip>
        <v-btn icon color="primary" :loading="loading" @click="loadTopology">
          <v-icon>mdi-refresh</v-icon>
        </v-btn>
        <v-btn icon @click="$emit('close')">
          <v-icon>mdi-close</v-icon>
        </v-btn>
      </v-toolbar>

      <v-divider></v-divider>

      <v-card-text class="pa-4">
        <v-alert v-if="error" type="error" dense outlined class="mb-4">
          {{ error }}
        </v-alert>

        <v-row class="mb-3">
          <v-col cols="12" md="8">
            <div class="d-flex flex-wrap">
              <v-chip class="mr-2 mb-2" color="green lighten-5" text-color="green darken-3">
                <v-icon left small>mdi-vector-link</v-icon>
                {{ topology.summary.total_relaciones || 0 }} relaciones
              </v-chip>
              <v-chip class="mr-2 mb-2" color="blue lighten-5" text-color="blue darken-3">
                <v-icon left small>mdi-vector-polyline</v-icon>
                {{ topology.summary.total_nodos || 0 }} nodos
              </v-chip>
              <v-chip class="mr-2 mb-2" color="purple lighten-5" text-color="purple darken-3">
                <v-icon left small>mdi-sitemap</v-icon>
                {{ topology.summary.total_segmentos || 0 }} segmentos
              </v-chip>
              <v-chip class="mr-2 mb-2" color="teal lighten-5" text-color="teal darken-3">
                <v-icon left small>mdi-ray-start-end</v-icon>
                {{ topology.summary.segmentos_ruta_principal || 0 }} ruta principal
              </v-chip>
              <v-chip class="mr-2 mb-2" color="amber lighten-5" text-color="amber darken-4">
                <v-icon left small>mdi-source-branch</v-icon>
                {{ topology.summary.segmentos_derivados || 0 }} derivaciones
              </v-chip>
              <v-chip class="mr-2 mb-2" color="orange lighten-5" text-color="orange darken-3">
                <v-icon left small>mdi-door</v-icon>
                {{ topology.summary.total_cuartos || 0 }} cuartos
              </v-chip>
              <v-chip class="mr-2 mb-2" color="indigo lighten-5" text-color="indigo darken-3">
                <v-icon left small>mdi-server-network</v-icon>
                {{ topology.summary.total_activos || 0 }} activos
              </v-chip>
              <v-chip class="mr-2 mb-2" color="pink lighten-5" text-color="pink darken-3">
                <v-icon left small>mdi-connection</v-icon>
                {{ topology.summary.total_odfs || 0 }} ODFs
              </v-chip>
            </div>
          </v-col>
          <v-col cols="12" md="4">
            <div class="legend-card pa-3">
              <div class="legend-title mb-2">Leyenda</div>
              <div class="legend-items">
                <span v-for="legend in legends" :key="legend.label" class="legend-item">
                  <span class="legend-dot" :style="{ backgroundColor: legend.color }"></span>
                  {{ legend.label }}
                </span>
              </div>
            </div>
          </v-col>
        </v-row>

        <v-row>
          <v-col cols="12" md="8">
            <v-card outlined class="graph-card">
              <v-card-text class="graph-wrapper pa-4">
                <div v-if="loading" class="graph-state">
                  <v-progress-circular indeterminate color="primary" size="56"></v-progress-circular>
                  <div class="mt-3 body-1">Construyendo topologia...</div>
                </div>

                <div v-else-if="!hasCardData && !hasGraphData" class="graph-state">
                  <v-icon color="grey lighten-1" size="72">mdi-graph-outline</v-icon>
                  <div class="mt-3 body-1 grey--text text--darken-1">
                    No hay datos suficientes para representar este enlace.
                  </div>
                </div>

                <div v-else class="cards-view">
                  <v-expansion-panels
                    v-if="hasCardData || branchGroups.length"
                    v-model="routeInfoPanels"
                    multiple
                    flat
                    class="route-info-panels"
                  >
                    <v-expansion-panel v-if="hasCardData" class="route-info-panel">
                      <v-expansion-panel-header>
                        <div class="cards-header compact">
                          <span>
                            <v-icon color="teal" class="mr-2">mdi-view-carousel-outline</v-icon>
                            Ruta principal
                          </span>
                          <v-chip x-small color="teal lighten-5" text-color="teal darken-3">
                            {{ mainCards.length }} cuartos
                          </v-chip>
                        </div>
                      </v-expansion-panel-header>
                      <v-expansion-panel-content>
                        <div class="route-track">
                          <template v-for="(card, index) in mainCards">
                            <div :key="card.id" class="topology-step">
                              <v-card
                                outlined
                                class="route-card"
                                :class="{ selected: selectedDetail && selectedDetail.title === card.detail.title }"
                                @click="selectCard(card)"
                              >
                                <v-card-title class="pb-1">
                                  <div>
                                    <div class="route-card-title">{{ card.title }}</div>
                                    <div class="route-card-subtitle">{{ card.subtitle }}</div>
                                  </div>
                                </v-card-title>
                                <v-card-text class="pt-0">
                                  <div
                                    v-for="field in card.fields"
                                    :key="`${card.id}-${field.label}`"
                                    class="route-card-field"
                                  >
                                    <span class="route-card-label">{{ field.label }}</span>
                                    <span class="route-card-value">{{ normalizeValue(field.value) }}</span>
                                  </div>
                                </v-card-text>
                              </v-card>
                              <div v-if="index < mainCards.length - 1" class="step-arrow">
                                <v-icon color="teal">mdi-arrow-right-thin</v-icon>
                              </div>
                            </div>
                          </template>
                        </div>
                      </v-expansion-panel-content>
                    </v-expansion-panel>

                    <v-expansion-panel v-if="branchGroups.length" class="route-info-panel">
                      <v-expansion-panel-header>
                        <div class="cards-header compact">
                          <span>
                            <v-icon color="amber darken-2" class="mr-2">mdi-source-branch</v-icon>
                            Derivaciones
                          </span>
                          <v-chip x-small color="amber lighten-5" text-color="amber darken-4">
                            {{ branchGroups.length }} grupos
                          </v-chip>
                        </div>
                      </v-expansion-panel-header>
                      <v-expansion-panel-content>
                        <div v-for="group in branchGroups" :key="group.id" class="branch-group">
                          <div class="branch-title">
                            {{ group.title }} <span class="branch-anchor">anclado en {{ group.anchor }}</span>
                          </div>
                          <div class="route-track branch-track">
                            <template v-for="(card, index) in group.cards">
                              <div :key="card.id" class="topology-step">
                                <v-card
                                  outlined
                                  class="route-card branch-card"
                                  :class="{ selected: selectedDetail && selectedDetail.title === card.detail.title }"
                                  @click="selectCard(card)"
                                >
                                  <v-card-title class="pb-1">
                                    <div>
                                      <div class="route-card-title">{{ card.title }}</div>
                                      <div class="route-card-subtitle">{{ card.subtitle }}</div>
                                    </div>
                                  </v-card-title>
                                  <v-card-text class="pt-0">
                                    <div
                                      v-for="field in card.fields"
                                      :key="`${card.id}-${field.label}`"
                                      class="route-card-field"
                                    >
                                      <span class="route-card-label">{{ field.label }}</span>
                                      <span class="route-card-value">{{ normalizeValue(field.value) }}</span>
                                    </div>
                                  </v-card-text>
                                </v-card>
                                <div v-if="index < group.cards.length - 1" class="step-arrow">
                                  <v-icon color="amber darken-2">mdi-arrow-right-thin</v-icon>
                                </div>
                              </div>
                            </template>
                          </div>
                        </div>
                      </v-expansion-panel-content>
                    </v-expansion-panel>
                  </v-expansion-panels>

                  <div v-if="hasGraphData" class="graph-section">
                    <div class="map-header mb-3">
                      <div class="cards-header">
                        <v-icon color="primary" class="mr-2">mdi-transit-connection-variant</v-icon>
                        Mapa Secuencial del Enlace
                      </div>
                      <div class="map-controls">
                        <v-btn icon small @click="zoomOutMap"><v-icon small>mdi-magnify-minus-outline</v-icon></v-btn>
                        <v-btn icon small @click="resetMapView"><v-icon small>mdi-fit-to-page-outline</v-icon></v-btn>
                        <v-btn icon small @click="zoomInMap"><v-icon small>mdi-magnify-plus-outline</v-icon></v-btn>
                      </div>
                    </div>

                    <div
                      class="graph-map"
                      @wheel.prevent="handleMapWheel"
                      @mousedown="startMapPan"
                      @mousemove="onMapPan"
                      @mouseup="endMapPan"
                      @mouseleave="endMapPan"
                    >
                      <div class="graph-map-canvas" :style="mapTransformStyle">
                        <svg
                          class="branch-svg"
                          :width="svgLayout.width"
                          :height="svgLayout.height"
                          xmlns="http://www.w3.org/2000/svg"
                        >
                          <g v-for="line in svgLayout.lines" :key="line.id">
                            <path
                              class="branch-line-hitbox"
                              :d="line.path"
                              @mouseenter="showEdgeTooltip(line.edge, $event)"
                              @mousemove="moveEdgeTooltip($event)"
                              @mouseleave="hideEdgeTooltip"
                              @click.stop="selectEdge(line.edge)"
                            />
                            <path
                              class="branch-line"
                              :class="getLineClass(line.edge)"
                              :d="line.path"
                              @mouseenter="showEdgeTooltip(line.edge, $event)"
                              @mousemove="moveEdgeTooltip($event)"
                              @mouseleave="hideEdgeTooltip"
                              @click.stop="selectEdge(line.edge)"
                            />
                            <text
                              v-if="line.label"
                              class="branch-line-label"
                              :x="line.labelX"
                              :y="line.labelY"
                              text-anchor="middle"
                              @mouseenter="showEdgeTooltip(line.edge, $event)"
                              @mousemove="moveEdgeTooltip($event)"
                              @mouseleave="hideEdgeTooltip"
                              @click.stop="selectEdge(line.edge)"
                            >
                              {{ line.label }}
                            </text>
                          </g>

                          <g v-for="room in svgLayout.rooms" :key="room.id">
                            <rect
                              class="room-box"
                              :class="getRoomBoxClass(room)"
                              :x="room.x"
                              :y="room.y"
                              :width="room.width"
                              :height="room.height"
                              rx="18"
                              ry="18"
                              @click="selectCard(room.card)"
                            />
                            <text class="room-title" :x="room.centerX" :y="room.y + 22" text-anchor="middle">
                              {{ room.title }}
                            </text>
                            <text class="room-subtitle" :x="room.centerX" :y="room.y + 40" text-anchor="middle">
                              {{ room.subtitle }}
                            </text>

                            <g v-if="room.active">
                              <rect
                                class="room-device active-device"
                                :class="getGraphNodeClass(room.active)"
                                :x="room.x + 16"
                                :y="room.y + 52"
                                :width="room.width - 32"
                                height="28"
                                rx="8"
                                ry="8"
                                @click.stop="selectNode(room.active)"
                              />
                              <text
                                class="device-label"
                                :x="room.centerX"
                                :y="room.y + 71"
                                text-anchor="middle"
                                @click.stop="selectNode(room.active)"
                              >
                                {{ room.active.name }}
                              </text>
                              <text
                                v-if="getNodePortsByDirection(room.active, 'in')"
                                class="device-port-label port-in-label"
                                :x="room.x + 24"
                                :y="room.y + 71"
                                text-anchor="start"
                                @click.stop="selectNode(room.active)"
                              >
                                PE {{ getNodePortsByDirection(room.active, 'in') }}
                              </text>
                              <text
                                v-if="getNodePortsByDirection(room.active, 'out')"
                                class="device-port-label port-out-label"
                                :x="room.rightX - 24"
                                :y="room.y + 71"
                                text-anchor="end"
                                @click.stop="selectNode(room.active)"
                              >
                                PS {{ getNodePortsByDirection(room.active, 'out') }}
                              </text>
                            </g>

                            <g v-for="connection in room.localConnections" :key="connection.id">
                              <path
                                class="branch-line"
                                :class="getLineClass(connection.edge)"
                                :d="connection.path"
                                @click.stop="selectEdge(connection.edge)"
                              />
                              <text
                                v-if="connection.label"
                                class="branch-line-label"
                                :x="connection.labelX"
                                :y="connection.labelY"
                                text-anchor="middle"
                                @click.stop="selectEdge(connection.edge)"
                              >
                                {{ connection.label }}
                              </text>
                            </g>

                            <g v-for="(odfNode, odfIndex) in room.odfs" :key="odfNode.id">
                              <rect
                                class="room-device odf-device"
                                :class="getGraphNodeClass(odfNode)"
                                :x="room.x + 16"
                                :y="room.y + 94 + (odfIndex * 32)"
                                :width="room.width - 32"
                                height="24"
                                rx="8"
                                ry="8"
                                @click.stop="selectNode(odfNode)"
                              />
                              <text
                                class="device-label"
                                :x="room.centerX"
                                :y="room.y + 110 + (odfIndex * 32)"
                                text-anchor="middle"
                                @click.stop="selectNode(odfNode)"
                              >
                                {{ odfNode.name }}
                              </text>
                              <text
                                v-if="getNodePortsByDirection(odfNode, 'in')"
                                class="device-port-label port-in-label"
                                :x="room.x + 24"
                                :y="room.y + 110 + (odfIndex * 32)"
                                text-anchor="start"
                                @click.stop="selectNode(odfNode)"
                              >
                                PE {{ getNodePortsByDirection(odfNode, 'in') }}
                              </text>
                              <text
                                v-if="getNodePortsByDirection(odfNode, 'out')"
                                class="device-port-label port-out-label"
                                :x="room.rightX - 24"
                                :y="room.y + 110 + (odfIndex * 32)"
                                text-anchor="end"
                                @click.stop="selectNode(odfNode)"
                              >
                                PS {{ getNodePortsByDirection(odfNode, 'out') }}
                              </text>
                            </g>
                          </g>
                        </svg>
                      </div>
                      <div
                        v-if="edgeTooltip.visible"
                        class="edge-tooltip"
                        :style="edgeTooltipStyle"
                      >
                        {{ edgeTooltip.text }}
                      </div>
                    </div>
                  </div>
                </div>
              </v-card-text>
            </v-card>
          </v-col>

          <v-col cols="12" md="4">
            <v-card outlined class="detail-card">
              <v-card-title class="subtitle-1 font-weight-bold">
                <v-icon color="primary" class="mr-2">mdi-information-outline</v-icon>
                Detalle del elemento
              </v-card-title>
              <v-divider></v-divider>
              <v-card-text>
                <div v-if="selectedDetail">
                  <v-chip small color="primary" text-color="white" class="mb-3">
                    {{ selectedDetail.type }}
                  </v-chip>
                  <div class="text-h6 mb-1">{{ selectedDetail.title }}</div>
                  <div v-if="selectedDetail.subtitle" class="caption grey--text text--darken-1 mb-4">
                    {{ selectedDetail.subtitle }}
                  </div>

                  <v-simple-table dense class="detail-table">
                    <tbody>
                      <tr v-for="field in selectedDetail.fields" :key="`${selectedDetail.title}-${field.label}`">
                        <td class="detail-label">{{ field.label }}</td>
                        <td class="detail-value">{{ normalizeValue(field.value) }}</td>
                      </tr>
                    </tbody>
                  </v-simple-table>
                </div>

                <div v-else class="empty-detail">
                  <v-icon color="grey lighten-1" size="64">mdi-cursor-default-click-outline</v-icon>
                  <p class="mt-3 mb-0 grey--text text--darken-1">
                    Seleccione un cuarto, activo, ODF o conexion para ver sus detalles.
                  </p>
                </div>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<script>
import EnlaceService from '../services/EnlaceService'

export default {
  name: 'EnlaceTopologyDialog',

  props: {
    visible: {
      type: Boolean,
      default: false
    },
    enlace: {
      type: Object,
      default: null
    }
  },

  data: () => ({
    loading: false,
    error: null,
    selectedDetail: null,
    selectedNodeId: null,
    selectedEdgeId: null,
    selectedEdge: null,
    routeInfoPanels: [],
    edgeTooltip: {
      visible: false,
      text: '',
      x: 0,
      y: 0
    },
    mapZoom: 1,
    mapOffsetX: 0,
    mapOffsetY: 0,
    isPanning: false,
    panStartX: 0,
    panStartY: 0,
    topology: {
      enlace: null,
      summary: {},
      cards: { main: [], branches: [] },
      nodes: [],
      edges: []
    },
    // leyenda
    legends: [
      { label: 'Activo', color: '#1e88e5' },
      { label: 'ODF', color: '#8e24aa' },
      { label: 'Conexion establecida', color: '#00c853' },
      { label: 'Conexion por inferencia', color: '#757575' },
      { label: 'Conexion no establecida', color: '#d32f2f' }
    ]
  }),

  computed: {
    hasCardData () {
      return this.mainCards.length > 0
    },

    hasGraphData () {
      return this.svgLayout.rooms.length > 0
    },

    mainCards () {
      return Array.isArray(this.topology.cards && this.topology.cards.main)
        ? this.topology.cards.main.filter(Boolean)
        : []
    },

    branchGroups () {
      return Array.isArray(this.topology.cards && this.topology.cards.branches)
        ? this.topology.cards.branches
          .filter(Boolean)
          .map(group => ({
            ...group,
            cards: Array.isArray(group.cards) ? group.cards.filter(Boolean) : []
          }))
        : []
    },

    nodes () {
      return Array.isArray(this.topology.nodes) ? this.topology.nodes : []
    },

    edges () {
      return Array.isArray(this.topology.edges) ? this.topology.edges : []
    },

    mapTransformStyle () {
      return {
        transform: `translate(${this.mapOffsetX}px, ${this.mapOffsetY}px) scale(${this.mapZoom})`,
        transformOrigin: 'top left'
      }
    },

    edgeTooltipStyle () {
      return {
        left: `${this.edgeTooltip.x}px`,
        top: `${this.edgeTooltip.y}px`
      }
    },

    svgLayout () {
      const roomWidth = 220
      const mainStartX = 70
      const mainGap = 118
      const mainY = 90
      const rooms = []
      const roomConnections = []
      const roomMap = {}
      const groupedRooms = {}
      const mainSequenceCards = []
      const branchSequenceCards = []

      this.mainCards.forEach((card, index) => {
        const roomName = this.getCardRoomName(card)
        if (!groupedRooms[roomName]) {
          groupedRooms[roomName] = {
            card,
            cards: [],
            index
          }
        }
        groupedRooms[roomName].cards.push(card)
        if (!mainSequenceCards.some(item => this.getCardRoomName(item) === roomName)) {
          mainSequenceCards.push(card)
        }
      })

      this.branchGroups.forEach(group => {
        ;(Array.isArray(group.cards) ? group.cards : []).forEach(card => {
          if (!card) return
          const roomName = this.getCardRoomName(card)
          if (!roomName) return
          if (!groupedRooms[roomName]) {
            groupedRooms[roomName] = {
              card,
              cards: [],
              index: mainSequenceCards.length
            }
          }
          groupedRooms[roomName].cards.push(card)
        })
      })

      const endpointA = mainSequenceCards[0] || null
      const endpointB = mainSequenceCards.length > 1 ? mainSequenceCards[mainSequenceCards.length - 1] : null
      this.branchGroups.forEach(group => {
        ;(Array.isArray(group.cards) ? group.cards : []).forEach(card => {
          if (!card) return
          const roomName = this.getCardRoomName(card)
          if (!roomName) return
          const isMainRoom = mainSequenceCards.some(item => this.getCardRoomName(item) === roomName)
          const isBranchRoom = branchSequenceCards.some(item => this.getCardRoomName(item) === roomName)
          if (!isMainRoom && !isBranchRoom) {
            branchSequenceCards.push(card)
          }
        })
      })
      const sequenceCards = this.orderCardsByConnectivity(
        [...mainSequenceCards, ...branchSequenceCards],
        endpointA,
        endpointB
      )

      sequenceCards.forEach((card, idx) => {
        const roomName = this.getCardRoomName(card)
        const group = groupedRooms[roomName]
        if (!group || !group.card) return
        const x = mainStartX + (idx * (roomWidth + mainGap))
        const roomHeight = this.getRoomHeightForCards(group.cards)
        const room = this.createRoomNode(
          group.card,
          x,
          mainY,
          roomWidth,
          roomHeight,
          mainSequenceCards.some(item => this.getCardRoomName(item) === roomName) ? 'main' : 'branch',
          roomName,
          group.cards
        )
        if (!room) return
        rooms.push(room)
        roomMap[roomName] = room
      })

      const roomPairKeys = new Set()
      this.getRoomConnections(['edge-main-segment-', 'edge-branch-segment-']).forEach(connection => {
        const sourceRoom = roomMap[connection.sourceRoom]
        const targetRoom = roomMap[connection.targetRoom]
        if (!sourceRoom || !targetRoom || sourceRoom.id === targetRoom.id) return
        const pairKey = this.getRoomPairKey(sourceRoom, targetRoom)
        if (roomPairKeys.has(pairKey)) return
        roomPairKeys.add(pairKey)
        roomConnections.push({
          id: `edge-${connection.edge.id}`,
          edge: connection.edge,
          sourceRoom,
          targetRoom
        })
      })

      const lines = roomConnections
        .map((connection, index) => {
          return this.createSequentialConnectionLine(
            connection.id,
            connection.edge,
            connection.sourceRoom,
            connection.targetRoom,
            index
          )
        })
        .filter(Boolean)

      const width = rooms.length ? Math.max(...rooms.map(room => room.rightX), 900) + 140 : 900
      const height = rooms.length ? Math.max(...rooms.map(room => room.bottomY), 360) + 120 : 360

      return { width, height, rooms, lines }
    }
  },

  watch: {
    visible: {
      immediate: true,
      handler (value) {
        if (value && this.enlace && this.enlace.id) {
          this.loadTopology()
        }
      }
    },

    enlace: {
      deep: true,
      handler (value) {
        if (this.visible && value && value.id) {
          this.loadTopology()
        }
      }
    }
  },

  methods: {
    handleDialogInput (value) {
      if (!value) this.$emit('close')
    },

    async loadTopology () {
      if (!this.enlace || !this.enlace.id) return

      this.loading = true
      this.error = null
      this.selectedDetail = null
      this.selectedNodeId = null
      this.selectedEdgeId = null
      this.selectedEdge = null
      this.resetMapView()

      try {
        const { data } = await EnlaceService.getTopology(this.enlace.id)
        this.topology = {
          enlace: data.enlace || null,
          summary: data.summary || {},
          cards: data.cards || { main: [], branches: [] },
          nodes: Array.isArray(data.nodes) ? data.nodes : [],
          edges: Array.isArray(data.edges) ? data.edges : []
        }
        if (this.mainCards.length > 0) {
          this.selectedDetail = this.mainCards[0].detail || null
        }
      } catch (error) {
        this.error = error && error.response && error.response.data && error.response.data.detail
          ? error.response.data.detail
          : 'No se pudo cargar la topologia del enlace.'
        this.topology = {
          enlace: null,
          summary: {},
          cards: { main: [], branches: [] },
          nodes: [],
          edges: []
        }
      } finally {
        this.loading = false
      }
    },

    extractField (detail, label) {
      if (!detail || !Array.isArray(detail.fields)) return null
      const field = detail.fields.find(item => item.label === label)
      return field ? field.value : null
    },

    getCardField (card, label) {
      if (!card || !Array.isArray(card.fields)) return null
      const field = card.fields.find(item => item.label === label)
      return field ? field.value : null
    },

    getNodeRoom (node) {
      const room = this.extractField(node && node.detail, 'Cuarto')
      return room
    },

    getCardActive (card) {
      const activeName = this.getCardField(card, 'Activo')
      const room = card ? card.title : null
      if (!activeName || activeName === 'No determinado automaticamente') return null
      return this.nodes.find(node =>
        node.category === 'Activo' &&
        node.name === activeName &&
        this.getNodeRoom(node) === room
      ) || null
    },

    getCardOdfs (card) {
      const room = card ? card.title : null
      const raw = this.getCardField(card, 'ODFs del cuarto') || this.getCardField(card, 'ODF')
      const namesFromCard = (!raw || raw === 'Sin ODF inferido' || raw === '-')
        ? []
        : String(raw)
          .split(',')
          .map(item => item.trim())
          .filter(Boolean)
      const matched = namesFromCard
        .map(name => this.nodes.find(node =>
          node.category === 'ODF' &&
          node.name === name &&
          this.getNodeRoom(node) === this.getCardRoomName(card)
        ))
        .filter(Boolean)
      if (matched.length) return matched

      const active = this.getCardActive(card)
      if (active) {
        const activeEdgeTargets = this.edges
          .filter(edge => edge && edge.source === active.id)
          .map(edge => this.nodes.find(node => node.id === edge.target))
          .filter(node => node && node.category === 'ODF' && this.getNodeRoom(node) === room)
        if (activeEdgeTargets.length) return activeEdgeTargets
      }

      const roomOdfs = this.nodes.filter(node =>
        node.category === 'ODF' &&
        this.getNodeRoom(node) === room
      )
      return roomOdfs.slice(0, 2)
    },

    getLocalEdge (card) {
      const active = this.getCardActive(card)
      const odf = this.getCardOdfs(card)[0]
      if (!active || !odf) return null
      return this.edges.find(edge =>
        edge.id &&
        edge.id.indexOf('edge-activo-') === 0 &&
        edge.source === active.id &&
        edge.target === odf.id
      ) || null
    },

    createInferredActiveOdfEdge (active, odf, card) {
      if (!active || !odf) return null
      const room = this.getCardRoomName(card)
      return {
        id: `edge-inferred-activo-${active.id}-odf-${odf.id}`,
        source: active.id,
        target: odf.id,
        animate: !!(this.topology.enlace && this.topology.enlace.estado === 1),
        inferred: true,
        localConnection: true,
        value: `Activo ${active.name} -> ${odf.name}`,
        label: '',
        detail: {
          type: 'Relacion',
          title: `${active.name} -> ${odf.name}`,
          subtitle: 'Conexion inferida en el mismo cuarto',
          fields: [
            { label: 'Cuarto', value: room },
            { label: 'Tipo', value: 'Conexion local activo a ODF' },
            { label: 'Activo', value: active.name },
            { label: 'ODF', value: odf.name },
            { label: 'Motivo', value: 'Inferida por coexistencia en el mismo cuarto.' }
          ]
        }
      }
    },

    getEdgeLabel (edge) {
      if (!edge) return ''
      if (typeof edge.label === 'string') return edge.label
      if (edge.label && typeof edge.label === 'object' && edge.label.formatter) return edge.label.formatter
      return edge.value || ''
    },

    getEdgeField (edge, label) {
      if (!edge || !edge.detail || !Array.isArray(edge.detail.fields)) return null
      const field = edge.detail.fields.find(item => item.label === label)
      return field ? field.value : null
    },

    getEdgesForNode (nodeId) {
      return this.edges.filter(edge => edge && (edge.source === nodeId || edge.target === nodeId))
    },

    getNodeById (nodeId) {
      return this.nodes.find(node => node.id === nodeId) || null
    },

    buildOdfNodeDetail (node) {
      const baseFields = Array.isArray(node && node.detail && node.detail.fields) ? [...node.detail.fields] : []
      const relatedEdges = this.getEdgesForNode(node.id)
        .filter(edge => edge && !String(edge.id || '').startsWith('edge-room-'))

      const conexiones = relatedEdges.map(edge => {
        const otherNodeId = edge.source === node.id ? edge.target : edge.source
        const otherNode = this.getNodeById(otherNodeId)
        const otherName = otherNode ? otherNode.name : otherNodeId
        const localPorts = edge.source === node.id
          ? this.getEdgeField(edge, 'Puertos origen') || this.getEdgeField(edge, 'Puertos origen conocidos')
          : this.getEdgeField(edge, 'Puertos destino') || this.getEdgeField(edge, 'Puertos destino conocidos')
        const remotePorts = edge.source === node.id
          ? this.getEdgeField(edge, 'Puertos destino') || this.getEdgeField(edge, 'Puertos destino conocidos')
          : this.getEdgeField(edge, 'Puertos origen') || this.getEdgeField(edge, 'Puertos origen conocidos')
        const tipo = this.getEdgeField(edge, 'Tipo') || (edge.inferred ? 'Conexion inferida' : 'Conexion')
        return `${otherName} | ${tipo} | puertos locales ${this.normalizeValue(localPorts)} | puertos remotos ${this.normalizeValue(remotePorts)}`
      })

      baseFields.push({
        label: 'Conectado con',
        value: conexiones.length ? conexiones : ['Sin conexiones detectadas']
      })

      return {
        ...(node.detail || {}),
        fields: baseFields
      }
    },

    findEdgeBetweenRooms (fromRoom, toRoom, prefix) {
      return this.edges.find(edge => {
        if (!edge || !edge.id || !fromRoom || !toRoom) return false
        if (prefix && edge.id.indexOf(prefix) !== 0) return false
        const source = this.nodes.find(node => node.id === edge.source)
        const target = this.nodes.find(node => node.id === edge.target)
        return this.getNodeRoom(source) === fromRoom && this.getNodeRoom(target) === toRoom
      }) || null
    },

    findOrCreateConnection (fromCard, toCard, relationType, prefix) {
      const real = this.findEdgeBetweenRooms(fromCard.title, toCard.title, prefix)
      if (real) return real
      const reverse = this.findEdgeBetweenRooms(toCard.title, fromCard.title, prefix)
      if (reverse) {
        return {
          ...reverse,
          id: `directed-${reverse.id}-${fromCard.id}-${toCard.id}`,
          source: reverse.target,
          target: reverse.source,
          reversedDirection: true
        }
      }
      return null
    },

    getRoomHeightForCards (cards) {
      let odfCount = 0
      ;(Array.isArray(cards) ? cards : []).forEach(card => {
        odfCount = Math.max(odfCount, this.getCardOdfs(card).length)
      })
      return Math.max(162, 116 + (Math.max(odfCount, 1) * 32))
    },

    getSequentialBranchCards (group) {
      if (!group || !Array.isArray(group.cards)) return []
      const anchorTitle = this.findBranchAnchor(group)
      const returnTitle = this.findBranchReturn(group, anchorTitle)
      const sequence = []
      if (anchorTitle) {
        const anchorCard = this.mainCards.find(card => card.title === anchorTitle)
        if (anchorCard) sequence.push(anchorCard)
      }
      group.cards.forEach(card => {
        if (!card) return
        const exists = sequence.some(item => this.getCardRoomName(item) === this.getCardRoomName(card))
        if (!exists) sequence.push(card)
      })
      if (returnTitle) {
        const returnCard = this.mainCards.find(card => card.title === returnTitle)
        const exists = returnCard
          ? sequence.some(item => this.getCardRoomName(item) === this.getCardRoomName(returnCard))
          : false
        if (returnCard && !exists) sequence.push(returnCard)
      }
      return sequence
    },

    orderCardsByConnectivity (cards, endpointA, endpointB) {
      const uniqueCards = []
      const cardByRoom = {}
      ;(Array.isArray(cards) ? cards : []).forEach(card => {
        const roomName = this.getCardRoomName(card)
        if (!roomName || cardByRoom[roomName]) return
        cardByRoom[roomName] = card
        uniqueCards.push(card)
      })

      const startRoom = this.getCardRoomName(endpointA)
      const endRoom = this.getCardRoomName(endpointB)
      if (!startRoom) return uniqueCards

      const validRooms = new Set(uniqueCards.map(card => this.getCardRoomName(card)).filter(Boolean))
      const adjacency = {}
      this.getRoomConnections(['edge-main-segment-', 'edge-branch-segment-']).forEach(connection => {
        if (!connection || !validRooms.has(connection.sourceRoom) || !validRooms.has(connection.targetRoom)) return
        if (!adjacency[connection.sourceRoom]) adjacency[connection.sourceRoom] = []
        if (adjacency[connection.sourceRoom].indexOf(connection.targetRoom) < 0) {
          adjacency[connection.sourceRoom].push(connection.targetRoom)
        }
      })

      const orderedRooms = []
      const visited = new Set()
      const visit = roomName => {
        if (!roomName || visited.has(roomName) || !validRooms.has(roomName)) return
        if (endRoom && roomName === endRoom) return
        visited.add(roomName)
        orderedRooms.push(roomName)

        const neighbors = adjacency[roomName] || []
        neighbors.forEach(neighbor => {
          if (neighbor !== endRoom) visit(neighbor)
        })
      }

      visit(startRoom)

      uniqueCards.forEach(card => {
        const roomName = this.getCardRoomName(card)
        if (roomName && roomName !== endRoom && !visited.has(roomName)) {
          visited.add(roomName)
          orderedRooms.push(roomName)
        }
      })

      if (endRoom && cardByRoom[endRoom]) {
        orderedRooms.push(endRoom)
      }

      return orderedRooms
        .map(roomName => cardByRoom[roomName])
        .filter(Boolean)
    },

    connectSequentialCards (cards, roomMap, idPrefix, relationType, edgePrefix) {
      const connections = []
      const sequence = (Array.isArray(cards) ? cards : [])
        .filter(Boolean)
        .filter((card, index, source) => source.findIndex(item => this.getCardRoomName(item) === this.getCardRoomName(card)) === index)
      for (let index = 0; index < sequence.length - 1; index += 1) {
        const fromCard = sequence[index]
        const toCard = sequence[index + 1]
        const fromRoom = roomMap[this.getCardRoomName(fromCard)]
        const toRoom = roomMap[this.getCardRoomName(toCard)]
        const edge = this.findOrCreateConnection(fromCard, toCard, relationType, edgePrefix)
        if (fromRoom && toRoom && edge) {
          connections.push({
            id: `${idPrefix}-${edge.id}`,
            edge,
            sourceRoom: fromRoom,
            targetRoom: toRoom
          })
        }
      }
      return connections
    },

    createSequentialConnectionLine (id, edge, sourceRoom, targetRoom, lineIndex = 0) {
      if (!edge || !sourceRoom || !targetRoom) return null
      const rowOffset = ((lineIndex % 3) - 1) * 8
      const goesRight = targetRoom.centerX >= sourceRoom.centerX
      const start = {
        x: goesRight ? sourceRoom.rightX : sourceRoom.leftX,
        y: sourceRoom.centerY + rowOffset
      }
      const end = {
        x: goesRight ? targetRoom.leftX : targetRoom.rightX,
        y: targetRoom.centerY + rowOffset
      }
      const midX = (start.x + end.x) / 2
      const points = sourceRoom.y === targetRoom.y
        ? [start, end]
        : [
          start,
          { x: midX, y: start.y },
          { x: midX, y: end.y },
          end
        ]
      const path = points.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`).join(' ')
      return this.createLine(
        id,
        edge,
        path,
        midX,
        ((start.y + end.y) / 2) - 10
      )
    },

    createSyntheticConnection (fromCard, toCard, relationType) {
      if (!fromCard || !toCard) return null
      const healthy = this.isSyntheticHealthy(fromCard, toCard)
      return {
        id: `synthetic-${fromCard.id}-${toCard.id}-${relationType.toLowerCase()}`,
        source: `card-${fromCard.id}`,
        target: `card-${toCard.id}`,
        animate: healthy,
        label: `${fromCard.title} -> ${toCard.title}`,
        value: `${fromCard.title} -> ${toCard.title}`,
        detail: {
          type: 'Relacion',
          title: `${fromCard.title} -> ${toCard.title}`,
          subtitle: relationType,
          fields: [
            { label: 'Origen', value: fromCard.title },
            { label: 'Destino', value: toCard.title },
            { label: 'Tipo', value: relationType },
            { label: 'Estado', value: healthy ? 'Conexion establecida' : 'Conexion no establecida' }
          ]
        }
      }
    },

    getCardRoomName (card) {
      if (!card) return null
      return card.room_id || card.title || null
    },

    groupCardsByRoom (cards) {
      const groups = []
      const indexByRoom = {}
      ;(Array.isArray(cards) ? cards : []).forEach(card => {
        const roomName = this.getCardRoomName(card)
        if (!roomName) return
        if (indexByRoom[roomName] === undefined) {
          indexByRoom[roomName] = groups.length
          groups.push({
            roomName,
            card,
            cards: [card]
          })
          return
        }
        groups[indexByRoom[roomName]].cards.push(card)
      })
      return groups
    },

    getRoomConnections (prefixes = []) {
      return this.edges
        .filter(edge => {
          if (!edge || !edge.id) return false
          if (!Array.isArray(prefixes) || !prefixes.length) return true
          return prefixes.some(prefix => edge.id.indexOf(prefix) === 0)
        })
        .map(edge => {
          const sourceNode = this.nodes.find(node => node.id === edge.source)
          const targetNode = this.nodes.find(node => node.id === edge.target)
          const sourceRoom = this.getNodeRoom(sourceNode)
          const targetRoom = this.getNodeRoom(targetNode)
          if (!sourceRoom || !targetRoom || sourceRoom === targetRoom) return null
          return { edge, sourceRoom, targetRoom }
        })
        .filter(Boolean)
    },

    getPreferredBranchX (roomName, connections, mainMap) {
      const mainXs = (Array.isArray(connections) ? connections : [])
        .filter(connection => connection.sourceRoom === roomName || connection.targetRoom === roomName)
        .map(connection => {
          const neighborRoom = connection.sourceRoom === roomName ? connection.targetRoom : connection.sourceRoom
          return mainMap[neighborRoom] ? mainMap[neighborRoom].x : null
        })
        .filter(value => value !== null)

      if (mainXs.length) {
        return mainXs.reduce((sum, value) => sum + value, 0) / mainXs.length
      }

      return 60 + Object.keys(mainMap).length * 360
    },

    getRoomPairKey (sourceRoom, targetRoom) {
      if (!sourceRoom || !targetRoom) return ''
      return [sourceRoom.id, targetRoom.id].sort().join('::')
    },

    getParallelOffset (index, total) {
      if (!total || total <= 1) return 0
      return (index - ((total - 1) / 2)) * 18
    },

    buildConnectionPorts (connections) {
      const endpoints = {}
      const sideCounts = {}
      const connectionById = {}

      ;(Array.isArray(connections) ? connections : []).forEach(connection => {
        if (!connection || !connection.sourceRoom || !connection.targetRoom) return
        connectionById[connection.id] = connection
        const sourceSide = this.getRoomConnectionSide(connection.sourceRoom, connection.targetRoom)
        const targetSide = this.getRoomConnectionSide(connection.targetRoom, connection.sourceRoom)
        endpoints[connection.id] = {
          sourceSide,
          targetSide
        }
        ;[
          { room: connection.sourceRoom, side: sourceSide, key: 'sourceSlot' },
          { room: connection.targetRoom, side: targetSide, key: 'targetSlot' }
        ].forEach(endpoint => {
          const sideKey = `${endpoint.room.id}::${endpoint.side}`
          const slot = sideCounts[sideKey] || 0
          sideCounts[sideKey] = slot + 1
          endpoints[connection.id][endpoint.key] = slot
        })
      })

      const sideIndexes = {}
      Object.keys(sideCounts).forEach(key => {
        sideIndexes[key] = sideCounts[key]
      })

      Object.keys(endpoints).forEach(id => {
        const endpoint = endpoints[id]
        const connection = connectionById[id]
        if (!connection) return
        endpoint.sourceTotal = sideIndexes[`${connection.sourceRoom.id}::${endpoint.sourceSide}`] || 1
        endpoint.targetTotal = sideIndexes[`${connection.targetRoom.id}::${endpoint.targetSide}`] || 1
      })

      return endpoints
    },

    getRoomConnectionSide (fromRoom, toRoom) {
      if (!fromRoom || !toRoom) return 'right'
      const dx = toRoom.centerX - fromRoom.centerX
      const dy = toRoom.centerY - fromRoom.centerY
      if (Math.abs(dx) >= Math.abs(dy)) return dx >= 0 ? 'right' : 'left'
      return dy >= 0 ? 'bottom' : 'top'
    },

    getSideSlotOffset (slot, total, step = 24) {
      if (!total || total <= 1) return 0
      return (slot - ((total - 1) / 2)) * step
    },

    getRoomSidePoint (room, side, slot = 0, total = 1) {
      const offset = this.getSideSlotOffset(slot, total)
      const horizontalPadding = 34
      const verticalPadding = 28

      if (side === 'left' || side === 'right') {
        const minY = room.topY + verticalPadding
        const maxY = room.bottomY - verticalPadding
        const y = Math.max(minY, Math.min(maxY, room.centerY + offset))
        return {
          x: side === 'left' ? room.leftX : room.rightX,
          y,
          side
        }
      }

      const minX = room.leftX + horizontalPadding
      const maxX = room.rightX - horizontalPadding
      const x = Math.max(minX, Math.min(maxX, room.centerX + offset))
      return {
        x,
        y: side === 'top' ? room.topY : room.bottomY,
        side
      }
    },

    getStubPoint (point, length = 28) {
      if (!point) return null
      if (point.side === 'left') return { x: point.x - length, y: point.y }
      if (point.side === 'right') return { x: point.x + length, y: point.y }
      if (point.side === 'top') return { x: point.x, y: point.y - length }
      return { x: point.x, y: point.y + length }
    },

    createRoomConnectionLine (id, edge, sourceRoom, targetRoom, siblingIndex = 0, siblingCount = 1, rooms = [], lineIndex = 0, ports = null) {
      if (!edge || !sourceRoom || !targetRoom) return null
      const geometry = this.createRoomConnectionPath(
        sourceRoom,
        targetRoom,
        this.getParallelOffset(siblingIndex, siblingCount),
        rooms,
        lineIndex,
        ports
      )
      if (!geometry) return null
      return this.createLine(
        id,
        edge,
        geometry.path,
        geometry.labelX,
        geometry.labelY
      )
    },

    createRoomConnectionPath (sourceRoom, targetRoom, offset = 0, rooms = [], lineIndex = 0, ports = null) {
      if (!sourceRoom || !targetRoom) return null
      const obstacleGap = 22
      const lineStep = 22
      const obstacles = this.getConnectionObstacles(rooms, sourceRoom, targetRoom, obstacleGap)
      const roomBounds = rooms && rooms.length
        ? {
          minX: Math.min(...rooms.map(room => room.leftX)),
          maxX: Math.max(...rooms.map(room => room.rightX)),
          minY: Math.min(...rooms.map(room => room.topY)),
          maxY: Math.max(...rooms.map(room => room.bottomY))
        }
        : null
      const laneBias = ((lineIndex % 5) - 2) * lineStep
      const sourceSide = ports ? ports.sourceSide : this.getRoomConnectionSide(sourceRoom, targetRoom)
      const targetSide = ports ? ports.targetSide : this.getRoomConnectionSide(targetRoom, sourceRoom)
      const start = this.getRoomSidePoint(sourceRoom, sourceSide, ports ? ports.sourceSlot : 0, ports ? ports.sourceTotal : 1)
      const end = this.getRoomSidePoint(targetRoom, targetSide, ports ? ports.targetSlot : 0, ports ? ports.targetTotal : 1)
      const startStub = this.getStubPoint(start)
      const endStub = this.getStubPoint(end)
      const outsideLeft = roomBounds ? roomBounds.minX - obstacleGap - lineStep - Math.abs(laneBias) : Math.min(startStub.x, endStub.x) - 80
      const outsideRight = roomBounds ? roomBounds.maxX + obstacleGap + lineStep + Math.abs(laneBias) : Math.max(startStub.x, endStub.x) + 80
      const outsideTop = roomBounds ? roomBounds.minY - obstacleGap - lineStep - Math.abs(laneBias) : Math.min(startStub.y, endStub.y) - 80
      const outsideBottom = roomBounds ? roomBounds.maxY + obstacleGap + lineStep + Math.abs(laneBias) : Math.max(startStub.y, endStub.y) + 80
      const midX = ((startStub.x + endStub.x) / 2) + offset
      const midY = ((startStub.y + endStub.y) / 2) + offset
      const candidates = [
        {
          points: [start, startStub, { x: midX, y: startStub.y }, { x: midX, y: endStub.y }, endStub, end],
          labelX: midX,
          labelY: midY - 8
        },
        {
          points: [start, startStub, { x: startStub.x, y: midY }, { x: endStub.x, y: midY }, endStub, end],
          labelX: (startStub.x + endStub.x) / 2,
          labelY: midY - 8
        },
        {
          points: [start, startStub, { x: outsideLeft, y: startStub.y }, { x: outsideLeft, y: endStub.y }, endStub, end],
          labelX: outsideLeft,
          labelY: midY - 8
        },
        {
          points: [start, startStub, { x: outsideRight, y: startStub.y }, { x: outsideRight, y: endStub.y }, endStub, end],
          labelX: outsideRight,
          labelY: midY - 8
        },
        {
          points: [start, startStub, { x: startStub.x, y: outsideTop }, { x: endStub.x, y: outsideTop }, endStub, end],
          labelX: (startStub.x + endStub.x) / 2,
          labelY: outsideTop - 8
        },
        {
          points: [start, startStub, { x: startStub.x, y: outsideBottom }, { x: endStub.x, y: outsideBottom }, endStub, end],
          labelX: (startStub.x + endStub.x) / 2,
          labelY: outsideBottom - 8
        }
      ]
      const geometry = this.findClearOrthogonalPath(
        candidates,
        obstacles
      )
      if (geometry) return geometry

      return null
    },

    getConnectionObstacles (rooms, sourceRoom, targetRoom, padding = 0) {
      return (Array.isArray(rooms) ? rooms : [])
        .filter(room => room && room.id !== sourceRoom.id && room.id !== targetRoom.id)
        .map(room => ({
          left: room.leftX - padding,
          right: room.rightX + padding,
          top: room.topY - padding,
          bottom: room.bottomY + padding
        }))
    },

    findClearOrthogonalPath (candidates, obstacles) {
      const fallback = Array.isArray(candidates) && candidates.length ? candidates[0] : null
      const clear = (Array.isArray(candidates) ? candidates : [])
        .find(candidate => candidate && !this.pathIntersectsObstacles(candidate.points, obstacles))
      const selected = clear || fallback
      if (!selected) return null
      return {
        path: selected.points.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`).join(' '),
        labelX: selected.labelX,
        labelY: selected.labelY
      }
    },

    pathIntersectsObstacles (points, obstacles) {
      if (!Array.isArray(points) || points.length < 2 || !Array.isArray(obstacles) || !obstacles.length) {
        return false
      }
      for (let index = 0; index < points.length - 1; index += 1) {
        if (this.segmentIntersectsObstacles(points[index], points[index + 1], obstacles)) return true
      }
      return false
    },

    segmentIntersectsObstacles (start, end, obstacles) {
      if (!start || !end) return false
      const minX = Math.min(start.x, end.x)
      const maxX = Math.max(start.x, end.x)
      const minY = Math.min(start.y, end.y)
      const maxY = Math.max(start.y, end.y)
      const isVertical = start.x === end.x
      const isHorizontal = start.y === end.y

      return obstacles.some(obstacle => {
        if (isVertical) {
          return start.x >= obstacle.left &&
            start.x <= obstacle.right &&
            maxY >= obstacle.top &&
            minY <= obstacle.bottom
        }
        if (isHorizontal) {
          return start.y >= obstacle.top &&
            start.y <= obstacle.bottom &&
            maxX >= obstacle.left &&
            minX <= obstacle.right
        }
        return maxX >= obstacle.left &&
          minX <= obstacle.right &&
          maxY >= obstacle.top &&
          minY <= obstacle.bottom
      })
    },

    isSyntheticHealthy (fromCard, toCard) {
      if (!this.topology.enlace || this.topology.enlace.estado !== 1) return false
      const texts = [
        this.getCardField(fromCard, 'Salida troncal'),
        this.getCardField(toCard, 'Entrada troncal'),
        this.getCardField(toCard, 'Conexion local'),
        this.getCardField(fromCard, 'Conexion local')
      ].join(' ').toLowerCase()
      const invalid = ['sin salida', 'sin entrada', 'sin odf', 'sin cable', 'revision', 'deshabilitado', 'no modelada', 'sin conexion', 'mal estado']
      return !invalid.some(token => texts.indexOf(token) >= 0)
    },

    createRoomNode (card, x, y, width, height, kind, branchId, groupedCards = []) {
      if (!card) return null
      const cardsToUse = groupedCards.length ? groupedCards : [card]
      const active = cardsToUse
        .map(currentCard => this.getCardActive(currentCard))
        .find(Boolean) || null

      let odfs = []
      cardsToUse.forEach(currentCard => {
        const cardOdfs = this.getCardOdfs(currentCard)
        odfs = odfs.concat(cardOdfs)
      })
      const seen = new Set()
      odfs = odfs.filter(odf => {
        if (!odf || seen.has(odf.id)) return false
        seen.add(odf.id)
        return true
      })
      const localConnections = this.buildLocalConnections(cardsToUse, active, odfs, x, y, width)
      // AGRUPAR SI HAY CONEXIÓN LOCAL ENTRE ODFS
      if (this.hasLocalOdfConnection(odfs)) {
        odfs = [{
          id: `odf-group-${card.id}`,
          name: odfs.map(o => o.name).join(' ↔ '),
          category: 'ODF',
          detail: {
            type: 'ODF',
            title: odfs.map(o => o.name).join(' ↔ '),
            subtitle: 'Conexión interna',
            fields: [
              {
                label: 'ODFs',
                value: odfs.map(o => o.name).join(', ')
              },
              {
                label: 'Tipo',
                value: 'Interconexión interna en el mismo cuarto'
              }
            ]
          }
        }]
      }
      return {
        id: card.id,
        card,
        title: card.title,
        subtitle: card.subtitle,
        x,
        y,
        width,
        height,
        centerX: x + (width / 2),
        centerY: y + (height / 2),
        leftX: x,
        rightX: x + width,
        topY: y,
        bottomY: y + height,
        active,
        odfs,
        localConnections,
        kind,
        branchId
      }
    },
    hasLocalOdfConnection () {
      return false
    },

    getLocalOdfEdges (odfs) {
      if (!Array.isArray(odfs) || odfs.length < 2) return []
      const odfIds = new Set(odfs.map(odf => odf.id))
      const relatedEdges = this.edges.filter(edge => {
        if (!edge || !edge.id) return false
        return odfIds.has(edge.source) && odfIds.has(edge.target)
      })
      const segmentEdges = relatedEdges.filter(edge =>
        edge.id.indexOf('edge-main-segment-') === 0 ||
        edge.id.indexOf('edge-branch-segment-') === 0
      )
      const localEdges = relatedEdges.filter(edge => edge.id.indexOf('edge-local-') === 0)
      const mergedEdges = [...segmentEdges, ...localEdges]
      const existingPairs = new Set(mergedEdges.map(edge => [edge.source, edge.target].sort().join('::')))
      const syntheticEdges = []

      odfs.slice(0, -1).forEach((odf, index) => {
        const nextOdf = odfs[index + 1]
        const pairKey = [odf.id, nextOdf.id].sort().join('::')
        if (!existingPairs.has(pairKey)) {
          syntheticEdges.push(this.createSyntheticOdfRoomConnection(odf, nextOdf))
        }
      })

      return [...mergedEdges, ...syntheticEdges]
    },

    buildLocalConnections (cards, active, odfs, x, y, width) {
      const connections = []
      const baseCard = Array.isArray(cards) && cards.length ? cards[0] : null

      if (active && odfs.length) {
        const activeLocalEdge = cards
          .map(currentCard => this.getLocalEdge(currentCard))
          .find(Boolean) || this.createInferredActiveOdfEdge(active, odfs[0], baseCard)

        if (activeLocalEdge) {
          connections.push({
            id: `local-active-${activeLocalEdge.id}`,
            edge: activeLocalEdge,
            path: `M ${x + (width / 2)} ${y + 80} L ${x + (width / 2)} ${y + 94}`,
            label: '',
            labelX: null,
            labelY: null
          })
        }
      }

      this.getLocalOdfEdges(odfs).forEach(edge => {
        const sourceIndex = odfs.findIndex(odf => odf.id === edge.source)
        const targetIndex = odfs.findIndex(odf => odf.id === edge.target)
        if (sourceIndex < 0 || targetIndex < 0 || sourceIndex === targetIndex) return

        const startY = y + 106 + (sourceIndex * 32)
        const endY = y + 106 + (targetIndex * 32)
        const sideX = x + 10
        const entryX = x + 16

        connections.push({
          id: `local-odf-${edge.id}`,
          edge: this.normalizeLocalOdfEdge(edge, odfs[sourceIndex], odfs[targetIndex]),
          path: `M ${entryX} ${startY} L ${sideX} ${startY} L ${sideX} ${endY} L ${entryX} ${endY}`,
          label: '',
          labelX: null,
          labelY: null
        })
      })

      return connections
    },

    createSyntheticOdfRoomConnection (sourceOdf, targetOdf) {
      if (!sourceOdf || !targetOdf) return null
      const animate = !!(this.topology.enlace && this.topology.enlace.estado === 1)
      return {
        id: `synthetic-room-odf-${sourceOdf.id}-${targetOdf.id}`,
        source: sourceOdf.id,
        target: targetOdf.id,
        animate,
        inferred: true,
        localConnection: true,
        value: `${sourceOdf.name} -> ${targetOdf.name}`,
        label: '',
        detail: {
          type: 'Relacion',
          title: `${sourceOdf.name} -> ${targetOdf.name}`,
          subtitle: 'Conexion inferida en el mismo cuarto',
          fields: [
            { label: 'Origen', value: sourceOdf.name },
            { label: 'Destino', value: targetOdf.name },
            { label: 'Tipo', value: 'Interconexion inferida del enlace' },
            { label: 'Estado', value: animate ? 'Conexion inferida' : 'Conexion inferida no disponible' }
          ]
        }
      }
    },

    normalizeLocalOdfEdge (edge, sourceOdf, targetOdf) {
      if (!edge) return this.createSyntheticOdfRoomConnection(sourceOdf, targetOdf)
      return {
        ...edge,
        animate: edge.inferred ? !!(this.topology.enlace && this.topology.enlace.estado === 1) : edge.animate,
        detail: edge.detail || {
          type: 'Relacion',
          title: `${sourceOdf ? sourceOdf.name : edge.source} -> ${targetOdf ? targetOdf.name : edge.target}`,
          subtitle: 'Conexion interna del cuarto',
          fields: [
            { label: 'Origen', value: sourceOdf ? sourceOdf.name : edge.source },
            { label: 'Destino', value: targetOdf ? targetOdf.name : edge.target },
            { label: 'Tipo', value: 'Interconexion local del enlace' },
            { label: 'Estado', value: this.topology.enlace && this.topology.enlace.estado === 1 ? 'Conexion establecida' : 'Conexion no establecida' }
          ]
        }
      }
    },

    createLine (id, edge, path, labelX, labelY) {
      return {
        id,
        edge,
        path,
        label: this.getEdgeLabel(edge),
        labelX,
        labelY
      }
    },

    findBranchAnchor (group) {
      if (!group) return null
      if (group.anchor && this.mainCards.some(card => card.title === group.anchor)) return group.anchor
      const cards = Array.isArray(group.cards) ? group.cards : []
      const firstMatch = cards.find(card => this.mainCards.some(main => main.title === card.title))
      if (firstMatch) return firstMatch.title
      const inferred = cards.find(card => this.extractReferencedMainRooms(card).length > 0)
      if (inferred) return this.extractReferencedMainRooms(inferred)[0]
      return this.mainCards[0] ? this.mainCards[0].title : null
    },

    findBranchReturn (group, anchorTitle) {
      const cards = Array.isArray(group && group.cards) ? group.cards : []
      const mainTitles = this.mainCards.map(card => card.title)
      const explicit = cards
        .slice()
        .reverse()
        .find(card => card.title !== anchorTitle && mainTitles.indexOf(card.title) >= 0)
      if (explicit) return explicit.title

      const inferred = cards
        .slice()
        .reverse()
        .find(card => this.extractReferencedMainRooms(card).some(title => title !== anchorTitle))
      if (inferred) {
        const refs = this.extractReferencedMainRooms(inferred).filter(title => title !== anchorTitle)
        if (refs.length) return refs[0]
      }
      return null
    },

    branchCardsWithoutMain (group, anchorTitle, returnTitle) {
      const cards = Array.isArray(group.cards) ? group.cards : []
      return cards.filter(card => card.title !== anchorTitle && card.title !== returnTitle)
    },

    extractReferencedMainRooms (card) {
      const mainTitles = this.mainCards.map(item => item.title)
      if (!card) return []
      const texts = []
      if (card.title) texts.push(card.title)
      if (card.subtitle) texts.push(card.subtitle)
      if (Array.isArray(card.fields)) {
        card.fields.forEach(field => {
          if (field && field.value) texts.push(String(field.value))
        })
      }
      const joined = texts.join(' ').toLowerCase()
      return mainTitles.filter(title => joined.indexOf(String(title).toLowerCase()) >= 0)
    },

    selectCard (card) {
      if (!card) return
      this.selectedNodeId = null
      this.selectedEdgeId = null
      this.selectedEdge = null
      this.selectedDetail = card.detail || null
    },

    selectNode (node) {
      if (!node) return
      this.selectedNodeId = node.id || null
      this.selectedEdgeId = null
      this.selectedEdge = null
      this.selectedDetail = node.category === 'ODF'
        ? this.buildOdfNodeDetail(node)
        : (node.detail || null)
    },

    selectEdge (edge) {
      if (!edge) return
      this.selectedEdgeId = edge.id || null
      this.selectedEdge = edge
      this.selectedNodeId = null
      this.selectedDetail = edge.detail || null
    },

    getSelectedEdge () {
      if (!this.selectedEdgeId) return null
      if (this.selectedEdge && this.selectedEdge.id === this.selectedEdgeId) return this.selectedEdge
      return this.edges.find(edge => edge && edge.id === this.selectedEdgeId) || null
    },

    getNodePortBadges (node) {
      if (!node) return []
      const badges = []
      const seen = new Set()

      this.getEdgesForNode(node.id).forEach(edge => {
        const portInfo = this.getEdgePortInfoForNode(edge, node)
        if (!portInfo || !portInfo.ports || portInfo.ports === '-') return
        const key = `${portInfo.direction}:${portInfo.ports}`
        if (seen.has(key)) return
        seen.add(key)
        badges.push({
          direction: portInfo.direction,
          label: `${portInfo.direction === 'in' ? 'E' : 'S'} ${portInfo.prefix} ${portInfo.ports}`
        })
      })

      return badges.slice(0, 3)
    },

    getNodePortsByDirection (node, direction) {
      if (!node || !direction) return ''
      const ports = []
      const seen = new Set()

      this.getEdgesForNode(node.id).forEach(edge => {
        const portInfo = this.getEdgePortInfoForNode(edge, node)
        if (!portInfo || portInfo.direction !== direction || !portInfo.ports || portInfo.ports === '-') return
        const value = `${portInfo.ports}`
        if (seen.has(value)) return
        seen.add(value)
        ports.push(value)
      })

      return ports.slice(0, 2).join(' / ')
    },

    getEdgePortInfoForNode (edge, node) {
      if (!edge || !node || (edge.source !== node.id && edge.target !== node.id)) return null

      if (node.category === 'Activo') {
        const puertoFo = this.getEdgeField(edge, 'Puerto FO')
        if (!puertoFo || puertoFo === '-') return null
        const isSource = edge.source === node.id
        return {
          direction: isSource ? 'out' : 'in',
          prefix: 'PFO',
          ports: puertoFo
        }
      }

      const sourcePorts = this.getEdgeField(edge, 'Puertos origen') || this.getEdgeField(edge, 'Puertos origen conocidos')
      const targetPorts = this.getEdgeField(edge, 'Puertos destino') || this.getEdgeField(edge, 'Puertos destino conocidos')
      const isSource = edge.source === node.id
      const direction = edge.reversedDirection
        ? (isSource ? 'in' : 'out')
        : (isSource ? 'out' : 'in')
      const ports = edge.reversedDirection
        ? (isSource ? targetPorts : sourcePorts)
        : (isSource ? sourcePorts : targetPorts)

      return {
        direction,
        prefix: 'P',
        ports
      }
    },

    getSelectedNodePorts (node) {
      if (!node || !this.selectedEdgeId) return ''
      const edge = this.getSelectedEdge()
      if (!edge || (edge.source !== node.id && edge.target !== node.id)) return ''

      if (node.category === 'Activo') {
        const puertoFo = this.getEdgeField(edge, 'Puerto FO')
        return puertoFo && puertoFo !== '-' ? `PFO ${puertoFo}` : ''
      }

      const sourcePorts = this.getEdgeField(edge, 'Puertos origen') || this.getEdgeField(edge, 'Puertos origen conocidos')
      const targetPorts = this.getEdgeField(edge, 'Puertos destino') || this.getEdgeField(edge, 'Puertos destino conocidos')
      const ports = edge.reversedDirection
        ? (edge.source === node.id ? targetPorts : sourcePorts)
        : (edge.source === node.id ? sourcePorts : targetPorts)
      return ports && ports !== '-' ? `P ${ports}` : ''
    },

    getGraphNodeClass (node) {
      if (!node) return ''
      if (this.selectedNodeId) {
        return this.selectedNodeId === node.id ? 'is-selected' : 'is-muted'
      }
      if (this.selectedEdgeId) {
        const edge = this.getSelectedEdge()
        return edge && (edge.source === node.id || edge.target === node.id) ? 'is-selected' : 'is-muted'
      }
      return ''
    },

    getRoomBoxClass (room) {
      if (!room) return ''
      const ids = []
      if (room.active) ids.push(room.active.id)
      room.odfs.forEach(odf => ids.push(odf.id))
      if (this.selectedNodeId) {
        return ids.indexOf(this.selectedNodeId) >= 0 ? 'is-selected' : 'is-muted'
      }
      if (this.selectedEdgeId) {
        const edge = this.getSelectedEdge()
        return edge && (ids.indexOf(edge.source) >= 0 || ids.indexOf(edge.target) >= 0) ? 'is-selected' : 'is-muted'
      }
      return ''
    },

    getLineClass (edge) {
      const classes = []
      if (edge && edge.inferred) classes.push('is-inferred')
      else classes.push(edge && edge.animate ? 'is-ok' : 'is-bad')
      if (this.selectedEdgeId) {
        classes.push(this.selectedEdgeId === edge.id ? 'is-selected' : 'is-muted')
      } else if (this.selectedNodeId) {
        classes.push(edge && (edge.source === this.selectedNodeId || edge.target === this.selectedNodeId) ? 'is-selected' : 'is-muted')
      }
      return classes.join(' ')
    },

    buildEdgeTooltip (edge) {
      if (!edge) return ''
      if (edge.inferred) return 'Conexion inferida'
      const codigoCable = this.getEdgeField(edge, 'Codigo cable') || this.getEdgeField(edge, 'Cable')
      const tipoCable = this.getEdgeField(edge, 'Tipo cable')
      if (codigoCable && codigoCable !== '-' && tipoCable && tipoCable !== '-') {
        return `Cable ${codigoCable} | ${tipoCable}`
      }
      if (codigoCable && codigoCable !== '-') {
        return `Cable ${codigoCable}`
      }
      return 'Conexion por cable'
    },

    showEdgeTooltip (edge, event) {
      const text = this.buildEdgeTooltip(edge)
      if (!text || !event) return
      this.edgeTooltip.visible = true
      this.edgeTooltip.text = text
      this.edgeTooltip.x = event.offsetX + 16
      this.edgeTooltip.y = event.offsetY - 12
    },

    moveEdgeTooltip (event) {
      if (!this.edgeTooltip.visible || !event) return
      this.edgeTooltip.x = event.offsetX + 16
      this.edgeTooltip.y = event.offsetY - 12
    },

    hideEdgeTooltip () {
      this.edgeTooltip.visible = false
    },

    zoomInMap () {
      this.mapZoom = Math.min(2.5, +(this.mapZoom + 0.15).toFixed(2))
    },

    zoomOutMap () {
      this.mapZoom = Math.max(0.55, +(this.mapZoom - 0.15).toFixed(2))
    },

    resetMapView () {
      this.mapZoom = 1
      this.mapOffsetX = 0
      this.mapOffsetY = 0
    },

    handleMapWheel (event) {
      if (!event) return
      if (event.deltaY < 0) this.zoomInMap()
      else this.zoomOutMap()
    },

    startMapPan (event) {
      if (!event) return
      this.isPanning = true
      this.panStartX = event.clientX - this.mapOffsetX
      this.panStartY = event.clientY - this.mapOffsetY
    },

    onMapPan (event) {
      if (!this.isPanning || !event) return
      this.mapOffsetX = event.clientX - this.panStartX
      this.mapOffsetY = event.clientY - this.panStartY
    },

    endMapPan () {
      this.isPanning = false
    },

    normalizeValue (value) {
      if (value === null || value === undefined || value === '') return '-'
      if (Array.isArray(value)) return value.join(', ')
      if (typeof value === 'object') return JSON.stringify(value)
      return value
    }
  }
}
</script>

<style scoped>
.topology-dialog {
  background: linear-gradient(180deg, #f7fbf8 0%, #ffffff 100%);
}

.legend-card {
  border: 1px solid #dfe7e3;
  border-radius: 12px;
  background: #fafdfb;
}

.legend-title {
  font-weight: 700;
  color: #2f4f45;
}

.legend-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 12px;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  font-size: 0.85rem;
  color: #455a64;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  margin-right: 6px;
  border: 1px solid rgba(0, 0, 0, 0.1);
}

.graph-card,
.detail-card {
  border-radius: 16px;
  background: #ffffff;
}

.cards-view {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.cards-section {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.cards-header,
.map-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
  color: #23443b;
}

.cards-header.compact {
  width: 100%;
}

.route-info-panels {
  border: 1px solid #dfe7e3;
  border-radius: 10px;
  overflow: hidden;
}

.route-info-panel {
  background: #ffffff;
}

.route-info-panel ::v-deep .v-expansion-panel-header {
  min-height: 42px;
  padding: 8px 14px;
}

.route-info-panel ::v-deep .v-expansion-panel-content__wrap {
  padding: 0 14px 14px;
}

.graph-section {
  margin-top: 10px;
}

.route-track {
  display: flex;
  align-items: stretch;
  gap: 14px;
  overflow-x: auto;
  padding-bottom: 8px;
}

.branch-track {
  padding-top: 4px;
}

.topology-step {
  display: flex;
  align-items: center;
  flex: 0 0 auto;
}

.route-card {
  width: 280px;
  border-radius: 16px;
  border: 1px solid #dbe7e2;
  background: linear-gradient(180deg, #ffffff 0%, #f7fbf8 100%);
  cursor: pointer;
}

.route-card.selected {
  border-color: #2e7d32;
  box-shadow: 0 0 0 2px rgba(46, 125, 50, 0.12);
}

.branch-card.selected {
  border-color: #ef6c00;
  box-shadow: 0 0 0 2px rgba(239, 108, 0, 0.12);
}

.route-card-title {
  font-size: 1rem;
  font-weight: 700;
  color: #17352d;
}

.branch-line-hitbox {
  fill: none;
  stroke: transparent;
  stroke-width: 14;
  cursor: pointer;
}

.graph-map {
  position: relative;
}

.edge-tooltip {
  position: absolute;
  z-index: 8;
  max-width: 280px;
  padding: 6px 10px;
  border-radius: 8px;
  background: rgba(23, 35, 31, 0.92);
  color: #fff;
  font-size: 0.75rem;
  line-height: 1.35;
  pointer-events: none;
  white-space: nowrap;
  box-shadow: 0 8px 18px rgba(0, 0, 0, 0.18);
}

.route-card-subtitle {
  font-size: 0.82rem;
  color: #607d8b;
}

.route-card-field {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 0;
  border-top: 1px solid #edf3f0;
}

.route-card-field:first-child {
  border-top: 0;
}

.route-card-label {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #6b7f78;
}

.route-card-value {
  font-size: 0.88rem;
  color: #253238;
  white-space: pre-wrap;
  word-break: break-word;
}

.step-arrow {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
}

.branch-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.branch-title {
  font-weight: 700;
  color: #7a4b00;
}

.branch-anchor {
  font-weight: 500;
  color: #7d8d95;
}

.map-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}

.graph-wrapper {
  min-height: 620px;
  position: relative;
}

.graph-state {
  min-height: 620px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}

.graph-map {
  overflow: auto;
  padding: 10px;
  border: 1px solid #e3ece8;
  border-radius: 18px;
  background: linear-gradient(180deg, #fcfffd 0%, #f7fbf8 100%);
  min-height: 420px;
  cursor: grab;
}

.graph-map:active {
  cursor: grabbing;
}

.graph-map-canvas {
  min-width: max-content;
  min-height: max-content;
  will-change: transform;
}

.branch-svg {
  display: block;
}

.room-box {
  fill: #ffffff;
  stroke: #111111;
  stroke-width: 2.4;
  filter: drop-shadow(0 10px 24px rgba(15, 23, 42, 0.08));
}

.room-box.is-selected {
  stroke: #2e7d32;
  stroke-width: 3.2;
}

.room-box.is-muted {
  opacity: 0.22;
}

.room-title {
  fill: #23443b;
  font-size: 13px;
  font-weight: 700;
}

.room-subtitle {
  fill: #6b7d76;
  font-size: 10px;
}

.room-device {
  transition: opacity 0.18s ease;
}

.active-device {
  fill: #1e88e5;
}

.odf-device {
  fill: #8e24aa;
}

.room-device.is-selected {
  stroke: #2e7d32;
  stroke-width: 2.2;
}

.room-device.is-muted {
  opacity: 0.24;
}

.device-label {
  fill: #ffffff;
  font-size: 10px;
  font-weight: 700;
  pointer-events: none;
}

.device-port-label {
  fill: #ffffff;
  font-size: 9px;
  font-weight: 800;
  pointer-events: none;
}

.port-in-label {
  fill: #d7fff5;
}

.port-out-label {
  fill: #fff2d4;
}

.branch-line {
  fill: none;
  stroke-width: 5;
  stroke-linecap: round;
  stroke-linejoin: round;
  cursor: pointer;
}

.branch-line.is-ok {
  stroke: #00c853;
  stroke-dasharray: 14 8;
  animation: branchFlow 1.1s linear infinite;
}

.branch-line.is-inferred {
  stroke: #757575;
  stroke-dasharray: 14 8;
  animation: branchFlow 1.1s linear infinite;
}

.branch-line.is-bad {
  stroke: #d32f2f;
  stroke-dasharray: none;
  animation: none;
}

.branch-line.is-selected {
  stroke-width: 6.5;
}

.branch-line.is-muted {
  opacity: 0.2;
}

.branch-line-label {
  fill: #546e7a;
  font-size: 10px;
  font-weight: 600;
  cursor: pointer;
}

.detail-table ::v-deep td {
  padding: 10px 0;
}

.detail-label {
  width: 42%;
  font-weight: 600;
  color: #546e7a;
}

.detail-value {
  color: #263238;
}

.empty-detail {
  min-height: 460px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  flex-direction: column;
}

@keyframes branchFlow {
  from {
    stroke-dashoffset: 44;
  }
  to {
    stroke-dashoffset: 0;
  }
}
</style>
