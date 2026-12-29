import { NavLink } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  LayoutDashboard,
  Database,
  FlaskConical,
  Activity,
  FileBarChart,
  BookOpen,
  Code2,
  Settings as SettingsIcon,
} from 'lucide-react'
import { getWorkspace } from '../../lib/api'

const workspaceLinks = [
  { label: 'Overview', path: '/', icon: LayoutDashboard },
  { label: 'Datasets', path: '/datasets', icon: Database },
  { label: 'Experiments', path: '/experiments', icon: FlaskConical },
  { label: 'Runs', path: '/runs', icon: Activity },
  { label: 'Reports', path: '/reports', icon: FileBarChart },
]

const resourceLinks = [
  { label: 'Documentation', path: '/documentation', icon: BookOpen },
  { label: 'API Reference', path: '/api-reference', icon: Code2 },
  { label: 'Settings', path: '/settings', icon: SettingsIcon },
]

export default function Sidebar() {
  const workspaceQuery = useQuery({
    queryKey: ['workspace'],
    queryFn: getWorkspace,
  })

  const workspaceName = workspaceQuery.data?.name ?? 'Research Lab'

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">ExPi</div>
        <span>ExperimentPilot</span>
      </div>

      <div className="workspace-switcher">
        <div className="workspace-avatar">R</div>
        <div className="workspace-copy">
          <strong>{workspaceName}</strong>
        </div>
      </div>

      <nav className="sidebar-nav">
        <p className="nav-heading">WORKSPACE</p>

        {workspaceLinks.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <Icon size={18} strokeWidth={1.8} />
            <span>{label}</span>
          </NavLink>
        ))}

        <p className="nav-heading resources-heading">RESOURCES</p>

        {resourceLinks.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <Icon size={18} strokeWidth={1.8} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
