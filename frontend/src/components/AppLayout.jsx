export default function AppLayout({ children, pathname }) {
  const links = [
    ['/events', 'Events'],
    ['/bookings', 'My bookings'],
    ['/admin/events', 'Manage events'],
    ['/login', 'Sign in'],
  ]

  return (
    <>
      <header className="border-b border-slate-200">
        <nav
          aria-label="Main navigation"
          className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-3 px-6 py-4"
        >
          <a className="font-semibold" href="/">Event Ticket Booking</a>
          {links.map(([href, label]) => (
            <a
              key={href}
              className="text-sm text-slate-600 hover:text-slate-950 aria-[current=page]:font-semibold"
              href={href}
              aria-current={pathname === href ? 'page' : undefined}
            >
              {label}
            </a>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-12">{children}</main>
    </>
  )
}
