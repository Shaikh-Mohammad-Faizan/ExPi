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

export interface ExperimentRunsResponse {
  experiment_id: string
  runs: ExperimentRun[]
}

export async function getExperimentRuns(
  experimentId: string,
): Promise<ExperimentRunsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/experiments/${encodeURIComponent(experimentId)}/runs`,
  )
  return handleResponse<ExperimentRunsResponse>(response)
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
