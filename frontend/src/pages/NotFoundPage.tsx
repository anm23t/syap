import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <div className="site-container content-page">
      <h1 className="page-heading">Страница не найдена</h1>
      <p className="page-lead">Вернитесь к форме, чтобы выбрать маршрут по Владивостоку.</p>
      <Link className="button-primary" to="/">
        <ArrowLeft size={18} aria-hidden="true" /> Вернуться к поиску
      </Link>
    </div>
  )
}
