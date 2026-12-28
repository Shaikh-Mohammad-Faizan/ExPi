import { useQuery } from '@tanstack/react-query'
import {
  Database,
  FlaskConical,
  Activity,
  Award,
  AlertCircle,
} from 'lucide-react'
import { getDatasets, getWorkspace } from '../../lib/api'

export default function Overview() {
  const workspaceQuery = useQuery({
    queryKey: ['workspace'],
    queryFn: getWorkspace,
  })

  const datasetsQuery = useQuery({
    queryKey: ['datasets'],
    queryFn: getDatasets,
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
      value: '—',
      note: 'Experiment data not connected',
      icon: FlaskConical,
    },
    {
      label: 'Completed runs',
      value: '—',
      note: 'Run tracking not connected',
      icon: Activity,
    },
    {
      label: 'Best model score',
      value: '—',
      note: 'No verified model results yet',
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
        {workspaceQuery.data?.name ?? 'Workspace'} · Live dataset information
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

      {datasetsQuery.isError && (
        <div className="upload-feedback error">
          <AlertCircle size={17} />
          Could not retrieve dataset information from the backend.
        </div>
      )}

      <section className="overview-panel">
        <div className="panel-heading">
          <div>
            <h2>Experiment activity</h2>
            <p>
              Performance tracking will appear here when actual experiment
              runs are available.
            </p>
          </div>
        </div>

        <div className="empty-chart">
          <Activity size={26} strokeWidth={1.5} />
          <strong>No experiment results available</strong>
          <span>
            Experiment performance charts will appear after real runs
            have been completed and their metrics are connected.
          </span>
        </div>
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
