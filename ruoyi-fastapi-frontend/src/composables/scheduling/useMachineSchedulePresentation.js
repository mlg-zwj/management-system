export function getMachineScheduleDisplayStart(task) {
  return task?.startdate || null
}

export function getMachineScheduleDisplayEnd(task) {
  return task?.enddate || null
}

export function getMachineScheduleDisplayHours(task) {
  return task?.hours ?? null
}

