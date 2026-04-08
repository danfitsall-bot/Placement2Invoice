import { Link, useLocation } from 'react-router-dom'

const links = [
  { to: '/', label: 'Dashboard' },
  { to: '/upload', label: 'Upload Sheet' },
  { to: '/settings', label: 'Settings' },
]

export default function Navbar() {
  const { pathname } = useLocation()

  return (
    <nav className="bg-blue-700 shadow-sm">
      <div className="max-w-6xl mx-auto px-4 flex items-center h-14 gap-8">
        <span className="text-white font-bold text-lg tracking-tight">
          Placement2Invoice
        </span>
        <div className="flex gap-1">
          {links.map(({ to, label }) => {
            const active = pathname === to || (to !== '/' && pathname.startsWith(to))
            return (
              <Link
                key={to}
                to={to}
                className={`px-3 py-1.5 rounded text-sm font-medium transition-colors ${
                  active
                    ? 'bg-blue-900 text-white'
                    : 'text-blue-100 hover:bg-blue-600 hover:text-white'
                }`}
              >
                {label}
              </Link>
            )
          })}
        </div>
      </div>
    </nav>
  )
}
