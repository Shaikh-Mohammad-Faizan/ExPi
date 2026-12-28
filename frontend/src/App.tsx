import { BrowserRouter, Route, Routes } from 'react-router-dom'
import AppLayout from './app/AppLayout'
import Overview from './features/overview/Overview'
import Datasets from './features/datasets/Datasets'
import Experiments from './features/experiments/Experiments'
import Runs from './features/runs/Runs'
import Reports from './features/reports/Reports'
import Settings from './features/settings/Settings'
import ApiReference from './features/api-reference/ApiReference'
import Documentation from './features/documentation/Documentation'

const pageTitles: Record<string, string> = {
}

function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="page-heading">
      <div>
        <p className="eyebrow">WORKSPACE</p>
        <h1>{title}</h1>
        <p className="page-description">
          This section is not available yet.
        </p>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Overview />} />
          <Route path="datasets" element={<Datasets />} />
          <Route path="experiments" element={<Experiments />} />
          <Route path="runs" element={<Runs />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<Settings />} />
          <Route path="api-reference" element={<ApiReference />} />
          <Route path="documentation" element={<Documentation />} />

          {Object.entries(pageTitles).map(([path, title]) => (
            <Route
              key={path}
              path={path}
              element={<PlaceholderPage title={title} />}
            />
          ))}
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
