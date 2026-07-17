const FILTERS = ['all', 'active', 'done']

export default function Filters({ current, onChange, counts, onClearDone }) {
  return (
    <div className="filters">
      <div className="filters__group" role="group" aria-label="Filter tasks">
        {FILTERS.map((filter) => (
          <button
            key={filter}
            className={`filters__btn ${current === filter ? 'is-active' : ''}`}
            onClick={() => onChange(filter)}
            aria-pressed={current === filter}
          >
            {filter} <span className="filters__count">{counts[filter]}</span>
          </button>
        ))}
      </div>
      <button
        className="filters__clear"
        onClick={onClearDone}
        disabled={counts.done === 0}
      >
        Clear done
      </button>
    </div>
  )
}
