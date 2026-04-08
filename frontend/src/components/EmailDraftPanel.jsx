import { useState } from 'react'
import toast from 'react-hot-toast'
import { prepareDraft, updateDraft, sendEmail, getInvoicePdfUrl } from '../api'

export default function EmailDraftPanel({ placement, onSent }) {
  const [draft, setDraft] = useState(null)
  const [form, setForm] = useState({ to: '', subject: '', body: '' })
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(placement.status === 'email_sent')

  const handlePrepare = async () => {
    setLoading(true)
    try {
      const { data } = await prepareDraft(placement.id)
      setDraft(data)
      setForm({ to: data.to, subject: data.subject, body: data.body })
      toast.success('Draft prepared')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to prepare draft')
    } finally {
      setLoading(false)
    }
  }

  const handleUpdate = async () => {
    setLoading(true)
    try {
      const { data } = await updateDraft(placement.id, form)
      setDraft(data)
      toast.success('Draft updated')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update draft')
    } finally {
      setLoading(false)
    }
  }

  const handleSend = async () => {
    setLoading(true)
    const toastId = toast.loading('Sending email...')
    try {
      await sendEmail(placement.id)
      toast.success(`Email sent to ${form.to}`, { id: toastId })
      setSent(true)
      onSent?.()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to send email', { id: toastId })
    } finally {
      setLoading(false)
    }
  }

  if (sent) {
    return (
      <div className="bg-green-50 border border-green-200 rounded-xl p-6">
        <div className="flex items-center gap-3">
          <span className="text-2xl">✅</span>
          <div>
            <p className="font-semibold text-green-800">Email sent</p>
            <p className="text-sm text-green-600">
              Invoice emailed to {placement.client_contact_email}
              {placement.email_sent_at
                ? ` on ${new Date(placement.email_sent_at).toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' })}`
                : ''}
            </p>
          </div>
        </div>
      </div>
    )
  }

  if (!draft) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-6">
        <h3 className="font-semibold text-gray-900 mb-2">Step 3: Send Invoice Email</h3>
        <p className="text-sm text-gray-500 mb-4">
          Prepare a draft email with the invoice PDF attached. You can review and edit it before sending.
        </p>
        {!placement.invoice_pdf_path && (
          <p className="text-sm text-amber-600 mb-3">Generate a PDF invoice first (Step 1 above).</p>
        )}
        <button
          onClick={handlePrepare}
          disabled={loading || !placement.invoice_pdf_path}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? 'Preparing...' : 'Prepare Email Draft'}
        </button>
      </div>
    )
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-gray-900">Draft Email — Review Before Sending</h3>
        <a
          href={getInvoicePdfUrl(placement.id)}
          target="_blank"
          rel="noreferrer"
          className="text-sm text-blue-600 hover:underline flex items-center gap-1"
        >
          📎 {draft.attachment_name}
        </a>
      </div>

      <div className="space-y-3">
        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">To</label>
          <input
            type="email"
            value={form.to}
            onChange={e => setForm(f => ({ ...f, to: e.target.value }))}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Subject</label>
          <input
            type="text"
            value={form.subject}
            onChange={e => setForm(f => ({ ...f, subject: e.target.value }))}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Body</label>
          <textarea
            rows={12}
            value={form.body}
            onChange={e => setForm(f => ({ ...f, body: e.target.value }))}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500 resize-y"
          />
        </div>
      </div>

      <div className="flex items-center justify-between pt-2 border-t border-gray-100">
        <button
          onClick={() => setDraft(null)}
          className="px-3 py-1.5 text-sm text-gray-500 hover:text-gray-700 transition-colors"
          disabled={loading}
        >
          Cancel
        </button>
        <div className="flex gap-3">
          <button
            onClick={handleUpdate}
            disabled={loading}
            className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-40 transition-colors"
          >
            {loading ? 'Saving...' : 'Update Draft'}
          </button>
          <button
            onClick={handleSend}
            disabled={loading}
            className="px-5 py-2 bg-green-600 text-white rounded-lg text-sm font-semibold hover:bg-green-700 disabled:opacity-40 transition-colors flex items-center gap-2"
          >
            {loading ? 'Sending...' : '→ Send'}
          </button>
        </div>
      </div>
    </div>
  )
}
