import { BrowserRouter, Link, Route, Routes, useLocation } from 'react-router-dom'
import Home from './pages/Home'
import AdlibAnalysis from './pages/AdlibAnalysis'
import STRFAnalysis from './pages/STRFAnalysis'

function NavBar() {
  const location = useLocation()

  const navLinks = [
    { to: '/', label: 'Home' },
    { to: '/adlib', label: 'Adlib Analysis' },
    { to: '/strf', label: 'ST vs RF Analysis' },
  ]

  return (
    <header className="sticky top-0 z-50 border-b border-gray-200 bg-white/90 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        {/* Logo / brand */}
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="currentColor"
              className="h-5 w-5 text-white"
            >
              <path d="M3 3a1 1 0 000 2v8a5 5 0 0010 0V5a1 1 0 100-2H3zm12 0a1 1 0 100 2 5 5 0 015 5v6a1 1 0 102 0v-6a7 7 0 00-7-7z" />
            </svg>
          </div>
          <span className="text-base font-bold text-gray-900">RNA-seq Analysis Platform</span>
        </Link>

        {/* Nav links */}
        <nav className="hidden gap-1 sm:flex">
          {navLinks.map(({ to, label }) => {
            const active = location.pathname === to
            return (
              <Link
                key={to}
                to={to}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  active
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`}
              >
                {label}
              </Link>
            )
          })}
        </nav>
      </div>
    </header>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <NavBar />
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/adlib" element={<AdlibAnalysis />} />
            <Route path="/strf" element={<STRFAnalysis />} />
          </Routes>
        </main>
        <footer className="mt-16 border-t border-gray-200 bg-white py-6 text-center text-xs text-gray-400">
          RNA-seq Analysis Platform &bull; Built with FastAPI &amp; React
        </footer>
      </div>
    </BrowserRouter>
  )
}
