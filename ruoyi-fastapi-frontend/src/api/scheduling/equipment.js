import http from '@/api/scheduling'

export function fetchEquipment() {
  return http.get('/scheduling/api/equipment/')
}

export function saveEquipment(payload) {
  return http.post('/scheduling/api/equipment/save/', payload)
}

export function rescheduleEquipmentFutureTasks(payload) {
  return http.post('/scheduling/api/equipment/reschedule-future/', payload)
}

export function deleteEquipment(payload) {
  return http.post('/scheduling/api/equipment/delete/', payload)
}

