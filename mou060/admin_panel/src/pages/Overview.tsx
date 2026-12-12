// ERBS Admin Dashboard - Overview Page
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Bike,
  MapPin,
  Calendar,
  Users,
  CreditCard,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  AlertCircle,
} from 'lucide-react';
import { clsx } from 'clsx';
import { dashboardService } from '../services/dashboard';
import { Card, CardHeader, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Spinner } from '../components/ui/Spinner';
import { formatNumber, formatCurrency } from '../utils/format';
import type { DashboardStats } from '../types/api';

interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  trend?: { value: number; label: string };
  href?: string;
  color: 'pink' | 'purple' | 'blue' | 'green' | 'orange' | 'red';
  loading?: boolean;
}

const StatCard = ({
  title,
  value,
  icon,
  trend,
  href,
  color,
  loading = false,
}: StatCardProps) => {
  const iconBgStyles = {
    pink: 'bg-[var(--color-primary-pink-light)] text-[var(--color-primary-pink)]',
    purple: 'bg-[var(--color-primary-purple-light)] text-[var(--color-primary-purple)]',
    blue: 'bg-[var(--color-info-light)] text-[var(--color-info)]',
    green: 'bg-[var(--color-success-light)] text-[var(--color-success)]',
    orange: 'bg-[var(--color-warning-light)] text-[var(--color-warning)]',
    red: 'bg-[var(--color-error-light)] text-[var(--color-error)]',
  };

  const content = (
    <div className={clsx('flex min-h-32 items-start justify-between gap-4 p-5', href && 'cursor-pointer transition-colors hover:bg-[var(--color-page-bg)]')}>
      <div className="min-w-0">
        <p className="text-sm font-medium text-[var(--color-secondary-text)]">{title}</p>
        <p className="mt-2 text-3xl font-semibold tracking-tight text-[var(--color-primary-text)]">
          {loading ? <Spinner size="md" /> : value}
        </p>
        {trend && (
          <div className="mt-2 flex items-center gap-1">
            {trend.value >= 0 ? (
              <TrendingUp className="h-4 w-4 text-[var(--color-success)]" />
            ) : (
              <TrendingDown className="h-4 w-4 text-[var(--color-error)]" />
            )}
            <span
              className={clsx(
                'text-sm font-medium',
                trend.value >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-error)]'
              )}
            >
              {trend.value >= 0 ? '+' : ''}{trend.value}% {trend.label}
            </span>
          </div>
        )}
      </div>
      <div className={clsx('flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl', iconBgStyles[color])}>
        {icon}
      </div>
    </div>
  );

  if (href) {
    return <Link to={href} className="block">{content}</Link>;
  }

  return <div>{content}</div>;
};

export const Overview = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchStats = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await dashboardService.getStats();
      if (response.success && response.data) {
        setStats(response.data.stats);
      } else {
        setError(response.message || 'Failed to load dashboard stats');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard stats');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Overview</h1>
            <p className="text-[var(--color-secondary-text)]">Dashboard overview and key metrics</p>
          </div>
          <Button variant="outline" size="sm" isLoading>
            <RefreshCw className="w-4 h-4" />
          </Button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Card key={i} variant="hover">
              <div className="p-6 animate-pulse">
                <div className="h-4 bg-[var(--color-border-light)] rounded w-1/4 mb-2" />
                <div className="h-8 bg-[var(--color-border-light)] rounded w-1/2" />
              </div>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-[var(--color-error)] mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-[var(--color-primary-text)] mb-2">Failed to load dashboard</h2>
        <p className="text-[var(--color-secondary-text)] mb-4">{error}</p>
        <Button onClick={fetchStats}>Retry</Button>
      </div>
    );
  }

  const statsData = stats!;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Overview</h1>
          <p className="text-[var(--color-secondary-text)]">Dashboard overview and key metrics</p>
        </div>
        <Button variant="outline" size="sm" onClick={fetchStats}>
          <RefreshCw className="w-4 h-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-3 2xl:grid-cols-6">
        <Card variant="hover" padding="none">
          <StatCard
            title="Total Bicycles"
            value={formatNumber(statsData.bicycles.total)}
            icon={<Bike className="w-6 h-6" />}
            href="/bicycles"
            color="pink"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Available"
            value={formatNumber(statsData.bicycles.available)}
            icon={<Bike className="w-6 h-6" />}
            href="/bicycles?status=AVAILABLE"
            color="green"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Rented"
            value={formatNumber(statsData.bicycles.rented)}
            icon={<Bike className="w-6 h-6" />}
            href="/bicycles?status=RENTED"
            color="blue"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Maintenance"
            value={formatNumber(statsData.bicycles.maintenance)}
            icon={<Bike className="w-6 h-6" />}
            href="/bicycles?status=MAINTENANCE"
            color="orange"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Retired"
            value={formatNumber(statsData.bicycles.retired)}
            icon={<Bike className="w-6 h-6" />}
            href="/bicycles?status=RETIRED"
            color="red"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Total Stations"
            value={formatNumber(statsData.stations.total)}
            icon={<MapPin className="w-6 h-6" />}
            href="/stations"
            color="purple"
          />
        </Card>
      </div>

      {/* Second Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card variant="hover" padding="none">
          <StatCard
            title="Active Rentals"
            value={formatNumber(statsData.rentals.active)}
            icon={<Calendar className="w-6 h-6" />}
            href="/rentals?status=ACTIVE"
            color="blue"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Total Rentals"
            value={formatNumber(statsData.rentals.total)}
            icon={<Calendar className="w-6 h-6" />}
            href="/rentals"
            color="purple"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Total Customers"
            value={formatNumber(statsData.users.customers)}
            icon={<Users className="w-6 h-6" />}
            href="/customers"
            color="green"
          />
        </Card>
        <Card variant="hover" padding="none">
          <StatCard
            title="Total Revenue"
            value={formatCurrency(statsData.payments.paidAmount)}
            icon={<CreditCard className="w-6 h-6" />}
            href="/payments"
            color="pink"
          />
        </Card>
      </div>

      {/* Quick Stats Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card>
          <CardHeader title="Bicycle Status Distribution" />
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="available" dot>Available</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.bicycles.available)} ({statsData.bicycles.total > 0 ? Math.round((statsData.bicycles.available / statsData.bicycles.total) * 100) : 0}%)
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="rented" dot>Rented</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.bicycles.rented)} ({statsData.bicycles.total > 0 ? Math.round((statsData.bicycles.rented / statsData.bicycles.total) * 100) : 0}%)
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="maintenance" dot>Maintenance</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.bicycles.maintenance)} ({statsData.bicycles.total > 0 ? Math.round((statsData.bicycles.maintenance / statsData.bicycles.total) * 100) : 0}%)
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="retired" dot>Retired</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.bicycles.retired)} ({statsData.bicycles.total > 0 ? Math.round((statsData.bicycles.retired / statsData.bicycles.total) * 100) : 0}%)
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Rental Status" />
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="active" dot>Active</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.rentals.active)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="completed" dot>Completed</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.rentals.completed)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="cancelled" dot>Cancelled</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.rentals.cancelled)}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Payment Status" />
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="paid" dot>Paid</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.payments.paid)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="pending" dot>Pending</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.payments.pending)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Badge variant="failed" dot>Failed</Badge>
                </div>
                <span className="font-semibold text-[var(--color-primary-text)]">
                  {formatNumber(statsData.payments.failed)}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}