const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/$/, '')

export interface DatasetUploadResponse {
  dataset_id: string
  filename: string
  status: 'uploaded' | 'profiling' | 'ready' | 'failed'
}

export interface DatasetColumnProfile {
  name: string
  data_type: string
  missing_count: number
  unique_count: number
}

export interface DatasetProfile {
  dataset_id: string
  filename: string
  row_count: number
  column_count: number
  duplicate_row_count: number
  columns: DatasetColumnProfile[]
  warnings: string[]
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail

    throw new Error(
      typeof detail === 'string'
        ? detail
        : `Request failed with status ${response.status}`,
    )
  }

  return response.json() as Promise<T>
}

export async function uploadDataset(
  file: File,
): Promise<DatasetUploadResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE_URL}/api/v1/datasets`, {
    method: 'POST',
    body: formData,
  })

  return handleResponse<DatasetUploadResponse>(response)
}

export async function getDatasetProfile(
  datasetId: string,
): Promise<DatasetProfile> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/datasets/${encodeURIComponent(datasetId)}/profile`,
  )

  return handleResponse<DatasetProfile>(response)
}

export async function getHealth(): Promise<{
  status: string
  service: string
}> {
  const response = await fetch(`${API_BASE_URL}/api/v1/health`)
  return handleResponse(response)
}

export async function deleteDataset(datasetId: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/datasets/${encodeURIComponent(datasetId)}`,
    { method: 'DELETE' },
  )

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : `Delete failed with status ${response.status}`,
    )
  }
}

export async function getDatasets(): Promise<DatasetUploadResponse[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/datasets`)
  return handleResponse<DatasetUploadResponse[]>(response)
}


export interface ExperimentRun {
  run_id: string
  experiment_id: string
  model_id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  metrics: Record<string, number>
  parameters: Record<string, unknown>
  started_at: string | null
  finished_at: string | null
  error_message: string | null
}

export async function getExperimentRuns(
  experimentId: string,
): Promise<ExperimentRun[]> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}/runs`,
  )
  return handleResponse<ExperimentRun[]>(response)
}

export interface ExperimentReport {
  experiment_id: string
  summary: unknown
  measured_results: unknown
  warnings: unknown
  limitations: unknown
  interpretation: unknown
  next_experiment_hypotheses: unknown
}

export async function getExperimentReport(
  experimentId: string,
): Promise<ExperimentReport> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}/report`,
  )

  return handleResponse<ExperimentReport>(response)
}
export interface Workspace {
  workspace_id: string
  name: string
  updated_at: string
}

export async function getWorkspace(): Promise<Workspace> {
  const response = await fetch(`${API_BASE_URL}/api/v1/workspace`)
  return handleResponse<Workspace>(response)
}

export async function updateWorkspace(name: string): Promise<Workspace> {
  const response = await fetch(`${API_BASE_URL}/api/v1/workspace`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ name }),
  })

  return handleResponse<Workspace>(response)
}


export interface ExperimentPlan {
  target_column: string
  task_type: 'classification' | 'regression'
  split_strategy: string
  validation_method: string
  primary_metric: string
  candidate_models: string[]
  random_seed: number
  max_runs: number
}

export interface Experiment {
  experiment_id: string
  status: string
  stage?: string
  plan: ExperimentPlan
  warnings: string[]
  created_at?: string | null
  updated_at?: string | null
}

export interface CreateExperimentRequest {
  dataset_id: string
  target_column: string
  task_type: 'classification' | 'regression'
  research_question: string
  candidate_models: string[]
}

export async function getExperiments(): Promise<Experiment[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/experiments`)
  return handleResponse<Experiment[]>(response)
}

export async function createExperiment(
  payload: CreateExperimentRequest,
): Promise<Experiment> {
  const response = await fetch(`${API_BASE_URL}/api/v1/experiments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return handleResponse<Experiment>(response)
}

export async function approveExperiment(
  experimentId: string,
): Promise<Experiment> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}/approve`,
    { method: 'POST' },
  )
  return handleResponse<Experiment>(response)
}

export async function getExperiment(
  experimentId: string,
): Promise<Experiment> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}`,
  )
  return handleResponse<Experiment>(response)
}


export interface ExecutionProgress {
  available?: boolean
  message?: string
  model_id?: string
  model_index?: number
  total_models?: number
  fold?: number
  total_folds_for_model?: number
  completed_folds_for_model?: number
  completed_folds?: number
  total_folds?: number
  progress_percent?: number
  recorded_at?: string
}

export async function getExecutionProgress(
  experimentId: string,
): Promise<ExecutionProgress> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}/progress`,
  )
  return handleResponse<ExecutionProgress>(response)
}
