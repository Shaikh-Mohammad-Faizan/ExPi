import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Activity, AlertCircle, Search, RefreshCw } from 'lucide-react'
import { getExperiments, getExperimentRuns } from '../../lib/api'

const formatDate = (value: string | null) => {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString()
}

const formatMetric = (value: number) =>
  Number.isFinite(value) ? value.toLocaleString(undefined, {
    maximumFractionDigits: 5,
  }) : '—'

export default function Runs() {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  const runsQuery = useQuery({
    queryKey: ['all-experiment-runs'],
    queryFn: async () => {
      const experiments = await getExperiments()

      const groups = await Promise.all(
        experiments.map(async (experiment) => ({
          experiment,
          runs: await getExperimentRuns(experiment.experiment_id),
        })),
      )

      return groups.flatMap(({ experiment, runs }) =>
        runs.map((run) => ({
          ...run,
          experiment_target: experiment.plan?.target_column || '—',
          primary_metric: experiment.plan?.primary_metric || '',
        })),
      )
    },
    refetchInterval: 10000,
  })

  const runs = runsQuery.data ?? []

  const filteredRuns = useMemo(() => {
    const term = search.trim().toLowerCase()

    return [...runs]
      .filter((run) => {
        const matchesSearch =
          !term ||
          run.model_id.toLowerCase().includes(term) ||
          run.experiment_id.toLowerCase().includes(term) ||
          run.run_id.toLowerCase().includes(term) ||
          run.experiment_target.toLowerCase().includes(term)

        const matchesStatus =
          statusFilter === 'all' ||
          run.status.toLowerCase() === statusFilter

        return matchesSearch && matchesStatus
      })
      .sort((a, b) =>
        (b.started_at ?? '').localeCompare(a.started_at ?? ''),
      )
  }, [runs, search, statusFilter])

  const completed = runs.filter(
    (run) => run.status.toLowerCase() === 'completed',
  ).length

  const running = runs.filter(
    (run) => run.status.toLowerCase() === 'running',
  ).length

  const failed = runs.filter(
    (run) => run.status.toLowerCase() === 'failed',
  ).length

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / EXECUTION</p>
          <h1>Experiment Runs</h1>
          <p className="page-description">
            Inspect model executions, execution status and measured results.
          </p>
        </div>
      </div>

      <div className="metric-grid">
        {[
          { label: 'Total runs', value: runs.length },
          { label: 'Completed', value: completed },
          { label: 'Running', value: running },
          { label: 'Failed', value: failed },
        ].map((item) => (
          <article className="metric-card" key={item.label}>
            <div className="metric-top">
              <span>{item.label}</span>
              <Activity size={18} />
            </div>
            <div className="metric-value">
              {runsQuery.isLoading ? '...' : runsQuery.isError ? '—' : item.value}
            </div>
            <div className="metric-note">Backend-recorded runs</div>
          </article>
        ))}
      </div>

      <section className="overview-panel">
        <div className="panel-heading">
          <div>
            <h2>Execution history</h2>
            <p>Model runs retrieved from saved experiments.</p>
          </div>
          <Activity size={21} />
        </div>

        <div className="runs-search-form">
          <div style={{ position: 'relative', flex: 1 }}>
            <Search
              size={16}
              style={{
                position: 'absolute',
                left: 12,
                top: '50%',
                transform: 'translateY(-50%)',
                opacity: 0.6,
              }}
            />
            <input
              aria-label="Search runs"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search model, experiment ID or target..."
              style={{ paddingLeft: 36, width: '100%' }}
            />
          </div>

          <select
            aria-label="Filter by run status"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
          >
            <option value="all">All statuses</option>
            <option value="queued">Queued</option>
            <option value="running">Running</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>

          <button
            type="button"
            className="secondary-button"
            onClick={() => runsQuery.refetch()}
            disabled={runsQuery.isFetching}
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        {runsQuery.isLoading ? (
          <div className="empty-chart">Loading recorded model runs...</div>
        ) : runsQuery.isError ? (
          <div className="upload-feedback error">
            <AlertCircle size={17} />
            Unable to retrieve runs: {runsQuery.error.message}
          </div>
        ) : filteredRuns.length === 0 ? (
          <div className="empty-chart">
            <Activity size={26} />
            <strong>
              {runs.length === 0 ? 'No model runs recorded' : 'No matching runs'}
            </strong>
            <span>
              {runs.length === 0
                ? 'Runs will appear here when experiments execute.'
                : 'Try changing your search or status filter.'}
            </span>
          </div>
        ) : (
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Target</th>
                  <th>Experiment ID</th>
                  <th>Status</th>
                  <th>Primary metric</th>
                  <th>Started</th>
                  <th>Finished</th>
                </tr>
              </thead>
              <tbody>
                {filteredRuns.map((run) => {
                  const metric = run.primary_metric
                  const score = metric ? run.metrics?.[metric] : undefined

                  return (
                    <tr key={run.run_id}>
                      <td>
                        <strong>{run.model_id.replaceAll('_', ' ')}</strong>
                      </td>
                      <td>{run.experiment_target}</td>
                      <td title={run.experiment_id}>
                        {run.experiment_id.slice(0, 8)}…
                      </td>
                      <td>{run.status}</td>
                      <td>
                        {typeof score === 'number'
                          ? `${metric}: ${formatMetric(score)}`
                          : '—'}
                      </td>
                      <td>{formatDate(run.started_at)}</td>
                      <td>{formatDate(run.finished_at)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        {!runsQuery.isError && !runsQuery.isLoading && (
          <p className="field-help">
            Showing {filteredRuns.length} of {runs.length} recorded runs.
          </p>
        )}
      </section>
    </>
  )
}
