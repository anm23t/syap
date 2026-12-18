import { TripSearchForm } from '../features/trip-search/TripSearchForm'

export function SearchPage() {
  return (
    <div className="site-container search-page">
      <div className="search-intro">
        <h1 className="hero-heading">
          Найдите попутчика <span>во Владивостоке</span>
        </h1>
        <p>Выберите маршрут, дату и количество мест для поездки по городу.</p>
      </div>
      <TripSearchForm />
    </div>
  )
}
