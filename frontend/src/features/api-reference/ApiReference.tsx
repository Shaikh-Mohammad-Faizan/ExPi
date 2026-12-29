import { useState } from 'react'
import {
  BookOpen,
  ChevronDown,
  ExternalLink,
  FileJson,
  Server,
} from 'lucide-react'

type Endpoint = {
  method: 'GET' | 'POST' | 'PUT' | 'DELETE'
  path: string
  title: string
  description: string
  status: 'Available' | 'Integration pending'
  request?: string
  response?: string
}

const groups: { name: string; endpoints: Endpoint[] }[] = [
  {
    name: 'Health',
    endpoints: [
      {
        method: 'GET',
        path: '/health',
        title: 'Health check',
        description: 'Check whether the ExPi backend is responding.',
        status: 'Available',
        response: '{\n  "status": "ok",\n  "service": "expi-api"\n}',
      },
    ],
  },
  {
    name: 'Datasets',
    endpoints: [
      {
        method: 'POST',
        path: '/datasets',
        title: 'Upload dataset',
        description: 'Upload a CSV dataset using multipart/form-data. The file field must be named file.',
        status: 'Available',
        request: 'Content-Type: multipart/form-data\nField: file (CSV)',
        response: '{\n  "dataset_id": "ds_...",\n  "filename": "dataset.csv",\n  "status": "uploaded"\n}',
      },
      {
        method: 'GET',
        path: '/datasets',
        title: 'List datasets',
        description: 'Retrieve datasets currently stored in the workspace.',
        status: 'Available',
      },
      {
        method: 'GET',
        path: '/datasets/{dataset_id}/profile',
        title: 'Get dataset profile',
        description: 'Retrieve column information, missing values, unique values and profiling warnings.',
        status: 'Available',
        response: '{\n  "dataset_id": "ds_...",\n  "filename": "dataset.csv",\n  "row_count": 1000,\n  "column_count": 8,\n  "duplicate_row_count": 0,\n  "columns": [],\n  "warnings": []\n}',
      },
      {
        method: 'DELETE',
        path: '/datasets/{dataset_id}',
        title: 'Delete dataset',
        description: 'Delete a stored dataset and its database record.',
        status: 'Available',
      },
    ],
  },
  {
    name: 'Experiments',
    endpoints: [
      {
        method: 'POST',
        path: '/experiments',
        title: 'Create experiment',
        description: 'Validate a dataset reference and persist an experiment configuration with a generated experiment ID.',
        status: 'Available',
        request: '{\n  "dataset_id": "ds_...",\n  "target_column": "target",\n  "task_type": "classification",\n  "research_question": "Compare baseline and tree-based models.",\n  "candidate_models": [\n    "dummy_baseline",\n    "random_forest",\n    "hist_gradient_boosting"\n  ]\n}',
        response: '{\n  "experiment_id": "exp_...",\n  "status": "planning",\n  "plan": null,\n  "warnings": [\n    "Experiment configuration saved. Planning and ML execution are not integrated yet."\n  ]\n}',
      },
      {
        method: 'GET',
        path: '/experiments',
        title: 'List experiments',
        description: 'Retrieve persisted experiment configurations.',
        status: 'Available',
      },
      {
        method: 'GET',
        path: '/experiments/{experiment_id}',
        title: 'Get experiment state',
        description: 'Retrieve experiment status, stage, plan and timestamps.',
        status: 'Integration pending',
      },
      {
        method: 'POST',
        path: '/experiments/{experiment_id}/approve',
        title: 'Approve experiment',
        description: 'Approve a validated experiment plan before execution.',
        status: 'Integration pending',
        request: '{\n  "approved": true\n}',
      },
      {
        method: 'POST',
        path: '/experiments/{experiment_id}/reject',
        title: 'Reject experiment',
        description: 'Reject an experiment and provide a reason.',
        status: 'Integration pending',
        request: '{\n  "reason": "Please use a group-aware split."\n}',
      },
    ],
  },
  {
    name: 'Runs',
    endpoints: [
      {
        method: 'GET',
        path: '/experiments/{experiment_id}/runs',
        title: 'List experiment runs',
        description: 'Retrieve actual model execution records and measured metrics.',
        status: 'Integration pending',
      },
    ],
  },
  {
    name: 'Reports',
    endpoints: [
      {
        method: 'GET',
        path: '/experiments/{experiment_id}/report',
        title: 'Get experiment report',
        description: 'Retrieve measured results, warnings, limitations, interpretation and next experiment hypotheses.',
        status: 'Integration pending',
      },
    ],
  },
  {
    name: 'Workspace',
    endpoints: [
      {
        method: 'GET',
        path: '/workspace',
        title: 'Get workspace settings',
        description: 'Retrieve the persisted workspace name and update timestamp.',
        status: 'Available',
      },
      {
        method: 'PUT',
        path: '/workspace',
        title: 'Update workspace settings',
        description: 'Update the saved workspace name.',
        status: 'Available',
        request: '{\n  "name": "My Research Workspace"\n}',
      },
    ],
  },
]

function EndpointCard({ endpoint }: { endpoint: Endpoint }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <article className="api-endpoint">
      <button
        className="api-endpoint-trigger"
        type="button"
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
      >
        <div className="api-endpoint-main">
          <div className={`api-method ${endpoint.method.toLowerCase()}`}>
            {endpoint.method}
          </div>
          <div className="api-endpoint-info">
            <strong>{endpoint.title}</strong>
            <code>{endpoint.path}</code>
            <span>{endpoint.description}</span>
          </div>
        </div>
        <div className="api-endpoint-meta">
          <span className={`api-availability ${endpoint.status === 'Available' ? 'available' : 'pending'}`}>
            {endpoint.status}
          </span>
          <ChevronDown
            size={17}
            className={expanded ? 'api-chevron expanded' : 'api-chevron'}
          />
        </div>
      </button>

      {expanded && (
        <div className="api-endpoint-details">
          {endpoint.request && (
            <div className="api-code-section">
              <h4>Request</h4>
              <pre>{endpoint.request}</pre>
            </div>
          )}

          {endpoint.response && (
            <div className="api-code-section">
              <h4>Response format</h4>
              <pre>{endpoint.response}</pre>
            </div>
          )}

          {!endpoint.request && !endpoint.response && (
            <p className="api-no-example">
              No request or response example documented for this endpoint yet.
            </p>
          )}
        </div>
      )}
    </article>
  )
}

export default function ApiReference() {
  const totalEndpoints = groups.reduce(
    (total, group) => total + group.endpoints.length,
    0,
  )

  const availableEndpoints = groups.reduce(
    (total, group) =>
      total + group.endpoints.filter((endpoint) => endpoint.status === 'Available').length,
    0,
  )

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">DEVELOPERS / DOCUMENTATION</p>
          <h1>API Reference</h1>
          <p className="page-description">
            Explore ExPi endpoints, request formats and response structures.
          </p>
        </div>
      </div>

      <section className="overview-panel api-overview">
        <div className="api-overview-heading">
          <div className="settings-icon">
            <Server size={21} />
          </div>
          <div>
            <h2>ExPi REST API</h2>
            <p>Version 1 · JSON responses</p>
          </div>
        </div>

        <div className="api-base-url">
          <span>BASE URL</span>
          <code>http://localhost:8000/api/v1</code>
        </div>

        <div className="api-summary-stats">
          <div>
            <strong>{totalEndpoints}</strong>
            <span>Documented endpoints</span>
          </div>
          <div>
            <strong>{availableEndpoints}</strong>
            <span>Implemented endpoints</span>
          </div>
          <div>
            <strong>v1</strong>
            <span>API version</span>
          </div>
        </div>
      </section>

      <section className="overview-panel api-docs-links">
        <div className="api-overview-heading">
          <div className="settings-icon">
            <BookOpen size={21} />
          </div>
          <div>
            <h2>Interactive documentation</h2>
            <p>Explore and test endpoints directly against your running backend.</p>
          </div>
        </div>

        <div className="api-doc-link-row">
          <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
            <FileJson size={18} />
            <span>
              <strong>Swagger UI</strong>
              <small>Interactive API explorer</small>
            </span>
            <ExternalLink size={15} />
          </a>

          <a href="http://localhost:8000/redoc" target="_blank" rel="noreferrer">
            <BookOpen size={18} />
            <span>
              <strong>ReDoc</strong>
              <small>Structured API documentation</small>
            </span>
            <ExternalLink size={15} />
          </a>
        </div>
      </section>

      <div className="api-directory-heading">
        <div>
          <h2>Endpoint directory</h2>
          <p>Expand an endpoint to inspect its request and response format.</p>
        </div>
        <span>{totalEndpoints} endpoints</span>
      </div>

      <div className="api-groups">
        {groups.map((group) => (
          <section className="overview-panel api-group" key={group.name}>
            <div className="api-group-heading">
              <h3>{group.name}</h3>
              <span>{group.endpoints.length}</span>
            </div>

            <div className="api-endpoint-list">
              {group.endpoints.map((endpoint) => (
                <EndpointCard
                  key={`${endpoint.method}-${endpoint.path}`}
                  endpoint={endpoint}
                />
              ))}
            </div>
          </section>
        ))}
      </div>

      <section className="overview-panel api-conventions">
        <h2>API conventions</h2>
        <ul>
          <li>All endpoints use the <code>/api/v1</code> prefix.</li>
          <li>JSON request and response fields use <code>snake_case</code>.</li>
          <li>IDs are opaque strings.</li>
          <li>Timestamps use ISO 8601 UTC format.</li>
          <li>Errors use FastAPI standard error responses.</li>
          <li>CSV uploads use multipart/form-data with the field name <code>file</code>.</li>
        </ul>
      </section>

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
