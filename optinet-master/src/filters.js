import Vue from 'vue'
import moment from 'moment'

Vue.filter('formatDate', function (value) {
  if (!value) return ''
  return moment(value).format('DD/MM/YYYY hh:mm:ss A')
})

Vue.filter('formatUTCDate', function (value) {
  if (!value) return ''
  return moment(value).utc().format('DD/MM/YYYY hh:mm:ss A')
})

Vue.filter('formatUnix', function (value) {
  if (!value) return ''
  return moment.unix(value).format('DD/MM/YYYY hh:mm:ss A')
})

Vue.filter('formatDateNotification', function (value) {
  if (!value) return ''
  if (moment().diff(moment.unix(value), 'days') > 5) return moment.unix(value).format('DD/MM/YYYY hh:mm:ss A')
  return moment.unix(value).locale('es').fromNow()
})
