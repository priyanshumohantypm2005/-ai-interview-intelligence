import React, { forwardRef, useId } from 'react'

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
  helperText?: string
  leftIcon?: React.ReactNode
  rightIcon?: React.ReactNode
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, helperText, leftIcon, rightIcon, id, className = '', ...props }, ref) => {
    const autoId = useId()
    const inputId = id || (label ? label.toLowerCase().replace(/[^a-z0-9_-]/gi, '-') : `input-${autoId}`)
    const errorId = `${inputId}-error`
    const helperId = `${inputId}-helper`

    return (
      <div className="form-control">
        {label && (
          <label htmlFor={inputId} className="form-label">
            {label}
            {props.required && <span style={{ color: 'var(--danger-text)', marginLeft: '4px' }}>*</span>}
          </label>
        )}
        <div className="input-wrapper">
          {leftIcon && <span className="input-icon-left">{leftIcon}</span>}
          <input
            id={inputId}
            ref={ref}
            className={`input-field ${leftIcon ? 'input-with-icon-left' : ''} ${
              error ? 'input-error' : ''
            } ${className}`}
            aria-invalid={Boolean(error)}
            aria-describedby={error ? errorId : helperText ? helperId : undefined}
            {...props}
          />
          {rightIcon && <span className="input-icon-right">{rightIcon}</span>}
        </div>
        {error && (
          <span id={errorId} role="alert" style={{ fontSize: '0.78rem', color: 'var(--danger-text)', marginTop: '2px' }}>
            {error}
          </span>
        )}
        {!error && helperText && (
          <span id={helperId} style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>
            {helperText}
          </span>
        )}
      </div>
    )
  }
)

Input.displayName = 'Input'

export interface SearchInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  onClear?: () => void
  shortcutKey?: string
}

export const SearchInput: React.FC<SearchInputProps> = ({
  value,
  onChange,
  onClear: _onClear,
  shortcutKey = '⌘K',
  placeholder = 'Search questions, roadmaps, skills...',
  className = '',
  id,
  'aria-label': ariaLabel,
  ...props
}) => {
  const autoId = useId()
  const searchId = id || `search-${autoId}`

  return (
    <div className="input-wrapper" style={{ width: '100%' }}>
      <span className="input-icon-left" style={{ display: 'flex', alignItems: 'center' }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
      </span>
      <input
        id={searchId}
        type="search"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        aria-label={ariaLabel || placeholder}
        className={`input-field input-with-icon-left ${className}`}
        style={{ paddingRight: shortcutKey ? '3.5rem' : '1rem' }}
        {...props}
      />
      {shortcutKey && (
        <span
          aria-hidden="true"
          style={{
            position: 'absolute',
            right: '0.75rem',
            padding: '2px 6px',
            borderRadius: '4px',
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-default)',
            fontSize: '0.72rem',
            color: 'var(--text-muted)',
            fontWeight: 600,
            pointerEvents: 'none',
          }}
        >
          {shortcutKey}
        </span>
      )}
    </div>
  )
}
