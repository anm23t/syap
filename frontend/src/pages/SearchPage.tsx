import { Info } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { TripSearch } from '../widgets/trip-search/TripSearch'

export function SearchPage() {
  const [params] = useSearchParams()
  const failOnce = params.get('demo') === 'error'

  return (
    <div className="site-container search-page">
      <div className="search-intro">
        <h1 className="hero-heading">
          Попутчики <span>во Владивостоке</span>
        </h1>
        <p className="demo-note">
          <Info size={17} aria-hidden="true" />
          <span>
            <strong>Деморежим.</strong> Поездки и водители вымышлены. Время указано по Владивостоку.
          </span>
        </p>
      </div>
      <TripSearch key={String(failOnce)} failOnce={failOnce} />
    </div>
  )
}
