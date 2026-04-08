import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Navbar from './components/Navbar'
import DemoBanner from './components/DemoBanner'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import PlacementDetail from './pages/PlacementDetail'
import Settings from './pages/Settings'
import { IS_DEMO } from './api'

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        {IS_DEMO && <DemoBanner />}
        <Navbar />
        <main className="max-w-6xl mx-auto px-4 py-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/placements/:id" element={<PlacementDetail />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
