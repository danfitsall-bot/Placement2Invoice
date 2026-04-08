import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import {
  getAgencySettings, saveAgencySettings,
  getXeroStatus, disconnectXero,
  getGmailStatus, disconnectGmail,
  getXeroAuthUrl, getGmailAuthUrl,
  IS_DEMO,
} from '../api'

function ConnectionCard({ title, description, status, loading, onConnect, onDisconnect, connectHref }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold text-gray-900">{title}</h3>
          <p className="text-sm text-gray-500 mt-0.5">{description}</p>
          {loading ? (
            <p className="text-sm text-gray-400 mt-2">Checking...</p>
          ) : status?.connected ? (
            <p className="text-sm text-green-600 mt-2 font-medium">✓ Connected — {status.label}</p>
          ) : (
            <p className="text-sm text-gray-400 mt-2">Not connected</p>
          )}
        </div>
        <div className="flex flex-col gap-2 min-w-[120px] text-right">
          {status?.connected ? (
            <button
              onClick={onDisconnect}
              className="text-xs text-red-400 hover:text-red-600 transition-colors"
            >
              Disconnect
            </button>
          ) : (
            <a
              href={connectHref}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors text-center"
            >
              Connect
            </a>
          )}
        </div>
      </div>
    </div>
  )
}

export default function Settings() {
  const [params] = useSearchParams()
  const [agency, setAgency] = useState(null)
  const [xeroStatus, setXeroStatus] = useState(null)
  const [gmailStatus, setGmailStatus] = useState(null)
  const [loadingStatus, setLoadingStatus] = useState(true)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    // Handle OAuth callbacks
    const xeroResult = params.get('xero')
    const gmailResult = params.get('gmail')
    if (xeroResult === 'success') toast.success(`Xero connected: ${params.get('org') || 'OK'}`)
    if (xeroResult === 'error') toast.error(`Xero connection failed: ${params.get('message') || 'error'}`)
    if (gmailResult === 'success') toast.success(`Gmail connected: ${params.get('email') || 'OK'}`)
    if (gmailResult === 'error') toast.error(`Gmail connection failed: ${params.get('message') || 'error'}`)

    Promise.all([getAgencySettings(), getXeroStatus(), getGmailStatus()])
      .then(([aRes, xRes, gRes]) => {
        setAgency(aRes.data)
        setXeroStatus(xRes.data)
        setGmailStatus(gRes.data)
      })
      .catch(() => toast.error('Could not load settings'))
      .finally(() => setLoadingStatus(false))
  }, [])

  const handleSaveAgency = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const { data } = await saveAgencySettings(agency)
      setAgency(data)
      toast.success('Agency settings saved')
    } catch {
      toast.error('Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  const handleDisconnectXero = async () => {
    await disconnectXero()
    setXeroStatus({ connected: false, label: 'Not connected' })
    toast.success('Xero disconnected')
  }

  const handleDisconnectGmail = async () => {
    await disconnectGmail()
    setGmailStatus({ connected: false, label: 'Not connected' })
    toast.success('Gmail disconnected')
  }

  const F = ({ label, id, type = 'text', value, onChange, placeholder }) => (
    <div>
      <label htmlFor={id} className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
        {label}
      </label>
      <input
        id={id}
        type={type}
        value={value || ''}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
    </div>
  )

  return (
    <div className="max-w-2xl space-y-8">
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      {/* Integrations */}
      <section>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Integrations</h2>
        <div className="space-y-4">
          <ConnectionCard
            title="Xero"
            description="Sync invoices directly to your Xero accounting system."
            status={xeroStatus}
            loading={loadingStatus}
            connectHref={IS_DEMO ? '#' : getXeroAuthUrl()}
            onDisconnect={handleDisconnectXero}
          />
          <ConnectionCard
            title="Gmail"
            description="Send invoice emails from your Gmail account."
            status={gmailStatus}
            loading={loadingStatus}
            connectHref={IS_DEMO ? '#' : getGmailAuthUrl()}
            onDisconnect={handleDisconnectGmail}
          />
        </div>
      </section>

      {/* Agency details */}
      <section>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Agency Details</h2>
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <p className="text-sm text-gray-500 mb-5">
            These details appear on every generated invoice. Fill them in before generating your first invoice.
          </p>
          {agency && (
            <form onSubmit={handleSaveAgency} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <F label="Agency Name" id="name" value={agency.agency_name}
                   onChange={v => setAgency(a => ({ ...a, agency_name: v }))}
                   placeholder="Strive Recruitment" />
                <F label="ABN" id="abn" value={agency.agency_abn}
                   onChange={v => setAgency(a => ({ ...a, agency_abn: v }))}
                   placeholder="00 000 000 000" />
                <F label="Email" id="email" type="email" value={agency.agency_email}
                   onChange={v => setAgency(a => ({ ...a, agency_email: v }))}
                   placeholder="invoices@agency.com" />
                <F label="Phone" id="phone" value={agency.agency_phone}
                   onChange={v => setAgency(a => ({ ...a, agency_phone: v }))}
                   placeholder="+61 4XX XXX XXX" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Address</label>
                <textarea
                  value={agency.agency_address || ''}
                  onChange={e => setAgency(a => ({ ...a, agency_address: e.target.value }))}
                  rows={2}
                  placeholder="Level 1, 123 Street, Sydney NSW 2000"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <F label="Bank Account Name" id="bank_name" value={agency.bank_account_name}
                   onChange={v => setAgency(a => ({ ...a, bank_account_name: v }))}
                   placeholder="Your Agency Pty Ltd" />
                <F label="BSB" id="bsb" value={agency.bank_bsb}
                   onChange={v => setAgency(a => ({ ...a, bank_bsb: v }))}
                   placeholder="000-000" />
                <F label="Account Number" id="account" value={agency.bank_account_number}
                   onChange={v => setAgency(a => ({ ...a, bank_account_number: v }))}
                   placeholder="000000000" />
                <div>
                  <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">GST Rate</label>
                  <select
                    value={agency.gst_rate}
                    onChange={e => setAgency(a => ({ ...a, gst_rate: parseFloat(e.target.value) }))}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value={0.10}>10% GST (Australia)</option>
                    <option value={0.15}>15% GST (New Zealand)</option>
                    <option value={0}>No GST (GST-free)</option>
                  </select>
                </div>
              </div>
              <div className="pt-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="px-5 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-40 transition-colors"
                >
                  {saving ? 'Saving...' : 'Save Agency Details'}
                </button>
              </div>
            </form>
          )}
        </div>
      </section>
    </div>
  )
}
