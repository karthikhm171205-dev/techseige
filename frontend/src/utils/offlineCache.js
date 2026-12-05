const PREFIX = 'carebridge_offline_summary_'

export function saveOfflineSummary(patientId, summaryPayload) {
  if (!patientId || !summaryPayload) return
  try {
    localStorage.setItem(
      `${PREFIX}${patientId}`,
      JSON.stringify({
        cachedAt: new Date().toISOString(),
        data: summaryPayload,
      })
    )
  } catch {
    // Ignore localStorage quota failures gracefully
  }
}

export function loadOfflineSummary(patientId) {
  if (!patientId) return null
  try {
    const raw = localStorage.getItem(`${PREFIX}${patientId}`)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

