// 화면 표기. ui-text.glossary.md 와 같은 표기를 쓴다.

const ALGO = { sac: 'SAC', td3: 'TD3', ppo: 'PPO', dqn: 'DQN', 'rule-baseline': '기준선', 'free-flight': '비행 관찰', 'tracking-observation': '추적 관찰', 'neural-tracking': '신경 초파리 추적' }

export const algoLabel = (algo) => ALGO[algo] ?? algo

/** 잰 결과에서 기준으로 고른 에피소드의 tag. flytracker/record.py 의 PICK_TAG 와 같다. */
export const PICK_TAG = 'picked'

// 고른 기준. flytracker/record.py 의 PICKS 와 같다. 빠르고 느린 것은 포획한 에피소드 가운데서 고른 것이다
const PICK = { fastest: '가장 빠름', median: '가운데', slowest: '가장 느림', timeout: '놓침', 'most-misfires': '오발 최다' }

export const pickLabel = (pick) => PICK[pick] ?? pick

export function tagLabel(tag) {
  if (tag === 'free-flight') return '비행 관찰'
  if (tag === 'tracking-observation') return '추적 관찰'
  if (tag === 'neural-tracking') return '신경 초파리 추적'
  if (tag === 'baseline') return '기준선'
  if (tag === PICK_TAG) return '고른 에피소드'
  const m = /^step_(\d+)$/.exec(tag)
  if (!m) return tag
  const step = Number(m[1])
  return step === 0 ? '학습 전' : `${step.toLocaleString('ko-KR')} step`
}

export const seconds = (s, digits = 1) => `${s.toFixed(digits)}초`

export function signed(x, digits = 1) {
  const v = x.toFixed(digits)
  return x < 0 ? `−${v.slice(1)}` : v
}

export function shortDate(iso) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${d.getMonth() + 1}월 ${d.getDate()}일 ${hh}:${mm}`
}

/** 초파리에서 빔까지 거리. 10cm 아래는 mm 로, 그 위는 m 로 적는다. */
export const beamDistance = (mm) => (mm < 100 ? `${mm.toFixed(1)}mm` : `${(mm / 1000).toFixed(2)}m`)

/** 확대 화면의 배율. 조준기 화면의 시야각을 확대 화면의 시야각으로 나눈 값이다. */
export const zoomLabel = (ratio) => `${Math.round(ratio)}배`

export const percent = (ratio) => `${Math.round(ratio * 100)}%`

export const stepLabel = (step) => step.toLocaleString('ko-KR')
