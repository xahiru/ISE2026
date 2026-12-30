// ERBS Admin Dashboard - Sidebar Component
import { useState } from 'react';
import { Link, useLocation, NavLink } from 'react-router-dom';
import { clsx } from 'clsx';
import {
  LayoutDashboard,
  Bike,
  MapPin,
  Calendar,
  Users,
  CreditCard,
  BarChart3,
  Settings,
  ChevronLeft,
  ChevronRight,
  Menu,
  X,
} from 'lucide-react';

interface NavItem {
  label: string;
  href: string;
  icon: React.ReactNode;
  badge?: string | number;
}

const navItems: NavItem[] = [
  { label: 'Overview', href: '/', icon: <LayoutDashboard className="w-5 h-5" /> },
  { label: 'Bicycles', href: '/bicycles', icon: <Bike className="w-5 h-5" /> },
  { label: 'Stations', href: '/stations', icon: <MapPin className="w-5 h-5" /> },
  { label: 'Rentals', href: '/rentals', icon: <Calendar className="w-5 h-5" /> },
  { label: 'Customers', href: '/customers', icon: <Users className="w-5 h-5" /> },
  { label: 'Payments', href: '/payments', icon: <CreditCard className="w-5 h-5" /> },
  { label: 'Reports', href: '/reports', icon: <BarChart3 className="w-5 h-5" /> },
  { label: 'Settings', href: '/settings', icon: <Settings className="w-5 h-5" /> },
];

export const Sidebar = () => {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const location = useLocation();

  const toggleCollapse = () => setIsCollapsed(!isCollapsed);
  const closeMobile = () => setIsMobileOpen(false);

  return (
    <>
      {/* Mobile Overlay */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-[var(--z-sticky)] lg:hidden"
          onClick={closeMobile}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:static inset-y-0 left-0 z-[var(--z-sticky)] bg-slate-950 text-white border-r border-slate-800 transition-all duration-300 ease flex flex-col',
          isCollapsed ? 'w-16' : 'w-64',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Main navigation"
      >
        {/* Logo & Toggle */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-slate-800">
          {!isCollapsed && (
            <Link to="/" className="flex items-center gap-2" aria-label="ERBS Admin Dashboard">
              <div className="w-8 h-8 rounded-xl bg-[var(--color-primary-pink)] flex items-center justify-center shadow-md shadow-pink-950/20">
                <Bike className="w-5 h-5 text-white" />
              </div>
              <span className="font-semibold text-base tracking-tight text-white">ERBS Admin</span>
            </Link>
          )}
          <button
            onClick={toggleCollapse}
            className={clsx(
              'p-1.5 rounded-md text-slate-400 hover:text-white hover:bg-white/10 transition-colors',
              isCollapsed && 'lg:hidden'
            )}
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!isCollapsed}
          >
            {isCollapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" role="navigation" aria-label="Main">
          {navItems.map((item) => {
            const isActive = location.pathname === item.href || location.pathname.startsWith(item.href + '/');
            return (
              <NavLink
                key={item.href}
                to={item.href}
                onClick={closeMobile}
                className={clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors',
                  isActive
                    ? 'bg-white/10 text-white ring-1 ring-inset ring-white/10'
                    : 'text-slate-400 hover:text-white hover:bg-white/5',
                  isCollapsed && 'justify-center'
                )}
                aria-current={isActive ? 'page' : undefined}
                title={isCollapsed ? item.label : undefined}
              >
                <span className="flex-shrink-0">{item.icon}</span>
                {!isCollapsed && <span className="font-medium text-sm truncate">{item.label}</span>}
                {item.badge && !isCollapsed && (
                  <span className="ml-auto px-2 py-0.5 text-xs font-medium bg-[var(--color-primary-pink-light)] text-[var(--color-primary-pink)] rounded-full">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* Footer */}
        <div className="p-3 border-t border-slate-800">
          {!isCollapsed && (
            <div className="text-xs text-slate-500 text-center">
              ERBS Admin Dashboard v1.0.0
            </div>
          )}
        </div>
      </aside>

      {/* Mobile Menu Button */}
      <button
        className="lg:hidden fixed bottom-6 right-6 z-[var(--z-dropdown)] p-3 rounded-full bg-[var(--color-primary-pink)] text-white shadow-lg"
        onClick={() => setIsMobileOpen(true)}
        aria-label="Open menu"
      >
        {isMobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
      </button>
    </>
  );
};