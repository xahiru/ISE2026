// ERBS Admin Dashboard - Rentals Page
import { useState, useEffect } from 'react';
import {
  Search,
  Eye,
} from 'lucide-react';
import { usePaginatedApi } from '../hooks/useApi';
import { rentalsService } from '../services/rentals';
import { Card, CardContent } from '../components/ui/Card';
import { Badge, getStatusBadgeVariant } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Select, SelectOption } from '../components/ui/Select';
import { Table, Pagination, type Column } from '../components/ui/Table';
import { Modal } from '../components/ui/Modal';
import { formatDate, formatCurrency } from '../utils/format';
import { uuidSchema } from '../utils/validation';
import type { Rental, RentalFilters } from '../types/api';

const statusOptions: SelectOption[] = [
  { value: '', label: 'All Statuses' },
  { value: 'ACTIVE', label: 'Active' },
  { value: 'COMPLETED', label: 'Completed' },
  { value: 'CANCELLED', label: 'Cancelled' },
];

export const Rentals = () => {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [selectedRental, setSelectedRental] = useState<Rental | null>(null);
  const customerIdSearch = search.trim();
  const isCustomerIdValid = !customerIdSearch || uuidSchema.safeParse(customerIdSearch).success;

  // Fetch rentals
  const {
    items: rentals,
    pagination,
    isLoading,
    error,
    fetch: fetchRentals,
  } = usePaginatedApi<Rental, RentalFilters>(
    (params) => rentalsService.list(params),
    {
      initialParams: {
        page: 1,
        limit: 20,
        status: undefined,
        userId: undefined,
        bicycleId: undefined,
      },
    }
  );

  // Fetch rentals when filters change
  useEffect(() => {
    if (!isCustomerIdValid) return;

    fetchRentals({
      page: currentPage,
      limit: pageSize,
      status: statusFilter ? statusFilter as RentalFilters['status'] : undefined,
      userId: customerIdSearch || undefined,
    });
  }, [currentPage, pageSize, statusFilter, customerIdSearch, isCustomerIdValid, fetchRentals]);

  const openDetailModal = (rental: Rental) => {
    setSelectedRental(rental);
    setIsDetailModalOpen(true);
  };

  const columns: Column<Rental>[] = [
    {
      key: 'id',
      header: 'ID',
      accessor: (row: Rental) => (
        <span className="font-mono text-xs">{row.id.slice(0, 8)}…</span>
      ),
    },
    {
      key: 'user',
      header: 'Customer',
      accessor: (row: Rental) => (
        <div>
          <p className="font-medium">{row.user.name}</p>
          <p className="text-xs text-[var(--color-secondary-text)]">{row.user.email}</p>
        </div>
      ),
    },
    {
      key: 'bicycle',
      header: 'Bicycle',
      accessor: (row: Rental) => (
        <div>
          <p className="font-medium font-mono">{row.bicycle.bicycleCode}</p>
          <p className="text-xs text-[var(--color-secondary-text)]">{row.bicycle.station?.name || 'Unknown station'}</p>
        </div>
      ),
    },
    {
      key: 'startTime',
      header: 'Start Time',
      accessor: (row: Rental) => formatDate(row.startTime),
      sortable: true,
    },
    {
      key: 'endTime',
      header: 'End Time',
      accessor: (row: Rental) => row.endTime ? formatDate(row.endTime) : <span className="text-[var(--color-tertiary-text)]">—</span>,
      sortable: true,
    },
    {
      key: 'durationMinutes',
      header: 'Duration',
      accessor: (row: Rental) => row.durationMinutes ? `${row.durationMinutes} min` : <span className="text-[var(--color-tertiary-text)]">—</span>,
      align: 'center',
    },
    {
      key: 'totalFee',
      header: 'Total Fee',
      accessor: (row: Rental) => row.totalFee !== null ? formatCurrency(row.totalFee) : <span className="text-[var(--color-tertiary-text)]">—</span>,
      align: 'right',
    },
    {
      key: 'status',
      header: 'Status',
      accessor: (row: Rental) => (
        <Badge variant={getStatusBadgeVariant(row.status)}>{row.status}</Badge>
      ),
      sortable: true,
      align: 'center',
    },
    {
      key: 'actions',
      header: 'Actions',
      accessor: (row: Rental) => (
        <div className="flex items-center justify-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => openDetailModal(row)} aria-label="View details">
            <Eye className="w-4 h-4" />
          </Button>
        </div>
      ),
      align: 'center',
    },
  ];

  const getPaymentStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case 'paid': return 'paid';
      case 'pending': return 'pending';
      case 'failed': return 'failed';
      case 'cancelled': return 'cancelled';
      default: return 'default';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Rentals</h1>
          <p className="text-[var(--color-secondary-text)]">Monitor and manage rental activities</p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-tertiary-text)]" />
              <Input
                placeholder="Search by customer ID..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                leftIcon={<Search className="w-4 h-4" />}
                className="pl-10"
              />
              {customerIdSearch && !isCustomerIdValid && (
                <p className="mt-1 text-xs text-[var(--color-error)]">Enter a complete customer UUID to filter rentals.</p>
              )}
            </div>
            <Select
              options={statusOptions}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              placeholder="Filter by status"
            />
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <Table
          columns={columns}
          data={rentals}
          keyExtractor={(row) => row.id}
          isLoading={isLoading}
          emptyMessage={error?.message || 'No rentals found'}
        />
        {pagination && (
          <Pagination
            currentPage={pagination.page}
            totalPages={pagination.totalPages}
            total={pagination.total}
            limit={pagination.limit}
            onPageChange={setCurrentPage}
            onLimitChange={(limit) => {
              setPageSize(limit);
              setCurrentPage(1);
            }}
          />
        )}
      </Card>

      {/* Detail Modal */}
      <Modal
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        title="Rental Details"
        size="lg"
      >
        {selectedRental && (
          <div className="space-y-6">
            {/* Basic Info */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Rental ID</p>
                <p className="font-mono text-sm">{selectedRental.id}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Status</p>
                <Badge variant={getStatusBadgeVariant(selectedRental.status)}>{selectedRental.status}</Badge>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Customer</p>
                <p className="font-medium">{selectedRental.user.name}</p>
                <p className="text-sm text-[var(--color-secondary-text)]">{selectedRental.user.email}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Bicycle</p>
                <p className="font-medium font-mono">{selectedRental.bicycle.bicycleCode}</p>
                <p className="text-sm text-[var(--color-secondary-text)]">{selectedRental.bicycle.station?.name || 'Unknown station'}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Start Time</p>
                <p>{formatDate(selectedRental.startTime)}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">End Time</p>
                <p>{selectedRental.endTime ? formatDate(selectedRental.endTime) : <span className="text-[var(--color-tertiary-text)]">Active</span>}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Duration</p>
                <p>{selectedRental.durationMinutes ? `${selectedRental.durationMinutes} minutes` : <span className="text-[var(--color-tertiary-text)]">—</span>}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Total Fee</p>
                <p className="font-semibold">{selectedRental.totalFee !== null ? formatCurrency(selectedRental.totalFee) : <span className="text-[var(--color-tertiary-text)]">—</span>}</p>
              </div>
            </div>

            {/* Payments */}
            {selectedRental.payments.length > 0 && (
              <div>
                <h4 className="text-sm font-semibold text-[var(--color-primary-text)] mb-3">Payments</h4>
                <div className="space-y-3">
                  {selectedRental.payments.map((payment) => (
                    <div key={payment.id} className="p-4 bg-[var(--color-card-bg)] rounded-lg">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">{payment.paymentMethod}</p>
                          <p className="text-sm text-[var(--color-secondary-text)]">{formatDate(payment.createdAt)}</p>
                        </div>
                        <div className="text-right">
                          <p className="font-semibold">{formatCurrency(payment.amount)}</p>
                          <Badge variant={getPaymentStatusBadge(payment.paymentStatus)}>{payment.paymentStatus}</Badge>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};