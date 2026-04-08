const STATUS_CONFIG = {
  draft: { label: 'Draft', classes: 'bg-gray-100 text-gray-600' },
  invoice_generated: { label: 'Invoice Ready', classes: 'bg-blue-100 text-blue-700' },
  xero_pushed: { label: 'In Xero', classes: 'bg-purple-100 text-purple-700' },
  email_sent: { label: 'Email Sent', classes: 'bg-green-100 text-green-700' },
}

export default function StatusBadge({ status }) {
  const config = STATUS_CONFIG[status] || { label: status, classes: 'bg-gray-100 text-gray-600' }
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${config.classes}`}>
      {config.label}
    </span>
  )
}
