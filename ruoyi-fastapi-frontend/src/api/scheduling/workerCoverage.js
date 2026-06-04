import http from '@/api/scheduling'
import { fetchDeviceWorkReportResources } from './deviceWorkReport'

export function fetchWorkerCoverageWorkers() {
  return http.get('/scheduling/api/worker-config/workers/')
}

export function fetchWorkerCoverageShiftTemplates() {
  return http.get('/scheduling/api/worker-config/shift-templates/')
}

export function fetchWorkerCoverageWorkerShifts() {
  return http.get('/scheduling/api/worker-config/worker-shifts/')
}

export function fetchWorkerCoverageAssignments() {
  return http.get('/scheduling/api/worker-config/assignments/')
}

export function fetchWorkerCoverageResources() {
  return fetchDeviceWorkReportResources()
}

export function createWorkerCoverageWorker(payload) {
  return http.post('/scheduling/api/worker-config/workers/', payload)
}

export function createWorkerCoverageShiftTemplate(payload) {
  return http.post('/scheduling/api/worker-config/shift-templates/', payload)
}

export function createWorkerCoverageWorkerShift(payload) {
  return http.post('/scheduling/api/worker-config/worker-shifts/', payload)
}

export function createWorkerCoverageAssignment(payload) {
  return http.post('/scheduling/api/worker-config/assignments/', payload)
}

export function deleteWorkerCoverageWorker(workerId) {
  return http.delete('/scheduling/api/worker-config/workers/', {
    data: { worker_id: workerId },
  })
}

export function deleteWorkerCoverageShiftTemplate(shiftTemplateId) {
  return http.delete('/scheduling/api/worker-config/shift-templates/', {
    data: { shift_template_id: shiftTemplateId },
  })
}

export function deleteWorkerCoverageWorkerShift(workerShiftId) {
  return http.delete('/scheduling/api/worker-config/worker-shifts/', {
    data: { worker_shift_id: workerShiftId },
  })
}

export function deleteWorkerCoverageAssignment(assignmentId) {
  return http.delete('/scheduling/api/worker-config/assignments/', {
    data: { assignment_id: assignmentId },
  })
}

