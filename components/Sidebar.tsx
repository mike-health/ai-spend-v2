'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { signOut, useSession } from 'next-auth/react'

const NAV = [
  { href: '/',               label: 'Overview' },
  { href: '/subscriptions',  label: 'Subscriptions' },
  { href: '/api-usage',      label: 'API Usage' },
  { href: '/settings',       label: 'Settings', adminOnly: true },
]

export function Sidebar() {
  const pathname = usePathname()
  const { data: session } = useSession()

  return (
    <nav className="sidebar">
      <div className="sidebar-logo">
        <div className="sidebar-logo-mark">AI Spend</div>
        <div className="sidebar-logo-sub">Mission Control</div>
      </div>

      {NAV.map(item => {
        if (item.adminOnly && session?.role !== 'admin') return null
        const active = pathname === item.href
        return (
          <Link key={item.href} href={item.href} className={`nav-item${active ? ' active' : ''}`}>
            <span className="nav-dot" />
            {item.label}
          </Link>
        )
      })}

      <div className="sidebar-bottom">
        <div className="sidebar-user">{session?.user?.email}</div>
        <button
          className="btn"
          style={{ marginTop: 10, width: '100%', fontSize: 9 }}
          onClick={() => signOut({ callbackUrl: '/login' })}
        >
          Sign Out
        </button>
      </div>
    </nav>
  )
}
