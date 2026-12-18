import { ArrowLeftRight, ChevronDown, Circle, MapPin } from 'lucide-react'
import { demoDistricts, demoPoints, districtFilter } from './demo-locations'

const locationFields = [
  { field: 'from', label: 'Откуда', Icon: Circle },
  { field: 'to', label: 'Куда', Icon: MapPin },
] as const

interface RouteFieldsProps {
  values: { from: string; to: string }
  errors: { from?: string; to?: string }
  onChange: (field: 'from' | 'to', value: string) => void
  onSwap: () => void
}

export function RouteFields({ values, errors, onChange, onSwap }: RouteFieldsProps) {
  return (
    <div className="route-fields">
      {locationFields.map(({ field, label, Icon }) => (
        <div className={'field route-field route-field-' + field} key={field}>
          <label htmlFor={'search-' + field}>{label}</label>
          <div className="select-shell">
            <Icon className="location-icon" size={18} aria-hidden="true" />
            <select
              className="control route-control"
              id={'search-' + field}
              name={field}
              required
              value={values[field]}
              aria-invalid={Boolean(errors[field])}
              aria-describedby={errors[field] ? 'error-' + field : undefined}
              onChange={(event) => onChange(field, event.target.value)}
            >
              <optgroup label="Точки встречи">
                {demoPoints.map(({ id, name }) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </optgroup>
              <optgroup label="Районы">
                {demoDistricts.map((district) => (
                  <option key={district} value={districtFilter(district)}>
                    {district}
                  </option>
                ))}
              </optgroup>
            </select>
            <ChevronDown className="select-chevron" size={16} aria-hidden="true" />
          </div>
          {errors[field] && (
            <p className="field-error" id={'error-' + field}>
              {errors[field]}
            </p>
          )}
        </div>
      ))}
      <button
        type="button"
        className="swap-button"
        aria-label="Поменять точки местами"
        onClick={onSwap}
      >
        <ArrowLeftRight size={19} aria-hidden="true" />
      </button>
    </div>
  )
}
