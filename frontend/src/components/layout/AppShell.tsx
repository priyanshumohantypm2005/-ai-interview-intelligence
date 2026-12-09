import React, { useState } from 'react'
import { NavRouteId } from '../../types/ui'
import { MobileBottomNavigation, MobileDrawer } from './MobileBottomNavigation'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'

interface AppShellProps {
  currentRoute: NavRouteId
  onNavigate: (route: NavRouteId) => void
  children: React.ReactNode
}

export const AppShell: React.FC<AppShellProps> = ({
  currentRoute,
  onNavigate,
  children,
}) => {
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false)
  const [isMobileDrawerOpen, setIsMobileDrawerOpen] = useState(false)

  return (
    <div className="app-shell">
      {/* Desktop / Tablet Sidebar */}
      <Sidebar
        currentRoute={currentRoute}
        onNavigate={onNavigate}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
      />

      {/* Mobile Slide-out Drawer */}
      <MobileDrawer
        isOpen={isMobileDrawerOpen}
        onClose={() => setIsMobileDrawerOpen(false)}
        currentRoute={currentRoute}
        onNavigate={onNavigate}
      />

      {/* Main Content Area */}
      <div className={`app-shell-main ${isSidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
        <Topbar
          onOpenMobileDrawer={() => setIsMobileDrawerOpen(true)}
          onNavigate={onNavigate}
        />
        {children}
      </div>

      {/* Mobile Bottom Navigation */}
      <MobileBottomNavigation
        currentRoute={currentRoute}
        onNavigate={onNavigate}
        onOpenMore={() => setIsMobileDrawerOpen(true)}
      />
    </div>
  )
}
