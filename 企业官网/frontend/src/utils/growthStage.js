export const GROWTH_TOTAL_DAYS = 29

export const GROWTH_STAGES = [
  { name: '播种', startDay: 1 },
  { name: '发芽', startDay: 4 },
  { name: '子叶期', startDay: 8 },
  { name: '真叶期', startDay: 14 },
  { name: '炼苗期', startDay: 22 },
]

const DAY_MS = 24 * 60 * 60 * 1000
const DEFAULT_GROWTH_DAY = 18

function pad2(value) {
  return String(value).padStart(2, '0')
}

export function todayDateKey(now = new Date()) {
  return `${now.getFullYear()}-${pad2(now.getMonth() + 1)}-${pad2(now.getDate())}`
}

function dateKeyToUtcMs(dateKey) {
  if (typeof dateKey !== 'string') return NaN
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateKey)
  if (!match) return NaN
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const ms = Date.UTC(year, month - 1, day)
  const check = new Date(ms)
  if (
    check.getUTCFullYear() !== year
    || check.getUTCMonth() !== month - 1
    || check.getUTCDate() !== day
  ) {
    return NaN
  }
  return ms
}

function utcMsToDateKey(ms) {
  const date = new Date(ms)
  return `${date.getUTCFullYear()}-${pad2(date.getUTCMonth() + 1)}-${pad2(date.getUTCDate())}`
}

export function isValidDateKey(dateKey) {
  return Number.isFinite(dateKeyToUtcMs(dateKey))
}

export function shiftDateKey(dateKey, days) {
  const ms = dateKeyToUtcMs(dateKey)
  if (!Number.isFinite(ms)) return dateKey
  return utcMsToDateKey(ms + Math.round(Number(days) || 0) * DAY_MS)
}

function normalizeDay(rawDay) {
  const value = Number(rawDay)
  if (!Number.isFinite(value)) return 1
  return Math.max(1, Math.round(value))
}

export function describeGrowthDay(rawDay) {
  const day = normalizeDay(rawDay)
  let stageIndex = 0
  GROWTH_STAGES.forEach((stage, index) => {
    if (day >= stage.startDay) stageIndex = index
  })
  const progress = Math.min(100, Math.round((day / GROWTH_TOTAL_DAYS) * 100))
  return {
    day,
    stageIndex,
    stageName: GROWTH_STAGES[stageIndex].name,
    progress,
    stages: GROWTH_STAGES.map((stage, index) => ({
      name: stage.name,
      day: `第 ${stage.startDay} 天`,
      startDay: stage.startDay,
      done: index < stageIndex,
      current: index === stageIndex,
    })),
  }
}

export function computeGrowth(startDateKey, todayKey = todayDateKey()) {
  const startMs = dateKeyToUtcMs(startDateKey)
  const todayMs = dateKeyToUtcMs(todayKey)
  if (!Number.isFinite(startMs) || !Number.isFinite(todayMs)) return describeGrowthDay(1)
  return describeGrowthDay(Math.floor((todayMs - startMs) / DAY_MS) + 1)
}

export function growthDateForDay(day, todayKey = todayDateKey()) {
  return shiftDateKey(todayKey, 1 - normalizeDay(day))
}

export function defaultGrowthStartDateKey(todayKey = todayDateKey()) {
  return shiftDateKey(todayKey, -(DEFAULT_GROWTH_DAY - 1))
}
