import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  AlertCircle,
  BarChart3,
  FileText,
  Search,
} from 'lucide-react'
import { getExperimentReport } from '../../lib/api'

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') {
    return '—'
  }

  if (typeof value === 'string') {
    return value
  }

  return JSON.stringify(value, null, 2)
}

function ReportSection({
  title,
  value,
}: {
  title: string
  value: unknown
}) {
  const isEmpty =
    value === null ||
    value === undefined ||
    value === '' ||
    (Array.isArray(value) && value.length === 0) ||
    (typeof value === 'object' &&
      !Array.isArray(value) &&
      Object.keys(value as object).length === 0)

  return (
    <section className="overview-panel report-section">
      <h2>{title}</h2>
      {isEmpty ? (
        <p className="report-unavailable">
          No information returned for this section.
        </p>
      ) : (
        <pre className="report-content">{displayValue(value)}</pre>
      )}
    </section>
  )
}

export default function Reports() {
  const [experimentId, setExperimentId] = useState('')
  const [submittedId, setSubmittedId] = useState('')

  const reportQuery = useQuery({
    queryKey: ['experiment-report', submittedId],
    queryFn: () => getExperimentReport(submittedId),
    enabled: Boolean(submittedId),
    retry: false,
  })

  function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const id = experimentId.trim()

    if (id) {
      setSubmittedId(id)
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / ANALYSIS</p>
          <h1>Experiment Reports</h1>
          <p className="page-description">
            Review experiment findings, measured results and research
            recommendations.
          </p>
        </div>
      </div>

      <section className="overview-panel report-search-panel">
        <div className="panel-heading">
          <div>
            <h2>Find experiment report</h2>
            <p>
              Enter an experiment ID to retrieve its research report.
            </p>
          </div>
          <FileText size={21} color="var(--primary)" />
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
            Fetch report
          </button>
        </form>
      </section>

      {!submittedId && (
        <section className="overview-panel report-empty">
          <FileText size={26} />
          <strong>No report selected</strong>
          <span>
            Enter an experiment ID above to retrieve its report.
          </span>
        </section>
      )}

      {reportQuery.isFetching && (
        <section className="overview-panel report-empty">
          <span className="spin">
            <BarChart3 size={24} />
          </span>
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
              The report endpoint may not be implemented yet, or this
              experiment may not have a generated report.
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

          <ReportSection
            title="Summary"
            value={reportQuery.data.summary}
          />

          <ReportSection
            title="Measured results"
            value={reportQuery.data.measured_results}
          />

          <ReportSection
            title="Interpretation"
            value={reportQuery.data.interpretation}
          />

          <ReportSection
            title="Warnings"
            value={reportQuery.data.warnings}
          />

          <ReportSection
            title="Limitations"
            value={reportQuery.data.limitations}
          />

          <ReportSection
            title="Next experiment hypotheses"
            value={reportQuery.data.next_experiment_hypotheses}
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
