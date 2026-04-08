import { useState } from 'react'

export default function DemoBanner() {
  const [dismissed, setDismissed] = useState(false)
  if (dismissed) return null

  return (
    <div className="bg-blue-600 text-white text-sm px-4 py-2.5 flex items-center justify-between">
      <div className="flex items-center gap-2">
        <span className="font-semibold">Preview mode</span>
        <span className="text-blue-200">—</span>
        <span>This is a demo with sample data. To use real features, run the app locally.</span>
      </div>
      <button
        onClick={() => setDismissed(true)}
        className="text-blue-200 hover:text-white ml-4 text-lg leading-none"
        aria-label="Dismiss"
      >
        ×
      </button>
    </div>
  )
}
