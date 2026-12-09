import React from 'react'
import { User } from '../types/auth'

interface UserProfileCardProps {
  user: User
  onLogout: () => void
}

export const UserProfileCard: React.FC<UserProfileCardProps> = ({
  user,
  onLogout,
}) => {
  return (
    <div className="auth-card profile-card">
      <div className="profile-header">
        <div className="profile-avatar">
          {user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'}
        </div>
        <div className="profile-identity">
          <h2>{user.full_name || 'Anonymous User'}</h2>
          <p>{user.email}</p>
        </div>
        <span className={`role-badge role-${user.role}`}>
          {user.role.toUpperCase()}
        </span>
      </div>

      <div className="profile-details-grid">
        <div className="profile-field">
          <span className="field-label">User ID (UUID)</span>
          <span className="field-value mono">{user.id}</span>
        </div>
        <div className="profile-field">
          <span className="field-label">Account Status</span>
          <span
            className={`field-value status-indicator ${
              user.is_active ? 'active' : 'inactive'
            }`}
          >
            {user.is_active ? 'Active' : 'Inactive'}
          </span>
        </div>
        <div className="profile-field">
          <span className="field-label">Email Verified</span>
          <span className="field-value">
            {user.is_verified ? 'Verified' : 'Pending Verification'}
          </span>
        </div>
        <div className="profile-field">
          <span className="field-label">Member Since</span>
          <span className="field-value">
            {new Date(user.created_at).toLocaleDateString()}
          </span>
        </div>
        <div className="profile-field">
          <span className="field-label">Last Login</span>
          <span className="field-value">
            {user.last_login_at
              ? new Date(user.last_login_at).toLocaleString()
              : 'First Session'}
          </span>
        </div>
      </div>

      <div className="profile-actions">
        <button
          type="button"
          className="btn-danger"
          onClick={onLogout}
        >
          Sign Out
        </button>
      </div>
    </div>
  )
}
