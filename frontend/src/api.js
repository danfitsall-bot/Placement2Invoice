import axios from 'axios'
import { DEMO_PLACEMENTS, DEMO_AGENCY, DEMO_EMAIL_DRAFT } from './demo/mockData'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
export const IS_DEMO = import.meta.env.VITE_DEMO_MODE === 'true'

const api = axios.create({
  baseURL: API_URL,
  timeout: 30000,
})

export default api

// ── Demo helpers ─────────────────────────────────────────────────────────────
const ok = (data) => Promise.resolve({ data })
const demoAction = () => Promise.reject({
  response: { data: { detail: 'This is a preview — run the app locally to perform real actions.' } }
})

// ── Placements ────────────────────────────────────────────────────────────────
export const uploadSheet = (file) => {
  if (IS_DEMO) return demoAction()
  const form = new FormData()
  form.append('file', file)
  return api.post('/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
}

export const getPlacements = () =>
  IS_DEMO ? ok(DEMO_PLACEMENTS) : api.get('/placements')

export const getPlacement = (id) =>
  IS_DEMO
    ? ok(DEMO_PLACEMENTS.find(p => p.id === Number(id)) || DEMO_PLACEMENTS[0])
    : api.get(`/placements/${id}`)

export const updatePlacement = (id, data) =>
  IS_DEMO ? demoAction() : api.patch(`/placements/${id}`, data)

export const deletePlacement = (id) =>
  IS_DEMO ? demoAction() : api.delete(`/placements/${id}`)

// ── Agency settings ───────────────────────────────────────────────────────────
export const getAgencySettings = () =>
  IS_DEMO ? ok(DEMO_AGENCY) : api.get('/settings/agency')

export const saveAgencySettings = (data) =>
  IS_DEMO ? demoAction() : api.put('/settings/agency', data)

// ── Invoices ──────────────────────────────────────────────────────────────────
export const generateInvoice = (id) =>
  IS_DEMO ? demoAction() : api.post(`/invoices/generate/${id}`)

export const getInvoicePdfUrl = (id) =>
  IS_DEMO ? null : `${API_URL}/invoices/${id}/pdf`

// ── Xero ──────────────────────────────────────────────────────────────────────
export const getXeroStatus = () =>
  IS_DEMO
    ? ok({ connected: true, label: 'Strive Recruitment (Demo)' })
    : api.get('/xero/status')

export const pushToXero = (id) =>
  IS_DEMO ? demoAction() : api.post(`/xero/push/${id}`)

export const disconnectXero = () =>
  IS_DEMO ? demoAction() : api.delete('/xero/disconnect')

// ── Gmail ─────────────────────────────────────────────────────────────────────
export const getGmailStatus = () =>
  IS_DEMO
    ? ok({ connected: true, label: 'invoices@striverecruitment.com.au (Demo)' })
    : api.get('/gmail/status')

export const prepareDraft = (id) => {
  if (IS_DEMO) {
    const placement = DEMO_PLACEMENTS.find(p => p.id === Number(id)) || DEMO_PLACEMENTS[0]
    return ok(DEMO_EMAIL_DRAFT(placement))
  }
  return api.post(`/gmail/draft/${id}`)
}

export const updateDraft = (id, data) =>
  IS_DEMO ? ok({ ...data, draft_id: 'demo-draft-123', attachment_name: 'INV-2026-0001.pdf' }) : api.patch(`/gmail/draft/${id}`, data)

export const sendEmail = (id) =>
  IS_DEMO ? demoAction() : api.post(`/gmail/send/${id}`)

export const disconnectGmail = () =>
  IS_DEMO ? demoAction() : api.delete('/gmail/disconnect')

// ── OAuth URLs ────────────────────────────────────────────────────────────────
export const getXeroAuthUrl = () => `${API_URL}/xero/auth`
export const getGmailAuthUrl = () => `${API_URL}/gmail/auth`
