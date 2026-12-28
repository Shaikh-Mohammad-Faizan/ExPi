
import { useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  UploadCloud,
  FileSpreadsheet,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  Database,
  Trash2,
} from 'lucide-react'

import {
  uploadDataset,
  deleteDataset,
  getDatasets,
} from '../../lib/api'

export default function Datasets() {
  const inputRef = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()

  const [dragging, setDragging] = useState(false)
  const [fileError, setFileError] = useState('')

  // Fetch actual datasets from the backend database.
  const datasetsQuery = useQuery({
    queryKey: ['datasets'],
    queryFn: getDatasets,
  })

  // Upload dataset.
  const uploadMutation = useMutation({
    mutationFn: uploadDataset,

    onSuccess: async () => {
      setFileError('')
      await queryClient.invalidateQueries({
        queryKey: ['datasets'],
      })
    },
  })

  // Delete dataset.
  const deleteMutation = useMutation({
    mutationFn: deleteDataset,

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ['datasets'],
      })
    },
  })

  // Validate and upload CSV.
  function selectFile(file?: File) {
    if (!file) return

    setFileError('')

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setFileError('Only CSV files are accepted.')
      return
    }

    uploadMutation.mutate(file)
  }

  // Confirm before permanently deleting.
  function handleDelete(datasetId: string, filename: string) {
    const confirmed = window.confirm(
      `Permanently delete "${filename}"?\n\nThis will remove the stored CSV file and its database record. This action cannot be undone.`,
    )

    if (!confirmed) return

    deleteMutation.mutate(datasetId)
  }

  const datasets = datasetsQuery.data ?? []

  return (
    <div className="datasets-page">

      {/* Page heading */}
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE</p>

          <h1>Datasets</h1>

          <p className="page-description">
            Upload and manage the datasets used in your research experiments.
          </p>
        </div>

        <button
          type="button"
          className="primary-button"
          onClick={() => inputRef.current?.click()}
          disabled={uploadMutation.isPending}
        >
          <UploadCloud size={16} />
          Upload dataset
        </button>
      </div>

      {/* Hidden CSV input */}
      <input
        ref={inputRef}
        type="file"
        accept=".csv,text/csv"
        hidden
        onChange={(event) => {
          selectFile(event.target.files?.[0])
          event.target.value = ''
        }}
      />

      {/* Upload area */}
      <section
        className={`upload-panel ${dragging ? 'dragging' : ''}`}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault()
          setDragging(false)
          selectFile(event.dataTransfer.files[0])
        }}
      >
        <div className="upload-icon">
          <UploadCloud size={25} />
        </div>

        <h2>Upload a CSV dataset</h2>

        <p>
          Drag and drop a CSV file here, or browse your computer.
        </p>

        <button
          type="button"
          className="subtle-button"
          onClick={() => inputRef.current?.click()}
          disabled={uploadMutation.isPending}
        >
          Browse files
        </button>

        <span className="upload-hint">
          CSV files only
        </span>
      </section>

      {/* Upload progress */}
      {uploadMutation.isPending && (
        <div className="upload-feedback">
          <LoaderCircle className="spin" size={17} />
          Uploading and validating your dataset...
        </div>
      )}

      {/* Upload errors */}
      {(fileError || uploadMutation.isError) && (
        <div className="upload-feedback error">
          <AlertCircle size={17} />
          {fileError ||
            uploadMutation.error?.message ||
            'Dataset upload failed.'}
        </div>
      )}

      {/* Delete errors */}
      {deleteMutation.isError && (
        <div className="upload-feedback error">
          <AlertCircle size={17} />
          {deleteMutation.error?.message ||
            'Dataset deletion failed.'}
        </div>
      )}

      {/* Dataset loading error */}
      {datasetsQuery.isError && (
        <div className="upload-feedback error">
          <AlertCircle size={17} />
          Could not load datasets: {datasetsQuery.error.message}
        </div>
      )}

      {/* Stored datasets */}
      <section className="dataset-list-section">

        <div className="panel-heading">
          <div>
            <h2>Stored datasets</h2>

            <p>
              Datasets retrieved from the ExPi backend database.
            </p>
          </div>

          <span className="session-count">
            {datasets.length} datasets
          </span>
        </div>

        {/* Loading */}
        {datasetsQuery.isLoading ? (
          <div className="datasets-empty">
            <LoaderCircle className="spin" size={24} />
            <strong>Loading datasets...</strong>
          </div>

        ) : datasets.length === 0 ? (

          /* Empty state */
          <div className="datasets-empty">
            <Database size={27} />

            <strong>No datasets found</strong>

            <span>
              Upload a CSV file to get started.
            </span>
          </div>

        ) : (

          /* Dataset records */
          <div className="dataset-list">
            {datasets.map((dataset) => (

              <article
                className="dataset-row"
                key={dataset.dataset_id}
              >

                <div className="file-icon">
                  <FileSpreadsheet size={19} />
                </div>

                <div className="dataset-details">
                  <strong>{dataset.filename}</strong>

                  <span>{dataset.dataset_id}</span>
                </div>

                <div className="dataset-status">
                  <CheckCircle2 size={15} />
                  {dataset.status}
                </div>

                {/* Delete button */}
                <button
                  type="button"
                  className="delete-button"
                  onClick={() =>
                    handleDelete(
                      dataset.dataset_id,
                      dataset.filename,
                    )
                  }
                  disabled={deleteMutation.isPending}
                  title="Delete dataset"
                  aria-label={`Delete ${dataset.filename}`}
                >
                  {deleteMutation.isPending &&
                  deleteMutation.variables === dataset.dataset_id ? (
                    <LoaderCircle
                      className="spin"
                      size={16}
                    />
                  ) : (
                    <Trash2 size={16} />
                  )}

                  Delete
                </button>

              </article>
            ))}
          </div>
        )}

      </section>
    </div>
  )
}
