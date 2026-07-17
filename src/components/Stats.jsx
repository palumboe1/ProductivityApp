export default function Stats({ total, done, sessions }) {
  const percent = total === 0 ? 0 : Math.round((done / total) * 100)

  return (
    <section className="stats card">
      <div className="stat">
        <span className="stat__value">{total - done}</span>
        <span className="stat__label">To do</span>
      </div>
      <div className="stat">
        <span className="stat__value">{done}</span>
        <span className="stat__label">Done</span>
      </div>
      <div className="stat">
        <span className="stat__value">{percent}%</span>
        <span className="stat__label">Complete</span>
      </div>
      <div className="stat">
        <span className="stat__value">{sessions}</span>
        <span className="stat__label">Focus sessions</span>
      </div>
    </section>
  )
}
