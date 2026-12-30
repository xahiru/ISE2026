// ERBS Admin Dashboard - Header Component
import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { LogOut, User, Bell, ChevronDown } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { ConfirmModal } from '../ui/Modal';

export const Header = () => {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const pageTitles: Record<string, string> = {
    '/': 'Overview',
    '/bicycles': 'Bicycles',
    '/stations': 'Stations',
    '/rentals': 'Rentals',
    '/customers': 'Customers',
    '/payments': 'Payments',
    '/reports': 'Reports',
    '/settings': 'Settings',
  };

  const handleLogout = async () => {
    setShowLogoutConfirm(false);
    await logout();
  };

  return (
    <header className="sticky top-0 z-[var(--z-sticky)] bg-white/90 backdrop-blur-md border-b border-[var(--color-border)]">
      <div className="flex items-center justify-between h-16 px-4 sm:px-6 lg:px-8">
        <div className="flex-1">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-[var(--color-primary-pink-light)] flex items-center justify-center lg:hidden">
              <User className="w-4 h-4 text-[var(--color-primary-pink)]" />
            </div>
            <div>
              <p className="hidden lg:block text-xs font-medium uppercase tracking-wider text-[var(--color-tertiary-text)]">
                ERBS / Operations
              </p>
              <span className="font-semibold text-sm text-[var(--color-primary-text)] lg:text-base">
                <span className="lg:hidden">ERBS Admin</span>
                <span className="hidden lg:inline">{pageTitles[pathname] || 'Admin'}</span>
              </span>
            </div>
          </Link>
        </div>

        {/* Right Section */}
        <div className="flex items-center gap-4">
          {/* Notifications */}
          <button           className="relative p-2.5 rounded-xl text-[var(--color-secondary-text)] hover:text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)] transition-colors" aria-label="Notifications">
            <Bell className="w-5 h-5" />
            <span className="absolute top-1 right-1 w-2 h-2 bg-[var(--color-coral-red)] rounded-full" />
          </button>

          {/* User Menu */}
          <div className="relative">
            <button
              onClick={() => setShowUserMenu(!showUserMenu)}
              className="flex items-center gap-3 p-1.5 rounded-xl hover:bg-[var(--color-card-bg)] transition-colors"
              aria-expanded={showUserMenu}
              aria-haspopup="true"
            >
              <div className="w-9 h-9 rounded-full bg-[var(--color-primary-pink-light)] flex items-center justify-center ring-1 ring-inset ring-[var(--color-primary-pink)]/10">
                <User className="w-4 h-4 text-[var(--color-primary-pink)]" />
              </div>
              <div className="hidden sm:block text-left">
                <p className="text-sm font-medium text-[var(--color-primary-text)]">{user?.name || 'Admin'}</p>
                <p className="text-xs text-[var(--color-secondary-text)]">{user?.email || 'admin@erbs.com'}</p>
              </div>
              <ChevronDown className="w-4 h-4 text-[var(--color-tertiary-text)]" />
            </button>

            {showUserMenu && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setShowUserMenu(false)} />
                <div className="absolute right-0 mt-2 w-56 bg-[var(--color-white)] border border-[var(--color-border)] rounded-lg shadow-lg py-1 z-50 animate-fade-in">
                  <Link
                    to="/settings"
                    className="flex items-center gap-3 px-4 py-2 text-sm text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)]"
                    onClick={() => setShowUserMenu(false)}
                  >
                    <User className="w-4 h-4" />
                    Profile
                  </Link>
                  <hr className="my-1 border-[var(--color-border)]" />
                  <button
                    onClick={() => setShowLogoutConfirm(true)}
                    className="flex items-center gap-3 w-full px-4 py-2 text-sm text-[var(--color-coral-red)] hover:bg-[var(--color-error-light)]"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign Out
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Logout Confirmation Modal */}
      <ConfirmModal
        isOpen={showLogoutConfirm}
        onClose={() => setShowLogoutConfirm(false)}
        title="Sign Out"
        message="Are you sure you want to sign out?"
        confirmText="Sign Out"
        cancelText="Cancel"
        variant="danger"
        onConfirm={handleLogout}
      />
    </header>
  );
};