import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { getPlacement, generateInvoice, pushToXero, deletePlacement, getInvoicePdfUrl, getXeroStatus } from '../api'
import StatusBadge from '../components/StatusBadge'
import EmailDraftPanel from '../components/EmailDraftPanel'

function Field({ label, value }) {
  return (
    <div>
      <dt className="text-xs font-semibold text-gray-400 uppercase tracking-wide">{label}</dt>
      <dd className="mt-0.5 text-sm text-gray-900">{value || '—'}</dd>
    </div>
  )
}

function fmt(amount) {
  if (!amount) return '—'
  return `$${Number(amount).toLocaleString('en-AU', { minimumFractionDigits: 2 })}`
}

function fmtDate(d) {
  if (!d) return '—'
  return new Date(d).toLocaleDateString('en-AU', { day: 'numeric', month: 'long', year: 'numeric' })
}

export default function PlacementDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [placement, setPlacement] = useState(null)
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(null)
  const [xeroConnected, setXeroConnected] = useState(false)

  const reload = () =>
    getPlacement(id)
      .then(r => setPlacement(r.data))
      .catch(() => toast.error('Could not reload placement'))

  useEffect(() => {
    Promise.all([getPlacement(id), getXeroStatus()])
      .then(([pRes, xRes]) => {
        setPlacement(pRes.data)
        setXeroConnected(xRes.data.connected)
      })
      .catch(() => toast.error('Failed to load placement'))
      .finally(() => setLoading(false))
  }, [id])

  const handleGenerateInvoice = async () => {
    setActionLoading('invoice')
    const toastId = toast.loading('Generating PDF invoice...')
    try {
      await generateInvoice(id)
      await reload()
      toast.success('Invoice generated', { id: toastId })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Invoice generation failed', { id: toastId })
    } finally {
      setActionLoading(null)
    }
  }

  const handlePushXero = async () => {
    setActionLoading('xero')
    const toastId = toast.loading('Pushing to Xero...')
    try {
      await pushToXero(id)
      await reload()
      toast.success('Invoice created in Xero', { id: toastId })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Xero push failed', { id: toastId })
    } finally {
      setActionLoading(null)
    }
  }

  const handleDelete = async () => {
    if (!confirm('Delete this placement? This cannot be undone.')) return
    await deletePlacement(id)
    navigate('/')
    toast.success('Placement deleted')
  }

  if (loading) return <p className="text-gray-400 text-sm">Loading...</p>
  if (!placement) return <p className="text-gray-500">Placement not found.</p>

  const canGenerateInvoice = true
  const canPushXero = placement.invoice_number && xeroConnected && !placement.xero_invoice_id
  const canPushXeroDisabled = placement.invoice_number && !xeroConnected

  return (
    <div className="max-w-3xl">
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <Link to="/" className="text-sm text-blue-600 hover:underline mb-2 block">← Back to Dashboard</Link>
          <h1 className="text-2xl font-bold text-gray-900">{placement.candidate_name}</h1>
          <p className="text-gray-500 text-sm">{placement.client_company} {placement.job_title ? `· ${placement.job_title}` : ''}</p>
        </div>
        <StatusBadge status={placement.status} />
      </div>

      {/* Details card */}
      <div className="bg-white border border-gray-200 rounded-xl p-6 mb-6">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Placement Details</h2>
        <dl className="grid grid-cols-2 gap-4">
          <Field label="Candidate" value={placement.candidate_name} />
          <Field label="Client Company" value={placement.client_company} />
          <Field label="Job Title" value={placement.job_title} />
          <Field label="Invoice Amount" value={fmt(placement.invoice_amount)} />
          <Field label="Start Date" value={fmtDate(placement.start_date)} />
          <Field label="Payment Terms" value={placement.payment_terms} />
          <Field label="Contact Name" value={placement.client_contact_name} />
          <Field label="Contact Email" value={placement.client_contact_email} />
          {placement.invoice_number && <Field label="Invoice #" value={placement.invoice_number} />}
          {placement.xero_invoice_id && <Field label="Xero Invoice ID" value={placement.xero_invoice_id} />}
          {placement.source_file && <Field label="Source File" value={placement.source_file} />}
        </dl>
      </div>

      {/* Actions */}
      <div className="space-y-4 mb-6">
        {/* Step 1: Generate Invoice */}
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-gray-900">Step 1: Generate PDF Invoice</h3>
              {placement.invoice_number ? (
                <p className="text-sm text-green-600 mt-0.5">
                  Invoice {placement.invoice_number} generated.{' '}
                  <a href={getInvoicePdfUrl(id)} target="_blank" rel="noreferrer" className="underline">
                    View PDF
                  </a>
                </p>
              ) : (
                <p className="text-sm text-gray-400 mt-0.5">No invoice generated yet.</p>
              )}
            </div>
            <button
              onClick={handleGenerateInvoice}
              disabled={actionLoading === 'invoice'}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-40 transition-colors whitespace-nowrap"
            >
              {placement.invoice_number ? 'Regenerate' : 'Generate Invoice'}
            </button>
          </div>
        </div>

        {/* Step 2: Push to Xero */}
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-gray-900">Step 2: Push to Xero</h3>
              {placement.xero_invoice_id ? (
                <p className="text-sm text-green-600 mt-0.5">Synced to Xero ✓</p>
              ) : canPushXeroDisabled ? (
                <p className="text-sm text-amber-600 mt-0.5">
                  Xero not connected.{' '}
                  <Link to="/settings" className="underline">Connect in Settings</Link>
                </p>
              ) : !placement.invoice_number ? (
                <p className="text-sm text-gray-400 mt-0.5">Generate an invoice first.</p>
              ) : (
                <p className="text-sm text-gray-400 mt-0.5">Ready to push to Xero.</p>
              )}
            </div>
            <button
              onClick={handlePushXero}
              disabled={!canPushXero || actionLoading === 'xero'}
              className="px-4 py-2 bg-purple-600 text-white rounded-lg text-sm font-medium hover:bg-purple-700 disabled:opacity-40 transition-colors whitespace-nowrap"
            >
              {actionLoading === 'xero' ? 'Pushing...' : placement.xero_invoice_id ? 'Pushed ✓' : 'Push to Xero'}
            </button>
          </div>
        </div>

        {/* Step 3: Email */}
        <EmailDraftPanel placement={placement} onSent={reload} />
      </div>

      {/* Danger zone */}
      <div className="border-t border-gray-100 pt-4 text-right">
        <button
          onClick={handleDelete}
          className="text-xs text-red-400 hover:text-red-600 transition-colors"
        >
          Delete placement
        </button>
      </div>
    </div>
  )
}
