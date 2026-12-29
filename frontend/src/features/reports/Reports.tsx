import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  AlertCircle,
  BarChart3,
  FileText,
  Lightbulb,
  ShieldAlert,
  FlaskConical,
} from 'lucide-react'
import {
  getExperimentReport,
  getExperiments,
} from '../../lib/api'

function isEmpty(value: unknown): boolean {
  return (
    value === null ||
    value === undefined ||
    value === '' ||
    (Array.isArray(value) && value.length === 0) ||
    (typeof value === 'object' &&
      !Array.isArray(value) &&
      Object.keys(value as object).length === 0)
  )
}

function formatLabel(value: string): string {
  return value
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function StructuredValue({ value }: { value: unknown }) {
  if (isEmpty(value)) {
    return <p className="report-unavailable">No information returned for this section.</p>
  }

  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return <p className="report-content">{String(value)}</p>
  }

  if (Array.isArray(value)) {
    return (
      <div style={{ display: 'grid', gap: 12 }}>
        {value.map((item, index) => (
          <div className="upload-feedback" key={index}>
            <span style={{ fontWeight: 600, minWidth: 22 }}>{index + 1}.</span>
            <div style={{ flex: 1, minWidth: 0 }}>
              <StructuredValue value={item} />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (typeof value === 'object') {
    return (
      <div style={{ display: 'grid', gap: 12 }}>
        {Object.entries(value as Record<string, unknown>).map(([key, item]) => (
          <div key={key}>
            <strong style={{ display: 'block', marginBottom: 5 }}>
              {formatLabel(key)}
            </strong>
            <StructuredValue value={item} />
          </div>
        ))}
      </div>
    )
  }

  return <p className="report-content">{String(value)}</p>
}

function ReportSection({
  title,
  value,
  icon: Icon,
}: {
  title: string
  value: unknown
  icon: typeof FileText
}) {
  return (
    <section className="overview-panel report-section">
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
        </div>
        <Icon size={20} color="var(--primary)" />
      </div>
      <StructuredValue value={value} />
    </section>
  )
}

export default function Reports() {
  const [experimentId, setExperimentId] = useState('')

  const experimentsQuery = useQuery({
    queryKey: ['report-experiments'],
    queryFn: getExperiments,
    refetchInterval: 10000,
  })

  const experiments = experimentsQuery.data ?? []

  const selectedId = experimentId || experiments[0]?.experiment_id || ''

  const reportQuery = useQuery({
    queryKey: ['experiment-report', selectedId],
    queryFn: () => getExperimentReport(selectedId),
    enabled: Boolean(selectedId),
    retry: false,
  })

  const selectedExperiment = experiments.find(
    (experiment) => experiment.experiment_id === selectedId,
  )

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / ANALYSIS</p>
          <h1>Experiment Reports</h1>
          <p className="page-description">
            Review research findings, measured results and experiment recommendations.
          </p>
        </div>
      </div>

      <section className="overview-panel report-search-panel">
        <div className="panel-heading">
          <div>
            <h2>Select an experiment</h2>
            <p>Choose a saved experiment to retrieve its report.</p>
          </div>
          <FileText size={21} color="var(--primary)" />
        </div>

        {experimentsQuery.isLoading ? (
          <p className="field-help">Loading saved experiments...</p>
        ) : experimentsQuery.isError ? (
          <div className="upload-feedback error">
            <AlertCircle size={17} />
            Unable to retrieve experiments: {experimentsQuery.error.message}
          </div>
        ) : experiments.length === 0 ? (
          <div className="report-empty">
            <FlaskConical size={25} />
            <strong>No saved experiments</strong>
            <span>Create an experiment before retrieving its report.</span>
          </div>
        ) : (
          <div className="experiment-field">
            <label htmlFor="report-experiment">Experiment</label>
            <select
              id="report-experiment"
              value={selectedId}
              onChange={(event) => setExperimentId(event.target.value)}
            >
              {experiments.map((experiment) => (
                <option
                  key={experiment.experiment_id}
                  value={experiment.experiment_id}
                >
                  {experiment.plan?.target_column || 'Experiment'} · {experiment.experiment_id.slice(0, 8)} · {experiment.status}
                </option>
              ))}
            </select>
          </div>
        )}
      </section>

      {selectedExperiment && (
        <section className="overview-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">SELECTED EXPERIMENT</p>
              <h2>{selectedExperiment.plan?.target_column || 'Experiment'}</h2>
              <p className="report-id">{selectedId}</p>
            </div>
            <FlaskConical size={22} />
          </div>
          <p>
            **Status:** {selectedExperiment.status}
          </p>
          {selectedExperiment.plan?.primary_metric && (
            <p className="field-help">
              Primary metric: {selectedExperiment.plan.primary_metric}
            </p>
          )}
        </section>
      )}

      {selectedId && reportQuery.isFetching && (
        <section className="overview-panel report-empty">
          <span className="spin"><BarChart3 size={24} /></span>
          <strong>Retrieving experiment report</strong>
          <span>Requesting report data from the backend.</span>
        </section>
      )}

      {reportQuery.isError && (
        <section className="overview-panel report-message error">
          <AlertCircle size={20} />
          <div>
            <strong>Unable to retrieve report</strong>
            <span>{reportQuery.error.message}</span>
            <span>
              This experiment may not have a generated report yet.
            </span>
          </div>
        </section>
      )}

      {reportQuery.isSuccess && (
        <div className="report-results">
          <div className="report-header">
            <div>
              <p className="eyebrow">GENERATED REPORT</p>
              <h2>Research findings</h2>
              <p className="report-id">
                Experiment ID: {reportQuery.data.experiment_id}
              </p>
            </div>
            <FileText size={25} color="var(--primary)" />
          </div>

          <ReportSection title="Summary" value={reportQuery.data.summary} icon={FileText} />
          <ReportSection title="Measured results" value={reportQuery.data.measured_results} icon={BarChart3} />
          <ReportSection title="Interpretation" value={reportQuery.data.interpretation} icon={Lightbulb} />
          <ReportSection title="Warnings" value={reportQuery.data.warnings} icon={ShieldAlert} />
          <ReportSection title="Limitations" value={reportQuery.data.limitations} icon={AlertCircle} />
          <ReportSection
            title="Next experiment hypotheses"
            value={reportQuery.data.next_experiment_hypotheses}
            icon={FlaskConical}
          />
        </div>
      )}

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
