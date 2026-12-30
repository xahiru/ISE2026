// ERBS Admin Dashboard - Main App Component
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './hooks/useAuth';
import { ToastProvider } from './components/ui/Toast';
import { ProtectedRoute, PublicRoute } from './routes/ProtectedRoute';
import { Layout, AuthLayout } from './components/layout/Layout';
import { Login } from './pages/Login';
import { Overview } from './pages/Overview';
import { Bicycles } from './pages/Bicycles';
import { Stations } from './pages/Stations';
import { Rentals } from './pages/Rentals';
import { Customers } from './pages/Customers';
import { Payments } from './pages/Payments';
import { Reports } from './pages/Reports';
import { Settings } from './pages/Settings';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <Routes>
            {/* Public Routes */}
            <Route element={<PublicRoute><AuthLayout><Login /></AuthLayout></PublicRoute>}>
              <Route path="/login" element={<Login />} />
            </Route>

            {/* Protected Routes */}
            <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
              <Route path="/" element={<Overview />} />
              <Route path="/bicycles" element={<Bicycles />} />
              <Route path="/stations" element={<Stations />} />
              <Route path="/rentals" element={<Rentals />} />
              <Route path="/customers" element={<Customers />} />
              <Route path="/payments" element={<Payments />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/settings" element={<Settings />} />
            </Route>

            {/* Redirect root to login if not authenticated, or to dashboard if authenticated */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;