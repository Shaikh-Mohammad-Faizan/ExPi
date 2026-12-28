import { useState } from 'react'
import {
  BookOpen,
  ChevronDown,
  Database,
  FlaskConical,
  Activity,
  FileBarChart,
  ShieldCheck,
  CircleHelp,
  Workflow,
} from 'lucide-react'

const sections = [
  {
    id: 'getting-started',
    title: 'Getting started',
    description: 'Understand the ExPi workspace and its main areas.',
    icon: BookOpen,
    status: 'Available',
    content: [
      {
        heading: 'What is ExPi?',
        body: 'ExPi is an AI/ML research workflow platform designed to help researchers plan, execute, track and explain reproducible machine-learning experiments on tabular datasets.',
      },
      {
        heading: 'Workspace overview',
        body: 'The Overview page provides a summary of workspace activity. Dataset counts are retrieved from the backend. Experiment counts, run metrics and model scores appear when their respective integrations are available.',
      },
      {
        heading: 'Navigation',
        body: 'Use Datasets to manage CSV files, Experiments to configure research questions, Runs to inspect model executions, Reports to review research findings, and Settings to manage your workspace name.',
      },
    ],
  },
  {
    id: 'datasets',
    title: 'Working with datasets',
    description: 'Upload and manage CSV datasets.',
    icon: Database,
    status: 'Available',
    content: [
      {
        heading: 'Uploading a CSV',
        body: 'Open Datasets and select a CSV file from your computer. ExPi validates the file format and basic readability before storing it. A dataset ID is returned after a successful upload.',
      },
      {
        heading: 'Dataset records',
        body: 'Uploaded datasets are listed in your workspace. The dataset record includes its ID, filename, upload status and creation information.',
      },
      {
        heading: 'Dataset profiling',
        body: 'Profiling is designed to report row and column counts, duplicate rows, column data types, missing values, unique values and potential data-quality warnings. The profiling engine integration is required for the complete profile.',
      },
      {
        heading: 'Deleting a dataset',
        body: 'Use the delete action on a dataset when it is no longer needed. Deletion removes the stored file and its database record. Make sure the dataset is not needed by an experiment.',
      },
    ],
  },
  {
    id: 'experiments',
    title: 'Creating experiments',
    description: 'Configure a reproducible machine-learning research task.',
    icon: FlaskConical,
    status: 'Integration pending',
    content: [
      {
        heading: 'Choose a dataset',
        body: 'Select an uploaded dataset from the dataset selector. The selected dataset must exist in backend storage.',
      },
      {
        heading: 'Select a target column',
        body: 'Choose the column that the model should predict. The available target columns are intended to come from the real dataset profile.',
      },
      {
        heading: 'Choose a task type',
        body: 'Classification predicts categories or labels. Regression predicts numerical values.',
      },
      {
        heading: 'Describe the research question',
        body: 'Write a clear research question describing what you want to investigate. For example, compare candidate models for a particular prediction task.',
      },
      {
        heading: 'Select candidate models',
        body: 'The initial agreed model identifiers are dummy_baseline, random_forest and hist_gradient_boosting. Only implemented and validated model recipes should be executable.',
      },
      {
        heading: 'Experiment ID',
        body: 'A successful experiment creation response provides an experiment_id. This ID identifies the experiment and is used to retrieve its state, runs and report.',
      },
    ],
  },
  {
    id: 'approval',
    title: 'Experiment review and approval',
    description: 'Review the proposed experimental protocol before execution.',
    icon: ShieldCheck,
    status: 'Integration pending',
    content: [
      {
        heading: 'Review the experiment plan',
        body: 'The intended workflow presents a plan containing the target column, task type, data-splitting strategy, validation method, primary metric, candidate models, random seed and run limit.',
      },
      {
        heading: 'Validation warnings',
        body: 'Review warnings and validation errors before approving a plan. These may identify data-quality concerns, unsuitable splits or potential leakage risks.',
      },
      {
        heading: 'Human approval',
        body: 'An experiment in awaiting_approval status must receive explicit human approval before execution. Approval should never be inferred from simply creating an experiment.',
      },
    ],
  },
  {
    id: 'runs',
    title: 'Monitoring experiment runs',
    description: 'Inspect execution status and measured model results.',
    icon: Activity,
    status: 'Integration pending',
    content: [
      {
        heading: 'Finding runs',
        body: 'Use the experiment ID to retrieve the execution history associated with that experiment.',
      },
      {
        heading: 'Run statuses',
        body: 'The agreed run statuses are queued, running, completed and failed. These statuses represent actual execution records returned by the backend.',
      },
      {
        heading: 'Model metrics',
        body: 'Run records can include measured metrics, model parameters, start and finish timestamps, and error messages. Metrics should only be displayed when they are returned by a real execution.',
      },
    ],
  },
  {
    id: 'reports',
    title: 'Research reports',
    description: 'Understand the evidence and conclusions from an experiment.',
    icon: FileBarChart,
    status: 'Integration pending',
    content: [
      {
        heading: 'Report contents',
        body: 'An ExPi report is designed to include a summary, measured results, warnings, limitations, interpretation and next-experiment hypotheses.',
      },
      {
        heading: 'Measured results',
        body: 'Measured results must come from recorded experiment runs. Interpretations and hypotheses should remain clearly distinguishable from measured evidence.',
      },
      {
        heading: 'Research limitations',
        body: 'Reports should identify limitations and warnings instead of presenting uncertain findings as established facts.',
      },
    ],
  },
  {
    id: 'workflow',
    title: 'Research workflow',
    description: 'Understand the complete experiment lifecycle.',
    icon: Workflow,
    status: 'Integration pending',
    content: [
      {
        heading: 'Step 1 — Dataset upload',
        body: 'Upload and store the CSV dataset.',
      },
      {
        heading: 'Step 2 — Dataset profiling',
        body: 'Inspect the dataset structure and identify data-quality issues.',
      },
      {
        heading: 'Step 3 — Experiment planning',
        body: 'Describe the research question and generate a proposed experimental protocol.',
      },
      {
        heading: 'Step 4 — Protocol validation',
        body: 'Validate the plan and inspect warnings before execution.',
      },
      {
        heading: 'Step 5 — Human approval',
        body: 'Review and explicitly approve or reject the experiment plan.',
      },
      {
        heading: 'Step 6 — Model execution',
        body: 'Execute the approved, allow-listed model recipes and record their results.',
      },
      {
        heading: 'Step 7 — Research report',
        body: 'Review measured results, limitations, interpretations and possible next experiments.',
      },
    ],
  },
  {
    id: 'troubleshooting',
    title: 'Troubleshooting',
    description: 'Understand common errors and how to resolve them.',
    icon: CircleHelp,
    status: 'Available',
    content: [
      {
        heading: 'Backend connection failed',
        body: 'Ensure the FastAPI backend is running at http://localhost:8000 and the frontend API base URL points to the correct backend.',
      },
      {
        heading: 'Invalid CSV file',
        body: 'Check that the file is a readable CSV and that its contents are not empty or malformed.',
      },
      {
        heading: 'Duplicate filename',
        body: 'The current dataset upload implementation prevents duplicate filenames. Review the existing dataset list before uploading again.',
      },
      {
        heading: 'Service unavailable',
        body: 'A 503 response can mean the relevant engine integration is not available yet. It does not mean an experiment or model run was successfully created.',
      },
      {
        heading: 'Experiment not found',
        body: 'Check that you are using the exact experiment ID returned by the backend. IDs should be treated as opaque strings.',
      },
    ],
  },
]

export default function Documentation() {
  const [activeSection, setActiveSection] = useState('getting-started')
  const [expandedItems, setExpandedItems] = useState<string[]>(['getting-started-0'])

  const selected = sections.find((section) => section.id === activeSection)!

  function toggleItem(id: string) {
    setExpandedItems((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : [...current, id],
    )
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">RESOURCES / USER GUIDE</p>
          <h1>Documentation</h1>
          <p className="page-description">
            Learn how to use ExPi and understand its research workflow.
          </p>
        </div>
      </div>

      <section className="overview-panel docs-intro">
        <div className="settings-icon">
          <BookOpen size={22} />
        </div>
        <div>
          <span className="eyebrow">EXPERIMENTPILOT USER GUIDE</span>
          <h2>Research with clarity. Experiment with confidence.</h2>
          <p>
            Everything you need to understand datasets, experiments,
            model runs and research reports in ExPi.
          </p>
        </div>
      </section>

      <div className="docs-layout">
        <aside className="overview-panel docs-sidebar">
          <span className="docs-sidebar-label">GUIDE CONTENTS</span>
          {sections.map((section) => {
            const Icon = section.icon
            return (
              <button
                key={section.id}
                type="button"
                className={`docs-nav-item ${activeSection === section.id ? 'active' : ''}`}
                onClick={() => setActiveSection(section.id)}
              >
                <Icon size={16} />
                <span>{section.title}</span>
              </button>
            )
          })}
        </aside>

        <main className="overview-panel docs-content">
          <div className="docs-content-heading">
            <div>
              <span className="eyebrow">USER GUIDE</span>
              <h2>{selected.title}</h2>
              <p>{selected.description}</p>
            </div>
            <span className={`api-availability ${selected.status === 'Available' ? 'available' : 'pending'}`}>
              {selected.status}
            </span>
          </div>

          <div className="docs-article-list">
            {selected.content.map((item, index) => {
              const id = `${selected.id}-${index}`
              const isExpanded = expandedItems.includes(id)

              return (
                <article className="docs-article" key={id}>
                  <button
                    type="button"
                    className="docs-article-trigger"
                    onClick={() => toggleItem(id)}
                    aria-expanded={isExpanded}
                  >
                    <span>{item.heading}</span>
                    <ChevronDown
                      size={17}
                      className={isExpanded ? 'api-chevron expanded' : 'api-chevron'}
                    />
                  </button>
                  {isExpanded && (
                    <p className="docs-article-body">{item.body}</p>
                  )}
                </article>
              )
            })}
          </div>
        </main>
      </div>

      <section className="overview-panel docs-help">
        <div>
          <h3>Need the technical details?</h3>
          <p>
            Visit API Reference for endpoint paths, request formats and
            response structures.
          </p>
        </div>
        <a href="/api-reference">Explore API Reference</a>
      </section>

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
