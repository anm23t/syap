import { useEffect, useRef } from 'react'
import { matchPath, Route, Routes, useLocation } from 'react-router'
import { HowItWorksPage } from '../pages/HowItWorksPage'
import { NotFoundPage } from '../pages/NotFoundPage'
import { SearchPage } from '../pages/SearchPage'
import { SiteHeader } from '../widgets/site-header/SiteHeader'

export function App() {
  const { pathname } = useLocation()
  const previousPath = useRef(pathname)
  const mainRef = useRef<HTMLElement>(null)

  useEffect(() => {
    const pageTitle =
      pathname === '/'
        ? 'Поиск попутчиков во Владивостоке'
        : matchPath('/how-it-works', pathname)
          ? 'Как это работает'
          : 'Страница не найдена'
    document.title = pageTitle + ' — SYAP'

    if (previousPath.current !== pathname) {
      previousPath.current = pathname
      mainRef.current?.focus()
      window.scrollTo(0, 0)
    }
  }, [pathname])

  return (
    <>
      <a className="skip-link" href="#main-content">
        Перейти к содержимому
      </a>
      <SiteHeader />
      <main id="main-content" ref={mainRef} tabIndex={-1}>
        <Routes>
          <Route path="/" element={<SearchPage />} />
          <Route path="/how-it-works" element={<HowItWorksPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </>
  )
}
