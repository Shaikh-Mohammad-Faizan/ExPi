import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  FlaskConical,
  Database,
  AlertCircle,
  LoaderCircle,
  Info,
  Lock,
} from 'lucide-react'
import {
  getDatasets,
  getDatasetProfile,
} from '../../lib/api'

const MODEL_OPTIONS = [
  {
    id: 'dummy_baseline',
    name: 'Dummy Baseline',
    description: 'Reference model for baseline comparison.',
  },
  {
    id: 'random_forest',
    name: 'Random Forest',
    description: 'Tree-based ensemble model.',
  },
  {
    id: 'hist_gradient_boosting',
    name: 'Hist Gradient Boosting',
    description: 'Histogram-based gradient boosting model.',
  },
]

export default function Experiments() {
  const [datasetId, setDatasetId] = useState('')
  const [targetColumn, setTargetColumn] = useState('')
  const [taskType, setTaskType] = useState<
    'classification' | 'regression'
  >('classification')
  const [researchQuestion, setResearchQuestion] = useState('')
  const [selectedModels, setSelectedModels] = useState<string[]>([
    'dummy_baseline',
    'random_forest',
    'hist_gradient_boosting',
  ])

  const datasetsQuery = useQuery({
    queryKey: ['datasets'],
    queryFn: getDatasets,
  })

  const profileQuery = useQuery({
    queryKey: ['dataset-profile', datasetId],
    queryFn: () => getDatasetProfile(datasetId),
    enabled: Boolean(datasetId),
    retry: false,
  })

  function handleDatasetChange(id: string) {
    setDatasetId(id)
    setTargetColumn('')
  }

  function toggleModel(modelId: string) {
    setSelectedModels((previous) =>
      previous.includes(modelId)
        ? previous.filter((id) => id !== modelId)
        : [...previous, modelId],
    )
  }

  const datasets = datasetsQuery.data ?? []
  const columns = profileQuery.data?.columns ?? []

  const canPrepareRequest =
    Boolean(datasetId) &&
    Boolean(targetColumn) &&
    Boolean(researchQuestion.trim()) &&
    selectedModels.length > 0

  return (
    <div className="experiments-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">RESEARCH WORKSPACE</p>
          <h1>Experiments</h1>
          <p className="page-description">
            Design and configure reproducible machine-learning experiments.
          </p>
        </div>
      </div>

      <section className="overview-panel experiment-form-panel">
        <div className="panel-heading">
          <div>
            <h2>Configure experiment</h2>
            <p>
              Define your dataset, prediction objective and candidate models.
            </p>
          </div>
          <FlaskConical size={21} />
        </div>

        <div className="experiment-form">
          <div className="experiment-field">
            <label htmlFor="experiment-dataset">Dataset</label>

            {datasetsQuery.isLoading ? (
              <div className="upload-feedback">
                <LoaderCircle className="spin" size={16} />
                Loading stored datasets...
              </div>
            ) : datasetsQuery.isError ? (
              <div className="upload-feedback error">
                <AlertCircle size={16} />
                Could not retrieve datasets: {datasetsQuery.error.message}
              </div>
            ) : datasets.length === 0 ? (
              <div className="upload-feedback">
                <Database size={16} />
                No stored datasets. Upload a CSV before creating an experiment.
              </div>
            ) : (
              <select
                id="experiment-dataset"
                value={datasetId}
                onChange={(event) => handleDatasetChange(event.target.value)}
              >
                <option value="">Select a dataset</option>
                {datasets.map((dataset) => (
                  <option
                    key={dataset.dataset_id}
                    value={dataset.dataset_id}
                  >
                    {dataset.filename}
                  </option>
                ))}
              </select>
            )}
          </div>

          <div className="experiment-field">
            <label htmlFor="experiment-target">Target column</label>

            <select
              id="experiment-target"
              value={targetColumn}
              onChange={(event) => setTargetColumn(event.target.value)}
              disabled={!datasetId || profileQuery.isLoading || profileQuery.isError}
            >
              <option value="">
                {!datasetId
                  ? 'Select a dataset first'
                  : profileQuery.isLoading
                    ? 'Loading columns...'
                    : 'Select target column'}
              </option>

              {columns.map((column) => (
                <option key={column.name} value={column.name}>
                  {column.name} ({column.data_type})
                </option>
              ))}
            </select>

            {profileQuery.isError && (
              <span className="field-help error-text">
                Dataset profiling is unavailable. Target columns cannot
                currently be loaded.
              </span>
            )}

            {profileQuery.isSuccess && columns.length === 0 && (
              <span className="field-help">
                No columns were returned by the profiling service.
              </span>
            )}
          </div>

          <div className="experiment-field">
            <label htmlFor="experiment-task">Task type</label>

            <select
              id="experiment-task"
              value={taskType}
              onChange={(event) =>
                setTaskType(
                  event.target.value as 'classification' | 'regression',
                )
              }
            >
              <option value="classification">Classification</option>
              <option value="regression">Regression</option>
            </select>
          </div>

          <div className="experiment-field">
            <label htmlFor="experiment-question">Research question</label>

            <textarea
              id="experiment-question"
              rows={4}
              placeholder="Describe what you want to investigate..."
              value={researchQuestion}
              onChange={(event) => setResearchQuestion(event.target.value)}
            />

            <span className="field-help">
              Describe the prediction objective and what you want to compare.
            </span>
          </div>

          <div className="experiment-field">
            <label>Candidate models</label>

            <div className="model-options">
              {MODEL_OPTIONS.map((model) => (
                <label className="model-option" key={model.id}>
                  <input
                    type="checkbox"
                    checked={selectedModels.includes(model.id)}
                    onChange={() => toggleModel(model.id)}
                  />

                  <span className="model-option-content">
                    <strong>{model.name}</strong>
                    <span>{model.description}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div className="experiment-integration-notice">
            <Info size={18} />
            <div>
              <strong>Experiment engine integration pending</strong>
              <p>
                Your configuration can be prepared, but experiment creation
                is not enabled until the backend endpoint and public engine
                facade are integrated.
              </p>
            </div>
          </div>

          <button
            type="button"
            className="primary-button"
            disabled
            title={
              canPrepareRequest
                ? 'Waiting for backend experiment integration'
                : 'Complete the experiment configuration first'
            }
          >
            <Lock size={16} />
            Create experiment — integration pending
          </button>
        </div>
      </section>
    </div>
  )
}
