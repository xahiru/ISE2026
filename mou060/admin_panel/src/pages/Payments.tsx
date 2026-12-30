// ERBS Admin Dashboard - Payments Page
import { useState, useEffect } from 'react';
import {
  Search,
  Eye,
} from 'lucide-react';
import { usePaginatedApi } from '../hooks/useApi';
import { paymentsService } from '../services/payments';
import { Card, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Select, SelectOption } from '../components/ui/Select';
import { Table, Pagination, type Column } from '../components/ui/Table';
import { Modal } from '../components/ui/Modal';
import { formatDate, formatCurrency } from '../utils/format';
import { uuidSchema } from '../utils/validation';
import type { Payment, PaymentFilters } from '../types/api';

const statusOptions: SelectOption[] = [
  { value: '', label: 'All Statuses' },
  { value: 'PENDING', label: 'Pending' },
  { value: 'PAID', label: 'Paid' },
  { value: 'FAILED', label: 'Failed' },
  { value: 'CANCELLED', label: 'Cancelled' },
];

const methodOptions: SelectOption[] = [
  { value: '', label: 'All Methods' },
  { value: 'STRIPE', label: 'Stripe' },
  { value: 'SIMULATED', label: 'Simulated' },
];

export const Payments = () => {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [methodFilter, setMethodFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [selectedPayment, setSelectedPayment] = useState<Payment | null>(null);
  const rentalIdSearch = search.trim();
  const isRentalIdValid = !rentalIdSearch || uuidSchema.safeParse(rentalIdSearch).success;

  // Fetch payments
  const {
    items: payments,
    pagination,
    isLoading,
    error,
    fetch: fetchPayments,
  } = usePaginatedApi<Payment, PaymentFilters>(
    (params) => paymentsService.list(params),
    {
      initialParams: {
        page: 1,
        limit: 20,
        paymentStatus: undefined,
        rentalId: undefined,
        userId: undefined,
      },
    }
  );

  // Fetch payments when filters change
  useEffect(() => {
    if (!isRentalIdValid) return;

    fetchPayments({
      page: currentPage,
      limit: pageSize,
      paymentStatus: statusFilter ? statusFilter as PaymentFilters['paymentStatus'] : undefined,
      rentalId: rentalIdSearch || undefined,
    });
  }, [currentPage, pageSize, statusFilter, rentalIdSearch, isRentalIdValid, fetchPayments]);

  const openDetailModal = (payment: Payment) => {
    setSelectedPayment(payment);
    setIsDetailModalOpen(true);
  };

  const getPaymentStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case 'paid': return 'paid';
      case 'pending': return 'pending';
      case 'failed': return 'failed';
      case 'cancelled': return 'cancelled';
      default: return 'default';
    }
  };

  const columns: Column<Payment>[] = [
    {
      key: 'id',
      header: 'ID',
      accessor: (row: Payment) => (
        <span className="font-mono text-xs">{row.id.slice(0, 8)}…</span>
      ),
    },
    {
      key: 'rental',
      header: 'Rental',
      accessor: (row: Payment) => (
        <div>
          <p className="font-mono text-sm">{row.rentalId.slice(0, 8)}…</p>
          {row.rental && (
            <p className="text-xs text-[var(--color-secondary-text)]">
              {row.rental.bicycle?.bicycleCode || 'Unknown bicycle'}
            </p>
          )}
        </div>
      ),
    },
    {
      key: 'amount',
      header: 'Amount',
      accessor: (row: Payment) => (
        <span className="font-medium">{formatCurrency(row.amount)}</span>
      ),
      align: 'right',
      sortable: true,
    },
    {
      key: 'currency',
      header: 'Currency',
      accessor: (row: Payment) => row.currency.toUpperCase(),
      align: 'center',
    },
    {
      key: 'paymentMethod',
      header: 'Method',
      accessor: (row: Payment) => (
        <Badge variant="default">{row.paymentMethod}</Badge>
      ),
      align: 'center',
    },
    {
      key: 'paymentStatus',
      header: 'Status',
      accessor: (row: Payment) => (
        <Badge variant={getPaymentStatusBadge(row.paymentStatus)}>{row.paymentStatus}</Badge>
      ),
      align: 'center',
      sortable: true,
    },
    {
      key: 'paidAt',
      header: 'Paid At',
      accessor: (row: Payment) => row.paidAt ? formatDate(row.paidAt) : <span className="text-[var(--color-tertiary-text)]">—</span>,
      sortable: true,
    },
    {
      key: 'createdAt',
      header: 'Created',
      accessor: (row: Payment) => formatDate(row.createdAt),
      sortable: true,
    },
    {
      key: 'actions',
      header: 'Actions',
      accessor: (row: Payment) => (
        <div className="flex items-center justify-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => openDetailModal(row)} aria-label="View details">
            <Eye className="w-4 h-4" />
          </Button>
        </div>
      ),
      align: 'center',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Payments</h1>
          <p className="text-[var(--color-secondary-text)]">Monitor and manage payment transactions</p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-tertiary-text)]" />
              <Input
                placeholder="Search by rental ID..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                leftIcon={<Search className="w-4 h-4" />}
                className="pl-10"
              />
              {rentalIdSearch && !isRentalIdValid && (
                <p className="mt-1 text-xs text-[var(--color-error)]">Enter a complete rental UUID to filter payments.</p>
              )}
            </div>
            <Select
              options={statusOptions}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              placeholder="Filter by status"
            />
            <Select
              options={methodOptions}
              value={methodFilter}
              onChange={(e) => setMethodFilter(e.target.value)}
              placeholder="Filter by method"
            />
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <Table
          columns={columns}
          data={payments}
          keyExtractor={(row) => row.id}
          isLoading={isLoading}
          emptyMessage={error?.message || 'No payments found'}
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
        title="Payment Details"
        size="md"
      >
        {selectedPayment && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Payment ID</p>
                <p className="font-mono text-sm">{selectedPayment.id}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Status</p>
                <Badge variant={getPaymentStatusBadge(selectedPayment.paymentStatus)}>{selectedPayment.paymentStatus}</Badge>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Rental ID</p>
                <p className="font-mono text-sm">{selectedPayment.rentalId}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Method</p>
                <Badge variant="default">{selectedPayment.paymentMethod}</Badge>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Amount</p>
                <p className="font-semibold text-lg">{formatCurrency(selectedPayment.amount)} {selectedPayment.currency.toUpperCase()}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Created</p>
                <p>{formatDate(selectedPayment.createdAt)}</p>
              </div>
              {selectedPayment.paidAt && (
                <div>
                  <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Paid At</p>
                  <p>{formatDate(selectedPayment.paidAt)}</p>
                </div>
              )}
            </div>

            {selectedPayment.rental && (
              <div className="pt-4 border-t border-[var(--color-border)]">
                <h4 className="text-sm font-semibold text-[var(--color-primary-text)] mb-3">Related Rental</h4>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Rental Status</p>
                    <Badge variant={selectedPayment.rental.status === 'COMPLETED' ? 'completed' : selectedPayment.rental.status === 'ACTIVE' ? 'active' : 'cancelled'}>
                      {selectedPayment.rental.status}
                    </Badge>
                  </div>
                  <div>
                    <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Bicycle</p>
                    <p className="font-mono">{selectedPayment.rental.bicycle?.bicycleCode || 'Unknown'}</p>
                  </div>
                  <div>
                    <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Start Time</p>
                    <p>{formatDate(selectedPayment.rental.startTime)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">End Time</p>
                    <p>{selectedPayment.rental.endTime ? formatDate(selectedPayment.rental.endTime) : 'Active'}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};