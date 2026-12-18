import type { ComponentProps } from 'react'
import type { SearchDraft } from './search-model'

interface SearchInputProps extends ComponentProps<'input'> {
  name: keyof SearchDraft
  label: string
  error?: string
  hint?: string
}

export function SearchInput({
  name,
  label,
  error,
  hint,
  className = '',
  ...input
}: SearchInputProps) {
  const id = 'search-' + name
  const errorId = error && 'error-' + name
  const hintId = hint && id + '-hint'

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        {...input}
        className={`control ${className}`}
        id={id}
        name={name}
        aria-invalid={Boolean(error)}
        aria-describedby={[errorId, hintId].filter(Boolean).join(' ') || undefined}
      />
      {hint && (
        <span className="sr-only" id={hintId}>
          {hint}
        </span>
      )}
      {error && (
        <p className="field-error" id={errorId}>
          {error}
        </p>
      )}
    </div>
  )
}
