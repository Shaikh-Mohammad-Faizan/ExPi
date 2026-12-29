import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  FlaskConical,
  Database,
  AlertCircle,
  LoaderCircle,
  Info,
} from 'lucide-react'
import {
  getDatasets,
  getExperiments,
  getDatasetProfile,
  createExperiment,
  approveExperiment,
  getExecutionProgress,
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


function ExperimentProgress({ experimentId }: { experimentId: string }) {
  const query = useQuery({
    queryKey: ['experiment-progress', experimentId],
    queryFn: () => getExecutionProgress(experimentId),
    refetchInterval: 2000,
  })

  const progress = query.data
  const percent = progress?.progress_percent
  const valid = typeof percent === 'number' &&
    typeof progress?.completed_folds === 'number' &&
    typeof progress?.total_folds === 'number'

  if (query.isLoading) return <p className="field-help">Loading progress...</p>
  if (query.isError) return <p className="field-help error-text">Progress unavailable.</p>
  if (!progress || progress.available === false) {
    return <p className="field-help">No progress recorded yet.</p>
  }

  return (
    <div style={{ marginTop: 12 }}>
      <strong>{progress.model_id?.replaceAll('_', ' ') || 'Model execution'}</strong>
      {valid ? (
        <>
          <div style={{ marginTop: 8, height: 7, background: 'var(--border, #e5e7eb)', borderRadius: 8, overflow: 'hidden' }}>
            <div style={{ width: `${Math.min(100, Math.max(0, percent))}%`, height: '100%', background: 'var(--accent, #16a34a)' }} />
          </div>
          <p className="field-help">
            {progress.completed_folds}/{progress.total_folds} folds · {percent}%
            {progress.model_index && progress.total_models
              ? ` · Model ${progress.model_index}/${progress.total_models}`
              : ''}
          </p>
        </>
      ) : (
        <p className="field-help">
          Fold {progress.fold ?? '—'} of {progress.total_folds_for_model ?? progress.total_folds ?? '—'}
        </p>
      )}
    </div>
  )
}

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

  const queryClient = useQueryClient()

  const experimentsQuery = useQuery({
    queryKey: ['experiments'],
    queryFn: getExperiments,
    refetchInterval: 5000,
  })
  const [createdExperimentId, setCreatedExperimentId] = useState('')

  const createMutation = useMutation({
    mutationFn: createExperiment,
    onSuccess: (experiment) => {
      setCreatedExperimentId(experiment.experiment_id)
      queryClient.invalidateQueries({ queryKey: ['experiments'] })
    },
  })

  const approveMutation = useMutation({
    mutationFn: approveExperiment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments'] })
    },
  })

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
              <strong>Connected to the ExPi experiment engine</strong>
              <p>
                Your configuration will be submitted to the backend for
                experiment planning and validation.
              </p>
            </div>
          </div>

          <button
            type="button"
            className="primary-button"
            disabled={!canPrepareRequest || createMutation.isPending}
            onClick={() => {
              setCreatedExperimentId('')
              createMutation.mutate({
                dataset_id: datasetId,
                target_column: targetColumn,
                task_type: taskType,
                research_question: researchQuestion.trim(),
                candidate_models: selectedModels,
              })
            }}
          >
            <FlaskConical size={16} />
            {createMutation.isPending ? 'Creating experiment...' : 'Create experiment'}
          </button>

          {createMutation.isError && (
            <div className="upload-feedback error">
              <AlertCircle size={17} />
              {createMutation.error.message}
            </div>
          )}

          {createdExperimentId && (
            <div className="upload-feedback">
              <FlaskConical size={17} />
              <div>
                <strong>Experiment created successfully</strong>
                <p>Experiment ID: {createdExperimentId}</p>
                <button
                  type="button"
                  className="primary-button"
                  disabled={approveMutation.isPending}
                  onClick={() => approveMutation.mutate(createdExperimentId)}
                >
                  {approveMutation.isPending ? 'Approving...' : 'Approve experiment'}
                </button>
                {approveMutation.isError && (
                  <p className="error-text">{approveMutation.error.message}</p>
                )}
                {approveMutation.isSuccess && (
                  <p>Experiment approved and submitted for execution.</p>
                )}
              </div>
            </div>
          )}
        </div>
      </section>


      {(() => {
        const all = experimentsQuery.data ?? []
        const activeStatuses = [
          'awaiting_approval', 'approved', 'queued', 'running', 'executing',
        ]
        const terminalStatuses = [
          'completed', 'failed', 'execution_failed', 'rejected',
          'cancelled', 'interrupted', 'validation_failed',
        ]
        const active = all.filter(e => activeStatuses.includes(e.status.toLowerCase()))
        const history = all.filter(e => terminalStatuses.includes(e.status.toLowerCase()))
        const other = all.filter(e =>
          !activeStatuses.includes(e.status.toLowerCase()) &&
          !terminalStatuses.includes(e.status.toLowerCase())
        )

        return (
          <>
            <section className="overview-panel">
              <div className="panel-heading">
                <div>
                  <h2>Active experiments</h2>
                  <p>Experiments awaiting approval or currently executing.</p>
                </div>
                <LoaderCircle size={21} />
              </div>

              {experimentsQuery.isLoading ? (
                <div className="upload-feedback">Loading active experiments...</div>
              ) : experimentsQuery.isError ? (
                <div className="upload-feedback error">{experimentsQuery.error.message}</div>
              ) : active.length === 0 ? (
                <div className="upload-feedback">No active experiments.</div>
              ) : (
                <div className="experiment-saved-list">
                  {active.map(experiment => (
                    <div className="upload-feedback" key={experiment.experiment_id}>
                      <FlaskConical size={17} />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <strong>{experiment.plan?.target_column || 'Experiment'}</strong>
                        <p>Experiment ID: {experiment.experiment_id}</p>
                        <p>Status: {experiment.status}</p>
                        {experiment.status.toLowerCase() === 'awaiting_approval' ? (
                          <button
                            type="button"
                            className="primary-button"
                            disabled={approveMutation.isPending}
                            onClick={() => approveMutation.mutate(experiment.experiment_id)}
                          >
                            {approveMutation.isPending ? 'Approving...' : 'Approve experiment'}
                          </button>
                        ) : (
                          <ExperimentProgress experimentId={experiment.experiment_id} />
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="overview-panel">
              <div className="panel-heading">
                <div>
                  <h2>Experiment history</h2>
                  <p>Completed and terminal experiments retained by the backend.</p>
                </div>
                <FlaskConical size={21} />
              </div>

              {history.length === 0 ? (
                <div className="upload-feedback">No experiment history available.</div>
              ) : (
                <div className="experiment-saved-list">
                  {history.map(experiment => (
                    <div className="upload-feedback" key={experiment.experiment_id}>
                      <FlaskConical size={17} />
                      <div>
                        <strong>{experiment.plan?.target_column || 'Experiment'}</strong>
                        <p>Experiment ID: {experiment.experiment_id}</p>
                        <p>Status: {experiment.status}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {other.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <p className="field-help">Other backend statuses</p>
                  {other.map(experiment => (
                    <p className="field-help" key={experiment.experiment_id}>
                      {experiment.experiment_id} · {experiment.status}
                    </p>
                  ))}
                </div>
              )}
            </section>
          </>
        )
      })()}

    </div>
  )
}
