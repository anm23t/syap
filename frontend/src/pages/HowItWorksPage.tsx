import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'

export function HowItWorksPage() {
  return (
    <div className="site-container content-page">
      <h1 className="page-heading">Как это работает</h1>
      <p className="page-lead">
        SYAP помогает водителям и пассажирам договариваться о совместных поездках по Владивостоку.
      </p>
      <ol className="steps">
        <li>
          <h2>Выберите маршрут</h2>
          <p>
            Укажите две разные точки встречи, дату по времени Владивостока и количество мест. Поиск
            и просмотр поездок доступны гостям.
          </p>
        </li>
        <li>
          <h2>Отправьте заявку</h2>
          <p>
            Для заявки понадобятся аккаунт и указанный в профиле телефон. Места закрепляются за вами
            после подтверждения водителем.
          </p>
        </li>
        <li>
          <h2>Договоритесь о поездке</h2>
          <p>
            После подтверждения пассажир и водитель видят телефоны друг друга. Об оплате они
            договариваются вне приложения.
          </p>
        </li>
      </ol>
      <p className="page-note">
        Сейчас в деморежиме можно проверить, как заполняется форма поиска.
      </p>
      <Link className="button-primary" to="/">
        К форме поиска <ArrowRight size={18} aria-hidden="true" />
      </Link>
    </div>
  )
}
