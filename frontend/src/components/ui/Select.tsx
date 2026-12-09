import React, { forwardRef, useId } from 'react'

export interface SelectOption {
  value: string
  label: string
  disabled?: boolean
}

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string
  options: SelectOption[]
  error?: string
  helperText?: string
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, options, error, helperText, id, className = '', ...props }, ref) => {
    const autoId = useId()
    const selectId = id || (label ? label.toLowerCase().replace(/[^a-z0-9_-]/gi, '-') : `select-${autoId}`)
    const errorId = `${selectId}-error`
    const helperId = `${selectId}-helper`

    return (
      <div className="form-control">
        {label && (
          <label htmlFor={selectId} className="form-label">
            {label}
            {props.required && <span style={{ color: 'var(--danger-text)', marginLeft: '4px' }}>*</span>}
          </label>
        )}
        <div className="input-wrapper">
          <select
            id={selectId}
            ref={ref}
            className={`input-field ${error ? 'input-error' : ''} ${className}`}
            aria-invalid={Boolean(error)}
            aria-describedby={error ? errorId : helperText ? helperId : undefined}
            style={{
              appearance: 'none',
              backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2394a3b8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E")`,
              backgroundRepeat: 'no-repeat',
              backgroundPosition: 'right 0.75rem center',
              paddingRight: '2.5rem',
            }}
            {...props}
          >
            {options.map((opt) => (
              <option key={opt.value} value={opt.value} disabled={opt.disabled}>
                {opt.label}
              </option>
            ))}
          </select>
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

Select.displayName = 'Select'

export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string
  error?: string
  helperText?: string
  showCount?: boolean
  maxLength?: number
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, helperText, showCount, maxLength, id, value, className = '', ...props }, ref) => {
    const autoId = useId()
    const textareaId = id || (label ? label.toLowerCase().replace(/[^a-z0-9_-]/gi, '-') : `textarea-${autoId}`)
    const errorId = `${textareaId}-error`
    const helperId = `${textareaId}-helper`
    const currentLength = typeof value === 'string' ? value.length : 0

    return (
      <div className="form-control">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          {label && (
            <label htmlFor={textareaId} className="form-label">
              {label}
              {props.required && <span style={{ color: 'var(--danger-text)', marginLeft: '4px' }}>*</span>}
            </label>
          )}
          {showCount && maxLength && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }} aria-live="polite">
              {currentLength}/{maxLength}
            </span>
          )}
        </div>
        <textarea
          id={textareaId}
          ref={ref}
          value={value}
          maxLength={maxLength}
          className={`input-field ${error ? 'input-error' : ''} ${className}`}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : helperText ? helperId : undefined}
          style={{
            height: 'auto',
            minHeight: '90px',
            padding: '0.75rem 1rem',
            resize: 'vertical',
          }}
          {...props}
        />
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

Textarea.displayName = 'Textarea'

export interface ToggleProps {
  checked: boolean
  onChange: (checked: boolean) => void
  label?: string
  description?: string
  disabled?: boolean
  id?: string
}

export const Toggle: React.FC<ToggleProps> = ({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  id,
}) => {
  const autoId = useId()
  const toggleId = id || `toggle-${autoId}`

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault()
      if (!disabled) {
        onChange(!checked)
      }
    }
  }

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.6 : 1,
        userSelect: 'none',
        gap: '1rem',
        minHeight: '44px',
      }}
      onClick={() => !disabled && onChange(!checked)}
    >
      {(label || description) && (
        <label
          htmlFor={toggleId}
          style={{ display: 'flex', flexDirection: 'column', cursor: disabled ? 'not-allowed' : 'pointer', flex: 1 }}
        >
          {label && (
            <span style={{ fontSize: '0.9rem', fontWeight: 500, color: 'var(--text-primary)' }}>
              {label}
            </span>
          )}
          {description && (
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>
              {description}
            </span>
          )}
        </label>
      )}
      <button
        type="button"
        id={toggleId}
        role="switch"
        aria-checked={checked}
        aria-label={label || 'Toggle switch'}
        disabled={disabled}
        onKeyDown={handleKeyDown}
        onClick={(e) => {
          e.stopPropagation()
          if (!disabled) onChange(!checked)
        }}
        style={{
          width: '44px',
          height: '24px',
          borderRadius: '9999px',
          backgroundColor: checked ? 'var(--primary)' : 'var(--bg-surface-elevated)',
          border: `1px solid ${checked ? 'var(--primary)' : 'var(--border-default)'}`,
          position: 'relative',
          transition: 'all var(--transition-fast)',
          flexShrink: 0,
          padding: 0,
          cursor: disabled ? 'not-allowed' : 'pointer',
        }}
      >
        <span
          style={{
            width: '18px',
            height: '18px',
            borderRadius: '50%',
            backgroundColor: '#ffffff',
            position: 'absolute',
            top: '2px',
            left: checked ? '22px' : '2px',
            transition: 'left var(--transition-fast)',
            boxShadow: '0 1px 3px rgba(0, 0, 0, 0.3)',
            display: 'block',
          }}
        />
      </button>
    </div>
  )
}
