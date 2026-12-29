import { useLocation } from 'react-router-dom'

const pageNames: Record<string, string> = {
  '/': 'Overview',
  '/datasets': 'Datasets',
  '/experiments': 'Experiments',
  '/runs': 'Runs',
  '/reports': 'Reports',
  '/documentation': 'Documentation',
  '/api-reference': 'API Reference',
  '/settings': 'Settings',
}

export default function Topbar() {
  const { pathname } = useLocation()

  return (
    <header className="topbar">
      <div className="breadcrumbs">
        <span>Workspace</span>
        <span className="breadcrumb-divider">/</span>
        <strong>{pageNames[pathname] ?? 'Overview'}</strong>
      </div>
    </header>
  )
}
