import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts'
import {
  Database,
  FlaskConical,
  Activity,
  Award,
  AlertCircle,
  LoaderCircle,
} from 'lucide-react'
import {
  getDatasets,
  getWorkspace,
  getExperiments,
  getExperimentRuns,
  getExecutionProgress,
} from '../../lib/api'


function ActiveExperimentProgress({ experimentId }: { experimentId: string }) {
  const query = useQuery({
    queryKey: ['experiment-progress', experimentId],
    queryFn: () => getExecutionProgress(experimentId),
    refetchInterval: 2000,
  })

  const progress = query.data
  const percent = progress?.progress_percent

  return (
    <div style={{ marginTop: 12 }}>
      {query.isLoading ? (
        <p className="field-help">Retrieving execution progress...</p>
      ) : query.isError || !progress || progress.available === false ? (
        <p className="field-help">Execution progress not available.</p>
      ) : (
        <>
          <strong>{progress.model_id?.replaceAll('_', ' ') || 'Model execution'}</strong>
          {typeof percent === 'number' ? (
            <>
              <div style={{ height: 6, background: 'var(--border, #e5e7eb)', borderRadius: 8, overflow: 'hidden', marginTop: 8 }}>
                <div style={{ width: `${Math.min(100, Math.max(0, percent))}%`, height: '100%', background: 'var(--accent, #34745d)' }} />
              </div>
              <p className="field-help">
                {progress.completed_folds ?? 0}/{progress.total_folds ?? '—'} folds · {percent}%
              </p>
            </>
          ) : (
            <p className="field-help">
              Fold {progress.fold ?? '—'} of {progress.total_folds_for_model ?? '—'}
            </p>
          )}
        </>
      )}
    </div>
  )
}

export default function Overview() {
  const [selectedMetric, setSelectedMetric] = useState('accuracy')
  const [selectedExperimentId, setSelectedExperimentId] = useState('')
  const workspaceQuery = useQuery({
    queryKey: ['workspace'],
    queryFn: getWorkspace,
  })

  const datasetsQuery = useQuery({
    queryKey: ['datasets'],
    queryFn: getDatasets,
    refetchInterval: 10000,
  })

  const dashboardQuery = useQuery({
    queryKey: ['overview-experiment-data'],
    queryFn: async () => {
      const experiments = await getExperiments()

      const runGroups = await Promise.all(
        experiments.map(async (experiment) => ({
          experiment,
          runs: await getExperimentRuns(experiment.experiment_id),
        })),
      )

      return {
        experiments,
        runs: runGroups.flatMap(({ runs }) => runs),
      }
    },
    refetchInterval: 10000,
  })

  const experiments = dashboardQuery.data?.experiments ?? []
  const runs = dashboardQuery.data?.runs ?? []

  const completedRuns = runs.filter(
    (run) => run.status.toLowerCase() === 'completed',
  )

  const scoredRuns = completedRuns.flatMap((run) => {
    const experiment = experiments.find(
      (item) => item.experiment_id === run.experiment_id,
    )
    const metricName = experiment?.plan?.primary_metric
    const score = metricName ? run.metrics?.[metricName] : undefined

    return typeof score === 'number' && Number.isFinite(score)
      ? [{ run, metricName: metricName!, score }]
      : []
  })

  const bestScore = scoredRuns.length
    ? scoredRuns.reduce((best, current) =>
        current.metricName.toLowerCase().includes('loss') ||
        current.metricName.toLowerCase().includes('error')
          ? current.score < best.score ? current : best
          : current.score > best.score ? current : best,
      )
    : null

  const activeExperiment =
    experiments.find((item) => item.experiment_id === selectedExperimentId) ??
    [...experiments].reverse().find((item) =>
      completedRuns.some((run) => run.experiment_id === item.experiment_id)
    )

  const performanceData = completedRuns
    .filter((run) => run.experiment_id === activeExperiment?.experiment_id)
    .filter((run) => typeof run.metrics?.[selectedMetric] === 'number')
    .map((run) => {
      const std = run.parameters?.std_metrics
      const deviation =
        std && typeof std === 'object'
          ? (std as Record<string, unknown>)[selectedMetric]
          : undefined

      return {
        model: run.model_id,
        label: run.model_id.replaceAll('_', ' '),
        score: Number((run.metrics[selectedMetric] * 100).toFixed(2)),
        deviation:
          typeof deviation === 'number'
            ? Number((deviation * 100).toFixed(2))
            : null,
      }
    })

  const metrics = [
    {
      label: 'Datasets',
      value: datasetsQuery.isLoading
        ? '...'
        : datasetsQuery.isError
          ? '—'
          : String(datasetsQuery.data?.length ?? 0),
      note: datasetsQuery.isError
        ? 'Unable to retrieve dataset count'
        : 'Stored in your workspace',
      icon: Database,
    },
    {
      label: 'Experiments',
      value: dashboardQuery.isLoading
        ? '...'
        : dashboardQuery.isError
          ? '—'
          : String(experiments.length),
      note: dashboardQuery.isError
        ? 'Unable to retrieve experiment data'
        : 'Saved backend experiments',
      icon: FlaskConical,
    },
    {
      label: 'Completed runs',
      value: dashboardQuery.isLoading
        ? '...'
        : dashboardQuery.isError
          ? '—'
          : String(completedRuns.length),
      note: dashboardQuery.isError
        ? 'Run tracking unavailable'
        : `${runs.length} total recorded model runs`,
      icon: Activity,
    },
    {
      label: 'Best model score',
      value: dashboardQuery.isLoading
        ? '...'
        : dashboardQuery.isError
          ? '—'
          : bestScore
            ? bestScore.score.toLocaleString(undefined, {
                maximumFractionDigits: 4,
              })
            : '—',
      note: bestScore
        ? `Best ${bestScore.metricName} · ${bestScore.run.model_id}`
        : 'No completed run with a primary metric',
      icon: Award,
    },
  ]

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE</p>
          <h1>{workspaceQuery.data?.name ?? 'Workspace'} Overview</h1>
          <p className="page-description">
            A clear view of your research activity and experiment performance.
          </p>
        </div>
      </div>

      <div className="context-line">
        <span className="status-dot" />
        {workspaceQuery.data?.name ?? 'Workspace'} · Live research information
      </div>

      <section className="metric-grid">
        {metrics.map(({ label, value, note, icon: Icon }) => (
          <article className="metric-card" key={label}>
            <div className="metric-top">
              <span>{label}</span>
              <Icon size={18} />
            </div>
            <div className="metric-value">{value}</div>
            <div className="metric-note">{note}</div>
          </article>
        ))}
      </section>


      <section className="overview-panel">
        <div className="panel-heading">
          <div>
            <h2>Active experiments</h2>
            <p>Live execution status from the backend.</p>
          </div>
          <Activity size={21} />
        </div>

        {dashboardQuery.isLoading ? (
          <div className="empty-chart">Loading active experiments...</div>
        ) : dashboardQuery.isError ? (
          <div className="empty-chart">Active experiment data unavailable.</div>
        ) : (() => {
          const active = experiments.filter((experiment) =>
            ['awaiting_approval', 'approved', 'queued', 'running', 'executing']
              .includes(experiment.status.toLowerCase())
          )

          if (active.length === 0) {
            return <div className="empty-chart">No active experiments.</div>
          }

          return (
            <div className="experiment-saved-list">
              {active.map((experiment) => (
                <div className="upload-feedback" key={experiment.experiment_id}>
                  <FlaskConical size={17} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <strong>{experiment.plan?.target_column || 'Experiment'}</strong>
                    <p>{experiment.status.replaceAll('_', ' ')}</p>
                    <p className="field-help" title={experiment.experiment_id}>
                      ID: {experiment.experiment_id.slice(0, 12)}…
                    </p>
                    {!['awaiting_approval'].includes(experiment.status.toLowerCase()) && (
                      <ActiveExperimentProgress experimentId={experiment.experiment_id} />
                    )}
                  </div>
                </div>
              ))}
            </div>
          )
        })()}
      </section>

      {(datasetsQuery.isError || dashboardQuery.isError) && (
        <div className="upload-feedback error">
          <AlertCircle size={17} />
          Some dashboard information could not be retrieved. Check the backend
          connection and refresh.
        </div>
      )}

      <section className="overview-panel">
        <div className="panel-heading">
          <div>
            <h2>Model performance comparison</h2>
            <p>Compare models from one experiment at a time.</p>
          </div>
          <Award size={21} />
        </div>

        <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'center', marginBottom: 24 }}>
          <label htmlFor="overview-experiment">Experiment</label>
          <select
            id="overview-experiment"
            value={activeExperiment?.experiment_id ?? ''}
            onChange={(event) => setSelectedExperimentId(event.target.value)}
            style={{ minWidth: 260, maxWidth: '100%', padding: '10px 12px', border: '1px solid #d9dedb', borderRadius: 8, background: 'white', color: 'inherit' }}
          >
            {experiments
              .filter((experiment) =>
                completedRuns.some((run) => run.experiment_id === experiment.experiment_id)
              )
              .map((experiment) => (
                <option key={experiment.experiment_id} value={experiment.experiment_id}>
                  {experiment.plan?.target_column || 'Experiment'} · {experiment.experiment_id.slice(0, 8)}
                </option>
              ))}
          </select>

          <label htmlFor="overview-metric">Metric</label>
          <select
            id="overview-metric"
            value={selectedMetric}
            onChange={(event) => setSelectedMetric(event.target.value)}
            style={{ padding: '10px 12px', border: '1px solid #d9dedb', borderRadius: 8, background: 'white', color: 'inherit' }}
          >
            <option value="accuracy">Accuracy</option>
            <option value="precision">Precision</option>
            <option value="recall">Recall</option>
            <option value="f1">F1 score</option>
          </select>
        </div>

        {dashboardQuery.isLoading ? (
          <div className="empty-chart">
            <LoaderCircle className="spin" size={26} />
            <strong>Loading model performance...</strong>
          </div>
        ) : dashboardQuery.isError ? (
          <div className="empty-chart">
            <AlertCircle size={26} />
            <strong>Performance data unavailable</strong>
          </div>
        ) : performanceData.length === 0 ? (
          <div className="empty-chart">
            <Activity size={26} />
            <strong>No completed runs contain this metric</strong>
            <span>Select another experiment or metric.</span>
          </div>
        ) : (
          <div style={{ width: '100%', height: Math.max(260, performanceData.length * 76 + 65) }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={performanceData}
                layout="vertical"
                margin={{ top: 10, right: 35, left: 12, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tickFormatter={(value) => `${value}%`}
                />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={165}
                  tick={{ fontSize: 12 }}
                />
                <Tooltip
                  formatter={(value, _name, item) => {
                    const deviation = item.payload.deviation
                    return [
                      `${value}%${deviation !== null ? ` ± ${deviation}% SD` : ''}`,
                      selectedMetric,
                    ]
                  }}
                />
                <Bar
                  dataKey="score"
                  name={selectedMetric}
                  fill="#34745d"
                  radius={[0, 6, 6, 0]}
                  maxBarSize={34}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
        <p style={{ color: '#858b87', fontSize: 12, marginTop: 12 }}>
          Scores are calculated from completed backend runs. Standard deviation is shown when supplied by the experiment engine.
        </p>
      </section>

      <section className="overview-panel">
        <div className="panel-heading">
          <div>
            <h2>Experiment activity</h2>
            <p>Actual model runs and measured metrics.</p>
          </div>
          <Activity size={21} />
        </div>

        {dashboardQuery.isLoading ? (
          <div className="empty-chart">
            <LoaderCircle className="spin" size={26} />
            <strong>Loading experiment activity</strong>
          </div>
        ) : dashboardQuery.isError ? (
          <div className="empty-chart">
            <AlertCircle size={26} />
            <strong>Experiment activity unavailable</strong>
          </div>
        ) : runs.length === 0 ? (
          <div className="empty-chart">
            <Activity size={26} />
            <strong>No model runs recorded</strong>
          </div>
        ) : (
          <div className="table-container" style={{ overflowX: 'auto' }}>
            <table className="data-table" style={{ width: '100%', minWidth: 680, borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left', padding: '14px 16px' }}>Model</th>
                  <th style={{ textAlign: 'left', padding: '14px 16px' }}>Experiment</th>
                  <th style={{ textAlign: 'left', padding: '14px 16px' }}>Status</th>
                  <th style={{ textAlign: 'right', padding: '14px 16px' }}>Primary metric</th>
                </tr>
              </thead>
              <tbody>
                {[...runs]
                  .sort((a, b) =>
                    (b.finished_at ?? b.started_at ?? '').localeCompare(
                      a.finished_at ?? a.started_at ?? '',
                    ),
                  )
                  .slice(0, 12)
                  .map((run) => {
                    const experiment = experiments.find(
                      (item) => item.experiment_id === run.experiment_id,
                    )
                    const metricName = experiment?.plan?.primary_metric || 'accuracy'
                    const score = run.metrics?.[metricName] ?? run.metrics?.accuracy
                    const modelName = run.model_id.replaceAll('_', ' ')

                    return (
                      <tr key={run.run_id}>
                        <td style={{ padding: '14px 16px', textTransform: 'capitalize' }}>{modelName}</td>
                        <td style={{ padding: '14px 16px' }} title={run.experiment_id}>
                          {run.experiment_id.slice(0, 8)}…
                        </td>
                        <td style={{ padding: '14px 16px' }}>
                          <span className={`status-badge ${run.status.toLowerCase()}`}>
                            {run.status}
                          </span>
                        </td>
                        <td style={{ padding: '14px 16px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                          {typeof score === 'number'
                            ? `${metricName}: ${(score * 100).toFixed(2)}%`
                            : 'Not available'}
                        </td>
                      </tr>
                    )
                  })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="overview-panel queue-panel">
        <div className="panel-heading">
          <div>
            <h2>Research workflow</h2>
            <p>Experiment lifecycle stages.</p>
          </div>
        </div>

        <div className="workflow-steps">
          {[
            'Dataset upload',
            'Dataset profiling',
            'Protocol review',
            'Experiment execution',
            'Research report',
          ].map((step, index) => (
            <div className="workflow-step" key={step}>
              <span className="step-number">
                {String(index + 1).padStart(2, '0')}
              </span>
              <span>{step}</span>
            </div>
          ))}
        </div>
      </section>

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
