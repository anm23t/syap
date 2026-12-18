import { Route as RouteIcon } from 'lucide-react'
import { Link, NavLink } from 'react-router'

export function SiteHeader() {
  return (
    <header className="border-b border-line bg-white">
      <div className="site-container flex min-h-17 items-center justify-between gap-2 sm:min-h-19">
        <Link
          className="brand inline-flex items-center gap-2.5 rounded-lg"
          to="/"
          aria-label="SYAP, на главную"
        >
          <span className="brand-icon" aria-hidden="true">
            <RouteIcon size={20} strokeWidth={2} />
          </span>
          <span>SYAP</span>
        </Link>
        <nav className="flex items-center gap-0.5 sm:gap-2" aria-label="Основная навигация">
          <NavLink className="nav-link" end to="/">
            Поиск
          </NavLink>
          <NavLink className="nav-link" end to="/how-it-works">
            Как это работает
          </NavLink>
        </nav>
      </div>
    </header>
  )
}
