import moment from 'moment'

export function normalizeSort (sortByList, sortDescList) {
  let result = ''

  sortDescList.forEach((item, index) => {
    result += (item ? ('-' + sortByList[index]) : sortByList[index]) + ','
  })

  return result.replace(/,\s*$/, '')
}

export function sortDateRange (range) {
  let firstParam = range[0]
  let secondParam = range[1]
  return (firstParam > secondParam ? [secondParam, firstParam] : [firstParam, secondParam])
}

export function formatDateRange (range) {
  return [moment(range[0]).locale('es').format('L'), moment(range[1]).locale('es').format('L')]
}

export function formatDate (range) {
  return [moment(range).locale('es').format('DD/MM/YYYY')]
}

export function formatDatePicker (range) {
  return [moment(range).locale('es').format('YYYY-MM-DD')]
}

export function formatDatePeriod (periodo) {
  if (!periodo.includes('/') || !periodo.includes(' ')) {
    return ''
  } else {
    const $date = periodo.split(' ')[0].split('/')
    return $date[2] + '-' + $date[1] + '-' + $date[0]
  }
}

export function getUTCFromDate (date) {
  return Date.parse(date)
}

// TODO Eliminar esto
export function formatDateTimeRange (range, time) {
  if (time.length >= 2) {
    return [moment(range[0] + ' ' + time[0] + ':00').locale('es').format('YYYY/MM/DD HH:mm'), moment(range[1] + ' ' + time[1] + ':00').locale('es').format('YYYY/MM/DD HH:mm')]
  } else {
    return [moment(range[0] + ' ' + time[0] + ':00').locale('es').format('YYYY/MM/DD HH:mm'), moment(range[1]).locale('es').format('L')]
  }
}

export function fullRange (range) {
  if (range.length === 2) {
    let sorted = sortDateRange(range)
    let init = sorted[0] + ' 00:00:00'
    let end = sorted[1] + ' 23:59:59'
    return [init, end].join(' ~ ')
  } else {
    return null
  }
}

// TODO Eliminar esto
export function fullRangeTime (range, time) {
  if (Array.isArray(range) && range.length === 2) {
    let sorted = sortDateRange(range)
    let init = sorted[0] + ' 00:00:00'
    let end = sorted[1] + ' 23:59:59'
    if (Array.isArray(time) && time.length === 2) {
      init = sorted[0] + ' ' + time[0] + ':00'
      end = sorted[1] + ' ' + time[1] + ':00'
    }
    return [init, end].join(' ~ ')
  } else {
    return null
  }
}

// Agrega esta función en el mismo archivo donde está normalizeSort
export function drfNormalizeSort (sortByList, sortDescList) {
  if (!sortByList || sortByList.length === 0) return ''

  // Asegurarse de que son arrays
  const sortBy = Array.isArray(sortByList) ? sortByList : [sortByList]
  const sortDesc = Array.isArray(sortDescList) ? sortDescList : [sortDescList]

  return sortBy.map((field, index) => {
    const isDescending = sortDesc[index]
    return isDescending ? `-${field}` : field
  }).join(',')
}
