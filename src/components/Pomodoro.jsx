import { useEffect, useRef, useState } from 'react'

const DURATIONS = { focus: 25 * 60, break: 5 * 60 }
const LABELS = { focus: 'Focus', break: 'Break' }

function formatTime(totalSeconds) {
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
}

export default function Pomodoro({ onFocusComplete }) {
  const [mode, setMode] = useState('focus')
  const [running, setRunning] = useState(false)
  const [secondsLeft, setSecondsLeft] = useState(DURATIONS.focus)
  const deadlineRef = useRef(null)

  useEffect(() => {
    if (!running) return

    // Track an absolute deadline so a throttled background tab can't drift.
    deadlineRef.current = Date.now() + secondsLeft * 1000

    const id = setInterval(() => {
      const remaining = Math.round((deadlineRef.current - Date.now()) / 1000)
      if (remaining > 0) {
        setSecondsLeft(remaining)
        return
      }

      setSecondsLeft(0)
      setRunning(false)
      if (mode === 'focus') {
        onFocusComplete()
        setMode('break')
        setSecondsLeft(DURATIONS.break)
      } else {
        setMode('focus')
        setSecondsLeft(DURATIONS.focus)
      }
    }, 250)

    return () => clearInterval(id)
    // secondsLeft is intentionally omitted: it is read once to set the deadline,
    // and including it would restart the interval on every tick.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, mode, onFocusComplete])

  function switchMode(next) {
    setRunning(false)
    setMode(next)
    setSecondsLeft(DURATIONS[next])
  }

  function reset() {
    setRunning(false)
    setSecondsLeft(DURATIONS[mode])
  }

  const progress = 1 - secondsLeft / DURATIONS[mode]

  return (
    <section className="pomodoro card">
      <div className="pomodoro__modes">
        {Object.keys(DURATIONS).map((m) => (
          <button
            key={m}
            className={`pomodoro__mode ${mode === m ? 'is-active' : ''}`}
            onClick={() => switchMode(m)}
            aria-pressed={mode === m}
          >
            {LABELS[m]}
          </button>
        ))}
      </div>

      <div className="pomodoro__time" role="timer" aria-live="off">
        {formatTime(secondsLeft)}
      </div>

      <div className="pomodoro__bar">
        <div
          className="pomodoro__bar-fill"
          style={{ transform: `scaleX(${progress})` }}
        />
      </div>

      <div className="pomodoro__actions">
        <button className="btn btn--primary" onClick={() => setRunning((r) => !r)}>
          {running ? 'Pause' : 'Start'}
        </button>
        <button className="btn" onClick={reset}>
          Reset
        </button>
      </div>
    </section>
  )
}
