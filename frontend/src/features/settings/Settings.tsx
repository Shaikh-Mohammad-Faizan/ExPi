import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Building2,
  CheckCircle2,
  Server,
  RefreshCw,
  Save,
  XCircle,
  AlertCircle,
} from 'lucide-react'
import {
  getHealth,
  getWorkspace,
  updateWorkspace,
} from '../../lib/api'

export default function Settings() {
  const queryClient = useQueryClient()
  const [workspaceName, setWorkspaceName] = useState('')
  const [saveMessage, setSaveMessage] = useState('')

  const workspaceQuery = useQuery({
    queryKey: ['workspace'],
    queryFn: getWorkspace,
  })

  const healthQuery = useQuery({
    queryKey: ['backend-health'],
    queryFn: getHealth,
    retry: false,
  })

  useEffect(() => {
    if (workspaceQuery.data) {
      setWorkspaceName(workspaceQuery.data.name)
    }
  }, [workspaceQuery.data])

  const saveMutation = useMutation({
    mutationFn: updateWorkspace,
    onSuccess: async (workspace) => {
      await queryClient.setQueryData(['workspace'], workspace)
      await queryClient.invalidateQueries({ queryKey: ['workspace'] })
      setWorkspaceName(workspace.name)
      setSaveMessage('Workspace name saved successfully.')
    },
    onError: () => {
      setSaveMessage('')
    },
  })

  function handleSave(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaveMessage('')

    const trimmedName = workspaceName.trim()

    if (!trimmedName) {
      setSaveMessage('Workspace name cannot be empty.')
      return
    }

    if (trimmedName.length > 100) {
      setSaveMessage('Workspace name must be 100 characters or fewer.')
      return
    }

    if (trimmedName === workspaceQuery.data?.name) {
      setSaveMessage('No changes to save.')
      return
    }

    saveMutation.mutate(trimmedName)
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / CONFIGURATION</p>
          <h1>Settings</h1>
          <p className="page-description">
            Manage your workspace and monitor your application connection.
          </p>
        </div>
      </div>

      <div className="settings-layout">
        <section className="overview-panel settings-panel">
          <div className="settings-section-heading">
            <div className="settings-icon">
              <Building2 size={20} />
            </div>
            <div>
              <h2>Workspace</h2>
              <p>Manage your research workspace name.</p>
            </div>
          </div>

          {workspaceQuery.isLoading && (
            <p className="settings-feedback">Loading workspace settings...</p>
          )}

          {workspaceQuery.isError && (
            <p className="settings-feedback error">
              Could not load workspace settings: {workspaceQuery.error.message}
            </p>
          )}

          {workspaceQuery.data && (
            <form className="workspace-edit-form" onSubmit={handleSave}>
              <label htmlFor="workspace-name">Workspace name</label>

              <input
                id="workspace-name"
                type="text"
                value={workspaceName}
                onChange={(event) => {
                  setWorkspaceName(event.target.value)
                  setSaveMessage('')
                }}
                maxLength={100}
                required
              />

              <div className="workspace-save-row">
                <span className="settings-feedback" aria-live="polite">
                  {saveMessage ||
                    (saveMutation.isError
                      ? saveMutation.error.message
                      : '')}
                </span>

                <button
                  className="primary-button"
                  type="submit"
                  disabled={saveMutation.isPending}
                >
                  <Save size={15} />
                  {saveMutation.isPending ? 'Saving...' : 'Save changes'}
                </button>
              </div>

              {saveMutation.isError && (
                <p className="settings-feedback error">
                  <AlertCircle size={15} />
                  The workspace name could not be saved.
                </p>
              )}
            </form>
          )}
        </section>

        <section className="overview-panel settings-panel">
          <div className="settings-section-heading">
            <div className="settings-icon">
              <Server size={20} />
            </div>
            <div>
              <h2>API & Connection</h2>
              <p>Live connection status of your ExPi backend.</p>
            </div>
          </div>

          <div className="connection-status">
            <div className="connection-status-copy">
              {healthQuery.isSuccess ? (
                <CheckCircle2 size={19} className="connection-success" />
              ) : healthQuery.isError ? (
                <XCircle size={19} className="connection-error" />
              ) : (
                <Server size={19} />
              )}

              <div>
                <strong>
                  {healthQuery.isFetching
                    ? 'Checking connection'
                    : healthQuery.isSuccess
                      ? 'Backend connected'
                      : healthQuery.isError
                        ? 'Backend unavailable'
                        : 'Connection not checked'}
                </strong>
                <span>
                  {healthQuery.isSuccess
                    ? `Service: ${healthQuery.data.service} · Status: ${healthQuery.data.status}`
                    : healthQuery.isError
                      ? healthQuery.error.message
                      : 'Waiting for connection check.'}
                </span>
              </div>
            </div>

            <button
              className="settings-refresh-button"
              type="button"
              onClick={() => healthQuery.refetch()}
              disabled={healthQuery.isFetching}
            >
              <RefreshCw size={15} />
              Refresh
            </button>
          </div>
        </section>
      </div>

      <footer className="dashboard-footer">
        <span>Designed for What's Next.</span>
        <span className="footer-divider" />
        <small>A TECHNITES PRODUCT</small>
      </footer>
    </>
  )
}
