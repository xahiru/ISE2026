// ERBS Admin Dashboard - Reports Page
import { useState, useEffect } from 'react';
import {
  Download,
  BarChart3,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  DollarSign,
} from 'lucide-react';
import { toast } from 'react-hot-toast';
import { dashboardService } from '../services/dashboard';
import { Card, CardHeader, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Select } from '../components/ui/Select';
import { formatNumber, formatCurrency, formatPercentage } from '../utils/format';
import type { DashboardStats } from '../types/api';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

export const Reports = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d'>('30d');

  const fetchStats = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await dashboardService.getStats();
      if (response.success && response.data) {
        setStats(response.data.stats);
      } else {
        setError(response.message || 'Failed to load report data');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load report data');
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
            <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Reports</h1>
            <p className="text-[var(--color-secondary-text)]">Analytics and business insights</p>
          </div>
          <Button variant="outline" size="sm" isLoading>
            <RefreshCw className="w-4 h-4" />
          </Button>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {[1, 2].map((i) => (
            <Card key={i}>
              <CardHeader title="Loading..." />
              <CardContent>
                <div className="h-64 animate-pulse bg-[var(--color-border-light)] rounded-lg" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-[var(--color-primary-text)] mb-2">Failed to load reports</h2>
        <p className="text-[var(--color-secondary-text)] mb-4">{error}</p>
        <Button onClick={fetchStats}>Retry</Button>
      </div>
    );
  }

  const statsData = stats!;

  // Chart data from stats
  const bicycleStatusData = [
    { name: 'Available', value: statsData.bicycles.available, color: '#10B981' },
    { name: 'Rented', value: statsData.bicycles.rented, color: '#3B82F6' },
    { name: 'Maintenance', value: statsData.bicycles.maintenance, color: '#F59E0B' },
    { name: 'Retired', value: statsData.bicycles.retired, color: '#9CA3AF' },
  ].filter((d) => d.value > 0);

  const rentalStatusData = [
    { name: 'Active', value: statsData.rentals.active, color: '#3B82F6' },
    { name: 'Completed', value: statsData.rentals.completed, color: '#10B981' },
    { name: 'Cancelled', value: statsData.rentals.cancelled, color: '#EF4444' },
  ].filter((d) => d.value > 0);

  const paymentStatusData = [
    { name: 'Paid', value: statsData.payments.paid, color: '#10B981' },
    { name: 'Pending', value: statsData.payments.pending, color: '#F59E0B' },
    { name: 'Failed', value: statsData.payments.failed, color: '#EF4444' },
  ].filter((d) => d.value > 0);

  const userRoleData = [
    { name: 'Customers', value: statsData.users.customers, color: '#E84478' },
    { name: 'Admins', value: statsData.users.admins, color: '#5252F4' },
  ].filter((d) => d.value > 0);

  // Mock time series data for demonstration (since API doesn't provide historical data)
  const mockRevenueData = Array.from({ length: 7 }, (_, i) => ({
    date: new Date(Date.now() - (6 - i) * 24 * 60 * 60 * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    revenue: Math.floor(Math.random() * 500) + 100,
  }));

  const mockRentalData = Array.from({ length: 7 }, (_, i) => ({
    date: new Date(Date.now() - (6 - i) * 24 * 60 * 60 * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    rentals: Math.floor(Math.random() * 20) + 5,
  }));

  const handleExportCsv = () => {
    if (!statsData) return;
    const csv = [
      ['Metric', 'Value'],
      ['Total Users', statsData.users.total],
      ['Customers', statsData.users.customers],
      ['Admins', statsData.users.admins],
      ['Total Stations', statsData.stations.total],
      ['Total Bicycles', statsData.bicycles.total],
      ['Available Bicycles', statsData.bicycles.available],
      ['Rented Bicycles', statsData.bicycles.rented],
      ['Maintenance Bicycles', statsData.bicycles.maintenance],
      ['Retired Bicycles', statsData.bicycles.retired],
      ['Total Rentals', statsData.rentals.total],
      ['Active Rentals', statsData.rentals.active],
      ['Completed Rentals', statsData.rentals.completed],
      ['Cancelled Rentals', statsData.rentals.cancelled],
      ['Total Payments', statsData.payments.total],
      ['Paid Payments', statsData.payments.paid],
      ['Pending Payments', statsData.payments.pending],
      ['Failed Payments', statsData.payments.failed],
      ['Total Revenue (CNY)', statsData.payments.paidAmount],
    ].map((row) => row.join(',')).join('\n');

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `erbs-report-${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    toast.success('Report exported successfully');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Reports</h1>
          <p className="text-[var(--color-secondary-text)]">Analytics and business insights</p>
        </div>
        <div className="flex items-center gap-3">
          <Select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value as '7d' | '30d' | '90d')}
            options={[
              { value: '7d', label: 'Last 7 days' },
              { value: '30d', label: 'Last 30 days' },
              { value: '90d', label: 'Last 90 days' },
            ]}
            className="w-48"
          />
          <Button variant="outline" onClick={handleExportCsv} leftIcon={<Download className="w-4 h-4" />}>
            Export CSV
          </Button>
          <Button variant="outline" onClick={fetchStats} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-[var(--color-secondary-text)]">Total Revenue</p>
                <p className="text-3xl font-bold text-[var(--color-primary-text)]">{formatCurrency(statsData.payments.paidAmount)}</p>
              </div>
              <div className="p-3 rounded-xl bg-[var(--color-primary-pink-light)] text-[var(--color-primary-pink)]">
                <DollarSign className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-[var(--color-secondary-text)]">Total Rentals</p>
                <p className="text-3xl font-bold text-[var(--color-primary-text)]">{formatNumber(statsData.rentals.total)}</p>
              </div>
              <div className="p-3 rounded-xl bg-[var(--color-primary-purple-light)] text-[var(--color-primary-purple)]">
                <TrendingUp className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-[var(--color-secondary-text)]">Fleet Utilization</p>
                <p className="text-3xl font-bold text-[var(--color-primary-text)]">
                  {statsData.bicycles.total > 0
                    ? formatPercentage((statsData.bicycles.rented / statsData.bicycles.total) * 100)
                    : '0%'}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-[var(--color-success-light)] text-[var(--color-success)]">
                <BarChart3 className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-[var(--color-secondary-text)]">Payment Success Rate</p>
                <p className="text-3xl font-bold text-[var(--color-primary-text)]">
                  {statsData.payments.total > 0
                    ? formatPercentage((statsData.payments.paid / statsData.payments.total) * 100)
                    : '0%'}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-[var(--color-warning-light)] text-[var(--color-warning)]">
                <TrendingDown className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Bicycle Status Distribution */}
        <Card>
          <CardHeader title="Bicycle Status Distribution" />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={bicycleStatusData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${formatPercentage((percent ?? 0) * 100, 0)}`}
                    labelLine={false}
                  >
                    {bicycleStatusData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) => [formatNumber(typeof value === 'number' ? value : undefined), 'Bicycles']}
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 mt-4 justify-center">
              {bicycleStatusData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: entry.color }} />
                  <span className="text-sm text-[var(--color-secondary-text)]">{entry.name} ({formatNumber(entry.value)})</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Rental Status Distribution */}
        <Card>
          <CardHeader title="Rental Status Distribution" />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={rentalStatusData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${formatPercentage((percent ?? 0) * 100, 0)}`}
                    labelLine={false}
                  >
                    {rentalStatusData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) => [formatNumber(typeof value === 'number' ? value : undefined), 'Rentals']}
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 mt-4 justify-center">
              {rentalStatusData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: entry.color }} />
                  <span className="text-sm text-[var(--color-secondary-text)]">{entry.name} ({formatNumber(entry.value)})</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Payment Status Distribution */}
        <Card>
          <CardHeader title="Payment Status Distribution" />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={paymentStatusData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${formatPercentage((percent ?? 0) * 100, 0)}`}
                    labelLine={false}
                  >
                    {paymentStatusData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) => [formatCurrency(typeof value === 'number' ? value : undefined), 'Payments']}
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 mt-4 justify-center">
              {paymentStatusData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: entry.color }} />
                  <span className="text-sm text-[var(--color-secondary-text)]">{entry.name} ({formatNumber(entry.value)})</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* User Role Distribution */}
        <Card>
          <CardHeader title="User Role Distribution" />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={userRoleData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${formatPercentage((percent ?? 0) * 100, 0)}`}
                    labelLine={false}
                  >
                    {userRoleData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) => [formatNumber(typeof value === 'number' ? value : undefined), 'Users']}
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 mt-4 justify-center">
              {userRoleData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: entry.color }} />
                  <span className="text-sm text-[var(--color-secondary-text)]">{entry.name} ({formatNumber(entry.value)})</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Time Series Charts (Mock Data) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader title={`Revenue (${timeRange === '7d' ? 'Last 7 Days' : timeRange === '30d' ? 'Last 30 Days' : 'Last 90 Days'})`} description="Note: Historical data not available from API. Showing sample data." />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={mockRevenueData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                  <XAxis dataKey="date" stroke="var(--color-secondary-text)" tick={{ fill: 'var(--color-secondary-text)', fontSize: 12 }} />
                  <YAxis stroke="var(--color-secondary-text)" tick={{ fill: 'var(--color-secondary-text)', fontSize: 12 }} tickFormatter={(value) => `¥${value}`} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                    formatter={(value) => [formatCurrency(typeof value === 'number' ? value : undefined), 'Revenue']}
                  />
                  <Line
                    type="monotone"
                    dataKey="revenue"
                    stroke="var(--color-primary-pink)"
                    strokeWidth={2}
                    dot={{ fill: 'var(--color-primary-pink)', strokeWidth: 2 }}
                    activeDot={{ r: 6 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title={`Rentals (${timeRange === '7d' ? 'Last 7 Days' : timeRange === '30d' ? 'Last 30 Days' : 'Last 90 Days'})`} description="Note: Historical data not available from API. Showing sample data." />
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={mockRentalData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                  <XAxis dataKey="date" stroke="var(--color-secondary-text)" tick={{ fill: 'var(--color-secondary-text)', fontSize: 12 }} />
                  <YAxis stroke="var(--color-secondary-text)" tick={{ fill: 'var(--color-secondary-text)', fontSize: 12 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--color-white)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      boxShadow: 'var(--shadow-lg)',
                    }}
                    formatter={(value) => [formatNumber(typeof value === 'number' ? value : undefined), 'Rentals']}
                  />
                  <Bar dataKey="rentals" fill="var(--color-primary-purple)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Summary Table */}
      <Card>
        <CardHeader title="Summary Statistics" />
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-[var(--color-secondary-text)] uppercase tracking-wider border-b border-[var(--color-border)]">
                  <th className="pb-3 font-semibold">Category</th>
                  <th className="pb-3 font-semibold text-right">Total</th>
                  <th className="pb-3 font-semibold text-right">Active/Pending</th>
                  <th className="pb-3 font-semibold text-right">Completed/Paid</th>
                  <th className="pb-3 font-semibold text-right">Failed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border-light)]">
                <tr>
                  <td className="py-3 font-medium text-[var(--color-primary-text)]">Users</td>
                  <td className="py-3 text-right">{formatNumber(statsData.users.total)}</td>
                  <td className="py-3 text-right">—</td>
                  <td className="py-3 text-right">{formatNumber(statsData.users.customers)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.users.admins)}</td>
                </tr>
                <tr>
                  <td className="py-3 font-medium text-[var(--color-primary-text)]">Stations</td>
                  <td className="py-3 text-right">{formatNumber(statsData.stations.total)}</td>
                  <td className="py-3 text-right">—</td>
                  <td className="py-3 text-right">—</td>
                  <td className="py-3 text-right">—</td>
                </tr>
                <tr>
                  <td className="py-3 font-medium text-[var(--color-primary-text)]">Bicycles</td>
                  <td className="py-3 text-right">{formatNumber(statsData.bicycles.total)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.bicycles.rented + statsData.bicycles.maintenance)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.bicycles.available)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.bicycles.retired)}</td>
                </tr>
                <tr>
                  <td className="py-3 font-medium text-[var(--color-primary-text)]">Rentals</td>
                  <td className="py-3 text-right">{formatNumber(statsData.rentals.total)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.rentals.active)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.rentals.completed)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.rentals.cancelled)}</td>
                </tr>
                <tr>
                  <td className="py-3 font-medium text-[var(--color-primary-text)]">Payments</td>
                  <td className="py-3 text-right">{formatNumber(statsData.payments.total)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.payments.pending)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.payments.paid)}</td>
                  <td className="py-3 text-right">{formatNumber(statsData.payments.failed)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};