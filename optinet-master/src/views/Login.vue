<template>
  <v-app id="login">
    <v-main>
      <v-container class="fill-height" fluid :style="backgroundStyle">
        <v-row align="center" justify="center">
          <v-col cols="12" sm="10" md="8" lg="6" xl="4">
            <v-card class="login-card elevation-12 mx-auto" max-width="450">
              <v-card-text class="login-header text-center white--text pa-6">
                <div class="logo-container mb-4">
                  <v-avatar size="100" color="white" class="elevation-4">
                    <img src="@/assets/logo.png" alt="Logo"
                      style="max-width: 80%; max-height: 80%; object-fit: contain;" />
                  </v-avatar>
                </div>
                <h1 class="text-h4 font-weight-bold mb-2">Bienvenido</h1>
                <p class="text-subtitle-1 font-weight-regular opacity-80">
                  Ingresa a tu cuenta para continuar
                </p>
              </v-card-text>

              <v-card-text class="pa-6">
                <v-form ref="authForm" v-model="validations.authForm.valid" @submit.prevent="login">
                  <v-text-field v-model="authForm.username" :rules="validations.authForm.username"
                    :error-messages="customErrors.authForm.username" :disabled="loading" @input="clearErrors()"
                    @keyup.enter="login()" label="Nombre de usuario" prepend-inner-icon="mdi-account-outline"
                    color="primary" required autofocus outlined rounded class="mb-4" height="56"></v-text-field>

                  <v-text-field v-model="authForm.password" :rules="validations.authForm.password"
                    :error-messages="customErrors.authForm.password" :disabled="loading" @input="clearErrors()"
                    @keyup.enter="login()" :type="showPassword ? 'text' : 'password'" label="Contraseña"
                    prepend-inner-icon="mdi-lock-outline" :append-icon="showPassword ? 'mdi-eye-off' : 'mdi-eye'"
                    @click:append="showPassword = !showPassword" color="primary" required outlined rounded class="mb-6"
                    height="56"></v-text-field>

                  <v-btn @click="login" :loading="loading" :disabled="!validations.authForm.valid" color="primary" block
                    large rounded class="login-btn text-h6 font-weight-bold py-6" elevation="2">
                    <v-icon left>mdi-login</v-icon>
                    Acceder al Sistema
                  </v-btn>
                </v-form>
              </v-card-text>

              <v-card-actions class="pa-4 text-center d-block">
                <v-divider class="mb-4"></v-divider>
                <p class="text-caption grey--text mb-0">
                  &copy; 2025 Sistema de Gestión. Todos los derechos reservados.
                </p>
              </v-card-actions>
            </v-card>
          </v-col>
        </v-row>

        <v-fade-transition>
          <v-overlay v-if="loading" z-index="999" opacity="0.2" color="primary">
            <div class="text-center">
              <v-progress-circular indeterminate size="64" width="4" color="white" class="mb-4"></v-progress-circular>
              <p class="white--text text-h6">Iniciando sesión...</p>
            </div>
          </v-overlay>
        </v-fade-transition>
      </v-container>
    </v-main>
  </v-app>
</template>

<script>
export default {
  data: () => ({
    loading: false,
    showPassword: false,
    authForm: {
      username: '',
      password: ''
    },
    validations: {
      authForm: {
        valid: true,
        username: [
          v => !!v || 'Debe proporcionar un nombre de usuario.',
          v => (v && v.length >= 3) || 'El usuario debe tener al menos 3 caracteres.'
        ],
        password: [
          v => !!v || 'Debe proporcionar una contraseña.',
          v => (v && v.length >= 4) || 'La contraseña debe tener al menos 4 caracteres.'
        ]
      }
    },
    customErrors: {
      authForm: {
        username: [],
        password: []
      }
    }
  }),

  computed: {
    backgroundStyle () {
      return {
        background: 'url(' + require('@/assets/bg.jpg') + ') center center / cover'
      }
    }
  },

  methods: {
    clearErrors () {
      this.customErrors.authForm.username = []
      this.customErrors.authForm.password = []
    },

    async login () {
      if (this.loading) return

      if (!this.$refs.authForm.validate()) {
        return
      }

      this.loading = true
      this.clearErrors()

      try {
        const loginData = {
          username: this.authForm.username,
          password: this.authForm.password
        }

        // AHORA ES GLOBAL, sin 'auth/'
        const result = await this.$store.dispatch('LOGIN', loginData)

        if (result && result.success) {
          const user = result.user || this.$store.getters.USER || {}
          const userName = user.first_name || user.username || ''

          this.$toast.success(`Bienvenido, ${userName}!`)

          // Redirigir
          setTimeout(() => {
            const nextUrl = this.$route.params.nextUrl
            if (nextUrl) {
              this.$router.push(nextUrl)
            } else {
              this.$router.push({ name: 'Dashboard' })
            }
          }, 1000)
        } else {
          this.authForm.password = ''
          const errorMsg = result?.error || 'Error en el login'
          this.$toast.error(errorMsg)
          this.customErrors.authForm.username = ['Verifica tus credenciales']
          this.customErrors.authForm.password = ['Verifica tus credenciales']
        }
      } catch (error) {
        console.error('💥 Error completo:', error)
        this.authForm.password = ''

        const errorMsg = error.response?.data?.message || error.message || 'Error en el inicio de sesión'
        this.$toast.error(errorMsg)
        this.customErrors.authForm.username = ['Verifica tus credenciales']
        this.customErrors.authForm.password = ['Verifica tus credenciales']
      } finally {
        this.loading = false
      }
    }
  },

  mounted () {
    // Primero verificar localStorage
    const token = localStorage.getItem('access_token')
    const userStr = localStorage.getItem('user')

    // Solo redirigir si hay datos VÁLIDOS en localStorage
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr)

        // Actualizar el store con los datos de localStorage
        this.$store.commit('SET_TOKEN', token)
        this.$store.commit('SET_USER', user)
        this.$store.commit('SET_AUTHENTICATED', true)

        setTimeout(() => {
          this.$router.push({ name: 'Dashboard' })
        }, 100)

        // Salir temprano, no mostrar el formulario
        return
      } catch (error) {
        console.error('❌ Error en sesión guardada:', error)
        // Limpiar datos corruptos
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')
      }
    }

    // Focus automático
    setTimeout(() => {
      const usernameField = this.$el.querySelector('input')
      if (usernameField) {
        usernameField.focus()
      }
    }, 300)
  }
}
</script>

<style scoped>
.login-card {
  border-radius: 20px;
  overflow: hidden;
  backdrop-filter: blur(10px);
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.login-header {
  background: linear-gradient(135deg, rgba(76, 175, 80, 0.9) 0%, rgba(56, 142, 60, 0.9) 100%);
  padding: 40px 32px 32px 32px;
}

.logo-container {
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% {
    transform: translateY(0px);
  }
  50% {
    transform: translateY(-5px);
  }
}

.login-btn {
  transition: all 0.3s ease;
  background: linear-gradient(135deg, #4CAF50 0%, #388E3C 100%);
}

.login-btn:hover:not(.v-btn--disabled) {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(76, 175, 80, 0.4);
}

.login-btn:active {
  transform: translateY(0);
}

::v-deep .v-text-field--outlined fieldset {
  transition: border-color 0.3s ease;
  border-color: rgba(0, 0, 0, 0.2);
}

::v-deep .v-text-field--outlined:hover fieldset {
  border-color: #4CAF50 !important;
}

::v-deep .v-text-field--outlined.v-input--is-focused fieldset {
  border-color: #4CAF50 !important;
  border-width: 2px;
}

::v-deep .v-input__icon--prepend-inner .v-icon {
  color: #4CAF50;
}

::v-deep .v-input__slot {
  background-color: rgba(255, 255, 255, 0.8) !important;
}

@media (max-width: 600px) {
  .login-card {
    margin: 20px;
    border-radius: 16px;
  }
  .login-header {
    padding: 32px 24px 24px 24px;
  }
  .logo-container .v-avatar {
    width: 80px !important;
    height: 80px !important;
  }
  h1.text-h4 {
    font-size: 1.5rem !important;
  }
}

.v-card {
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.v-card:hover {
  transform: translateY(-5px);
}

::v-deep .v-overlay__content {
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5);
}
</style>
