import axios from 'axios'
import store from '../store'
import router from '../router'

export default () => {
  let http = axios.create({
    baseURL: process.env.VUE_APP_API_BASE_URL,
    withCredentials: true,
    headers: {
      'Accept': 'application/json'
    }
  })

  if (store.getters.LOGGED_IN) {
    http.defaults.headers.common['Authorization'] = 'Bearer ' + store.getters.BEARER_TOKEN
  }

  http.interceptors.response.use(response => response, (error) => {
    if (!error.response) {
      if (!axios.isCancel(error)) {
        router.push({ name: 'NotFound' })
      }
      return Promise.reject(error)
    } else {
      switch (error.response.status) {
        case 401:
          store.dispatch('LOGOUT')
          router.push({ name: 'Login' })
          break
        case 500:
          router.push({ name: 'ServerError' })
          break
        case 403:
          router.push({ name: 'AccessDenied' })
          break
      }
      return Promise.reject(error)
    }
  })
  console.log('Axios baseURL:', http.defaults.baseURL)

  return http
}
