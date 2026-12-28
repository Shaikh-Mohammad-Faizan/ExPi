import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Activity, AlertCircle, Search } from 'lucide-react'
import { getExperimentRuns } from '../../lib/api'

export default function Runs() {
  const [experimentId, setExperimentId] = useState('')
  const [submittedId, setSubmittedId] = useState('')

  const runsQuery = useQuery({
    queryKey: ['experiment-runs', submittedId],
    queryFn: () => getExperimentRuns(submittedId),
    enabled: Boolean(submittedId),
    retry: false,
  })

  function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const id = experimentId.trim()
    if (id) setSubmittedId(id)
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / EXECUTION</p>
          <h1>Experiment Runs</h1>
          <p className="page-description">
            Inspect model executions, run statuses and measured results.
          </p>
        </div>
      </div>

      <section className="overview-panel runs-search-panel">
        <div className="panel-heading">
          <div>
            <h2>Find experiment runs</h2>
            <p>Enter an experiment ID to retrieve its execution history.</p>
          </div>
          <Activity size={20} color="var(--primary)" />
        </div>

        <form className="runs-search-form" onSubmit={handleSearch}>
          <input
            aria-label="Experiment ID"
            value={experimentId}
            onChange={(event) => setExperimentId(event.target.value)}
            placeholder="Enter experiment ID"
            required
          />
          <button className="primary-button" type="submit">
            <Search size={15} />
            Fetch runs
          </button>
        </form>
      </section>

      <section className="overview-panel runs-results-panel">
        <div className="panel-heading">
          <div>
            <h2>Run history</h2>
            <p>
              {submittedId
                ? `Experiment: ${submittedId}`
                : 'Run records will appear after an experiment is selected.'}
            </p>
          </div>
          {runsQuery.isSuccess && (
            <span className="session-count">
              {runsQuery.data.runs.length} runs
            </span>
          )}
        </div>

        {runsQuery.isFetching && (
          <div className="runs-empty">
            <span className="spin"><Activity size={22} /></span>
            <strong>Retrieving run history</strong>
            <span>Requesting records from the backend.</span>
          </div>
        )}

        {runsQuery.isError && (
          <div className="runs-message error">
            <AlertCircle size={19} />
            <div>
              <strong>Unable to retrieve runs</strong>
              <span>{runsQuery.error.message}</span>
              <span>
                The run-history endpoint may not be implemented yet, or this
                experiment may not exist.
              </span>
            </div>
          </div>
        )}

        {runsQuery.isSuccess && runsQuery.data.runs.length === 0 && (
          <div className="runs-empty">
            <Activity size={25} />
            <strong>No runs recorded</strong>
            <span>
              This experiment currently has no run records returned by the API.
            </span>
          </div>
        )}

        {runsQuery.isSuccess && runsQuery.data.runs.length > 0 && (
          <div className="runs-table-wrap">
            <table className="runs-table">
              <thead>
                <tr>
                  <th>Run ID</th>
                  <th>Model</th>
                  <th>Status</th>
                  <th>Metrics</th>
                  <th>Started</th>
                  <th>Finished</th>
                </tr>
              </thead>
              <tbody>
                {runsQuery.data.runs.map((run) => (
                  <tr key={run.run_id}>
                    <td className="mono-cell">{run.run_id}</td>
                    <td>{run.model_id}</td>
                    <td>
                      <span className={`run-status ${run.status}`}>
                        {run.status.replaceAll('_', ' ')}
                      </span>
                    </td>
                    <td>
                      {Object.keys(run.metrics).length
                        ? Object.entries(run.metrics)
                            .map(([key, value]) => `${key}: ${value}`)
                            .join(' · ')
                        : '—'}
                    </td>
                    <td>{run.started_at ?? '—'}</td>
                    <td>{run.finished_at ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
