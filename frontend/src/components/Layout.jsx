import React, { useState, useEffect } from 'react'
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { useThemeStore } from '../stores/themeStore'

function Layout() {
  const { user, logout } = useAuthStore()
  const { theme, toggleTheme, initTheme } = useThemeStore()
  const location = useLocation()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  useEffect(() => { initTheme() }, [])

  const handleLogout = () => {
    logout()
    navigate('/auth')
  }

  const handleNavClick = () => setMobileMenuOpen(false)

  const roleLabels = { student: 'Слушатель', teacher: 'Преподаватель', methodist: 'Методист', admin: 'Администратор', auditor: 'Аудитор' }

  const menuItems = [
    { path: '/catalog', label: 'Каталог', roles: ['student', 'teacher', 'methodist', 'admin'] },
    { path: '/upload', label: 'Загрузить', roles: ['teacher', 'methodist', 'admin'] },
    { path: '/moderation', label: 'На проверке', roles: ['methodist', 'admin'] },
    { path: '/groups', label: 'Группы', roles: ['teacher', 'methodist', 'admin'] },
    { path: '/grant-access', label: 'Выдать доступ', roles: ['teacher', 'methodist', 'admin'] },
    { path: '/access-requests', label: 'Запросы доступа', roles: ['methodist', 'admin', 'teacher'] },
    { path: '/admin', label: 'Администрирование', roles: ['admin'] },
  ]

  const visibleMenu = menuItems.filter(item =>
    item.roles.includes(user?.role)
  )

  return (
    <div className="app-layout">
      <aside className={`sidebar ${mobileMenuOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-header">
          <h2 style={{ fontSize: 'var(--font-base)', marginBottom: '4px' }}>📚 Библиотека ДПО</h2>
          <div style={{ fontSize: 'var(--font-xs)', opacity: 0.8 }}>
            {roleLabels[user?.role] || user?.role} • {user?.department}
          </div>
        </div>

        <nav className="sidebar-nav">
          {visibleMenu.map(item => (
            <Link
              key={item.path}
              to={item.path}
              className={location.pathname.startsWith(item.path) ? 'active' : ''}
              onClick={handleNavClick}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>

      {mobileMenuOpen && <div className="mobile-overlay" onClick={() => setMobileMenuOpen(false)} />}

      <main className="main-content">
        <header className="topbar">
          <button className="hamburger-btn" onClick={() => setMobileMenuOpen(!mobileMenuOpen)}>
            ☰
          </button>
          <div>
            <span style={{ fontWeight: 500 }}>{user?.full_name || user?.username}</span>
            <span style={{ marginLeft: '12px', fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Уровень допуска: {user?.clearance_level}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <button
              className="btn btn-secondary btn-sm"
              onClick={toggleTheme}
              title={theme === 'light' ? 'Тёмная тема' : 'Светлая тема'}
            >
              {theme === 'light' ? '🌙' : '☀️'}
            </button>
            <button className="btn btn-secondary" onClick={handleLogout}>
              Выход
            </button>
          </div>
        </header>

        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  )
}

export default Layout
