import { Link } from 'react-router-dom'
import StatusBadge from './StatusBadge'

function fmt(amount) {
  if (!amount) return '—'
  return `$${Number(amount).toLocaleString('en-AU', { minimumFractionDigits: 2 })}`
}

function fmtDate(d) {
  if (!d) return '—'
  return new Date(d).toLocaleDateString('en-AU', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default function PlacementTable({ placements, onDelete }) {
  if (!placements?.length) {
    return (
      <div className="text-center py-16 text-gray-400">
        <p className="text-lg">No placements yet.</p>
        <p className="text-sm mt-1">Upload a placement sheet to get started.</p>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table className="min-w-full text-sm">
        <thead className="bg-gray-50 border-b border-gray-200">
          <tr>
            {['Candidate', 'Client', 'Role', 'Fee', 'Start Date', 'Invoice #', 'Status', ''].map(h => (
              <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {placements.map((p) => (
            <tr key={p.id} className="hover:bg-gray-50 transition-colors">
              <td className="px-4 py-3 font-medium text-gray-900">{p.candidate_name}</td>
              <td className="px-4 py-3 text-gray-700">{p.client_company}</td>
              <td className="px-4 py-3 text-gray-500">{p.job_title || '—'}</td>
              <td className="px-4 py-3 text-gray-700 font-mono">{fmt(p.invoice_amount)}</td>
              <td className="px-4 py-3 text-gray-500">{fmtDate(p.start_date)}</td>
              <td className="px-4 py-3 text-gray-500 font-mono text-xs">{p.invoice_number || '—'}</td>
              <td className="px-4 py-3"><StatusBadge status={p.status} /></td>
              <td className="px-4 py-3 text-right">
                <Link
                  to={`/placements/${p.id}`}
                  className="text-blue-600 hover:text-blue-800 font-medium text-xs mr-3"
                >
                  View →
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
