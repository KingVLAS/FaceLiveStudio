import { NavLink, Outlet } from 'react-router-dom'

const NAV_ITEMS = [
  { to: '/', label: 'Inicio', icon: '⌂' },
  { to: '/live-camera', label: 'Cámara en Vivo', icon: '◉' },
  { to: '/golden-test', label: 'Prueba de Oro', icon: '✦' },
]

export default function Layout() {
  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: '#0a0a0a', color: '#e4e4e7' }}>
      {/* Sidebar */}
      <aside style={{
        width: '220px',
        flexShrink: 0,
        background: '#111',
        borderRight: '1px solid #1f1f1f',
        display: 'flex',
        flexDirection: 'column',
        padding: '1.25rem 0',
      }}>
        <div style={{ padding: '0 1.25rem 1.25rem', borderBottom: '1px solid #1f1f1f' }}>
          <div style={{ fontWeight: 700, fontSize: '0.95rem', color: '#a78bfa', letterSpacing: '0.03em' }}>
            FaceLive Studio
          </div>
          <div style={{ fontSize: '0.7rem', color: '#555', marginTop: '2px' }}>Local mode</div>
        </div>

        <nav style={{ marginTop: '0.75rem', flex: 1 }}>
          {NAV_ITEMS.map(({ to, label, icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '0.6rem',
                padding: '0.6rem 1.25rem',
                color: isActive ? '#c4b5fd' : '#777',
                background: isActive ? '#1a1a2e' : 'transparent',
                borderLeft: isActive ? '2px solid #8b5cf6' : '2px solid transparent',
                textDecoration: 'none',
                fontSize: '0.9rem',
                transition: 'color 0.15s',
              })}
            >
              <span style={{ fontSize: '1rem' }}>{icon}</span>
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Main content */}
      <main style={{ flex: 1, overflowY: 'auto' }}>
        <Outlet />
      </main>
    </div>
  )
}
