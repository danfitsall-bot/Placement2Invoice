import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getPlacements } from '../api'
import PlacementTable from '../components/PlacementTable'

export default function Dashboard() {
  const [placements, setPlacements] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getPlacements()
      .then(r => setPlacements(r.data))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  const stats = {
    total: placements.length,
    invoiced: placements.filter(p => p.status !== 'draft').length,
    sent: placements.filter(p => p.status === 'email_sent').length,
    totalFees: placements.reduce((sum, p) => sum + Number(p.invoice_amount || 0), 0),
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Placements</h1>
        <Link
          to="/upload"
          className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors"
        >
          + Upload Sheet
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {[
          { label: 'Total Placements', value: stats.total, color: 'text-gray-900' },
          { label: 'Invoiced', value: stats.invoiced, color: 'text-blue-700' },
          { label: 'Emails Sent', value: stats.sent, color: 'text-green-700' },
          {
            label: 'Total Fees',
            value: `$${stats.totalFees.toLocaleString('en-AU', { minimumFractionDigits: 0 })}`,
            color: 'text-gray-900',
          },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
            <p className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-1">{label}</p>
            <p className={`text-2xl font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {loading && <p className="text-gray-400 text-sm">Loading...</p>}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-700">
          Could not connect to backend: {error}. Make sure the backend is running.
        </div>
      )}
      {!loading && !error && <PlacementTable placements={placements} />}
    </div>
  )
}
