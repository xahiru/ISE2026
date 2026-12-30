// ERBS Admin Dashboard - Bicycles Page
import { useState, useEffect, useRef } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  Plus,
  Search,
  Download,
  Edit,
  Trash2,
  RotateCcw,
} from 'lucide-react';
import { clsx } from 'clsx';
import { QRCodeCanvas } from 'qrcode.react';
import { toast } from 'react-hot-toast';
import { usePaginatedApi } from '../hooks/useApi';
import { bicyclesService } from '../services/bicycles';
import { stationsService } from '../services/stations';
import { Card, CardContent } from '../components/ui/Card';
import { Badge, getStatusBadgeVariant } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Select, SelectOption } from '../components/ui/Select';
import { Table, Pagination, type Column } from '../components/ui/Table';
import { Modal, ConfirmModal } from '../components/ui/Modal';
import { formatDate } from '../utils/format';
import { createBicycleSchema, updateBicycleSchema, type CreateBicycleFormData, type UpdateBicycleFormData } from '../utils/validation';
import type { Bicycle, BicycleFilters } from '../types/api';

const statusOptions: SelectOption[] = [
  { value: '', label: 'All Statuses' },
  { value: 'AVAILABLE', label: 'Available' },
  { value: 'RENTED', label: 'Rented' },
  { value: 'MAINTENANCE', label: 'Maintenance' },
  { value: 'RETIRED', label: 'Retired' },
];

const typeOptions: SelectOption[] = [
  { value: 'classic', label: 'Classic' },
  { value: 'city', label: 'City' },
  { value: 'premium', label: 'Premium' },
  { value: 'compact', label: 'Compact' },
];

export const Bicycles = () => {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [stationFilter, setStationFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isQrModalOpen, setIsQrModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [selectedBicycle, setSelectedBicycle] = useState<Bicycle | null>(null);
  const [qrToken, setQrToken] = useState('');
  const [qrBicycleCode, setQrBicycleCode] = useState('');
  const qrCanvasRef = useRef<HTMLCanvasElement>(null);
  const [stations, setStations] = useState<SelectOption[]>([]);
  const [isLoadingStations, setIsLoadingStations] = useState(false);

  // Fetch bicycles
  const {
    items: bicycles,
    pagination,
    isLoading,
    error,
    fetch: fetchBicycles,
  } = usePaginatedApi<Bicycle, BicycleFilters>(
    (params) => bicyclesService.list(params),
    {
      initialParams: {
        page: 1,
        limit: 20,
        search: '',
        status: undefined,
        stationId: undefined,
      },
    }
  );

  // Fetch stations for dropdown
  useEffect(() => {
    const loadStations = async () => {
      setIsLoadingStations(true);
      try {
        const response = await stationsService.list({ limit: 100 });
        if (response.success && response.data) {
          setStations([
            { value: '', label: 'All Stations' },
            ...response.data.items.map((s) => ({ value: s.id, label: s.name })),
          ]);
        }
      } finally {
        setIsLoadingStations(false);
      }
    };
    loadStations();
  }, []);

  // Fetch bicycles when filters change
  useEffect(() => {
    fetchBicycles({
      page: currentPage,
      limit: pageSize,
      search: search || undefined,
      status: statusFilter ? statusFilter as BicycleFilters['status'] : undefined,
      stationId: stationFilter || undefined,
    });
  }, [currentPage, pageSize, search, statusFilter, stationFilter, fetchBicycles]);

  // Form handlers
  const createForm = useForm<CreateBicycleFormData>({
    resolver: zodResolver(createBicycleSchema),
    defaultValues: {
      bicycleType: 'classic',
      batteryLevel: 100,
    },
  });

  const editForm = useForm<UpdateBicycleFormData>({
    resolver: zodResolver(updateBicycleSchema),
  });

  const handleCreateSubmit = async (data: CreateBicycleFormData) => {
    try {
      const response = await bicyclesService.create(data);
      if (response.success) {
        setIsCreateModalOpen(false);
        createForm.reset();
        fetchBicycles({ page: 1, limit: pageSize });
        if (response.data?.qrToken) {
          toast.success('Bicycle created successfully');
          setQrToken(response.data.qrToken);
          setQrBicycleCode(response.data.bicycle.bicycleCode);
          setIsQrModalOpen(true);
        } else {
          toast.error('Bicycle was created, but the API did not return its QR token. Rotate its QR token to retrieve it.');
        }
      } else {
        toast.error(response.message || 'Failed to create bicycle');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to create bicycle');
    }
  };

  const handleEditSubmit = async (data: UpdateBicycleFormData) => {
    if (!selectedBicycle) return;
    try {
      const response = await bicyclesService.update(selectedBicycle.id, data);
      if (response.success) {
        toast.success('Bicycle updated successfully');
        setIsEditModalOpen(false);
        fetchBicycles({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to update bicycle');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to update bicycle');
    }
  };

  const handleRotateQr = async (bicycle: Bicycle) => {
    try {
      const response = await bicyclesService.rotateQrToken(bicycle.id);
      if (response.success && response.data?.qrToken) {
        toast.success('QR token rotated successfully');
        setQrToken(response.data.qrToken);
        setQrBicycleCode(bicycle.bicycleCode);
        setSelectedBicycle(bicycle);
        setIsQrModalOpen(true);
        fetchBicycles({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to rotate QR token');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to rotate QR token');
    }
  };

  const handleDelete = async () => {
    if (!selectedBicycle) return;
    try {
      const response = await bicyclesService.delete(selectedBicycle.id);
      if (response.success) {
        toast.success('Bicycle retired successfully');
        setIsDeleteModalOpen(false);
        fetchBicycles({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to retire bicycle');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to retire bicycle');
    }
  };

  const openEditModal = (bicycle: Bicycle) => {
    setSelectedBicycle(bicycle);
    editForm.reset({
      bicycleCode: bicycle.bicycleCode,
      bicycleType: bicycle.bicycleType,
      batteryLevel: bicycle.batteryLevel,
      stationId: bicycle.stationId || '',
      status: bicycle.status === 'AVAILABLE' || bicycle.status === 'MAINTENANCE'
        ? bicycle.status
        : undefined,
    });
    setIsEditModalOpen(true);
  };

  const openDeleteModal = (bicycle: Bicycle) => {
    setSelectedBicycle(bicycle);
    setIsDeleteModalOpen(true);
  };

  const closeQrModal = () => {
    setIsQrModalOpen(false);
    setQrToken('');
    setQrBicycleCode('');
  };

  const downloadQrCode = () => {
    const canvas = qrCanvasRef.current;
    if (!canvas) {
      toast.error('QR code is not ready to download');
      return;
    }

    try {
      const link = document.createElement('a');
      link.download = `${qrBicycleCode || 'bicycle'}-qr.png`;
      link.href = canvas.toDataURL('image/png');
      link.click();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to download QR code');
    }
  };

  const columns: Column<Bicycle>[] = [
    {
      key: 'bicycleCode',
      header: 'Bicycle Code',
      accessor: (row: Bicycle) => (
        <span className="font-mono font-medium">{row.bicycleCode}</span>
      ),
      sortable: true,
    },
    {
      key: 'bicycleType',
      header: 'Type',
      accessor: (row: Bicycle) => (
        <span className="capitalize">{row.bicycleType}</span>
      ),
      sortable: true,
    },
    {
      key: 'batteryLevel',
      header: 'Battery',
      accessor: (row: Bicycle) => (
        <div className="flex items-center gap-2">
          <div className="w-24 h-2 bg-[var(--color-border)] rounded-full overflow-hidden">
            <div
              className={clsx(
                'h-full rounded-full transition-all',
                row.batteryLevel > 50 ? 'bg-[var(--color-success)]' : row.batteryLevel > 20 ? 'bg-[var(--color-warning)]' : 'bg-[var(--color-error)]'
              )}
              style={{ width: `${row.batteryLevel}%` }}
            />
          </div>
          <span className="text-sm font-medium">{row.batteryLevel}%</span>
        </div>
      ),
      sortable: true,
    },
    {
      key: 'status',
      header: 'Status',
      accessor: (row: Bicycle) => (
        <Badge variant={getStatusBadgeVariant(row.status)}>{row.status}</Badge>
      ),
      sortable: true,
    },
    {
      key: 'station',
      header: 'Station',
      accessor: (row: Bicycle) => row.station?.name || '—',
      sortable: true,
    },
    {
      key: 'createdAt',
      header: 'Created',
      accessor: (row: Bicycle) => formatDate(row.createdAt),
      sortable: true,
    },
    {
      key: 'actions',
      header: 'Actions',
      accessor: (row: Bicycle) => (
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => openEditModal(row)} aria-label="Edit">
            <Edit className="w-4 h-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => handleRotateQr(row)} aria-label="Rotate QR">
            <RotateCcw className="w-4 h-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => openDeleteModal(row)} aria-label="Retire" className="text-[var(--color-error)] hover:text-[var(--color-error)] hover:bg-[var(--color-error-light)]">
            <Trash2 className="w-4 h-4" />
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
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Bicycles</h1>
          <p className="text-[var(--color-secondary-text)]">Manage bicycle fleet and monitor status</p>
        </div>
        <Button onClick={() => setIsCreateModalOpen(true)} leftIcon={<Plus className="w-4 h-4" />}>
          Add Bicycle
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-tertiary-text)]" />
              <Input
                placeholder="Search by bicycle code..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                leftIcon={<Search className="w-4 h-4" />}
                className="pl-10"
              />
            </div>
            <Select
              options={statusOptions}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              placeholder="Filter by status"
            />
            <Select
              options={stations}
              value={stationFilter}
              onChange={(e) => setStationFilter(e.target.value)}
              placeholder="Filter by station"
              disabled={isLoadingStations}
            />
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <Table
          columns={columns}
          data={bicycles}
          keyExtractor={(row) => row.id}
          isLoading={isLoading}
          emptyMessage={error?.message || 'No bicycles found'}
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

      {/* Create Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Add New Bicycle"
        size="lg"
      >
        <form onSubmit={createForm.handleSubmit(handleCreateSubmit)} className="space-y-4">
          <Input
            {...createForm.register('bicycleCode')}
            label="Bicycle Code"
            placeholder="EB-001"
            error={createForm.formState.errors.bicycleCode?.message}
          />
          <Select
            {...createForm.register('bicycleType')}
            label="Bicycle Type"
            options={typeOptions}
            error={createForm.formState.errors.bicycleType?.message}
          />
          <Input
            {...createForm.register('batteryLevel', { valueAsNumber: true })}
            type="number"
            label="Battery Level (%)"
            placeholder="100"
            min={0}
            max={100}
            error={createForm.formState.errors.batteryLevel?.message}
          />
          <Select
            {...createForm.register('stationId')}
            label="Station"
            options={stations.filter((s) => s.value)}
            placeholder="Select a station"
            error={createForm.formState.errors.stationId?.message}
          />
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => setIsCreateModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={createForm.formState.isSubmitting}>
              Create Bicycle
            </Button>
          </div>
        </form>
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        title="Edit Bicycle"
        size="lg"
      >
        <form onSubmit={editForm.handleSubmit(handleEditSubmit)} className="space-y-4">
          <Input
            {...editForm.register('bicycleCode')}
            label="Bicycle Code"
            placeholder="EB-001"
            error={editForm.formState.errors.bicycleCode?.message}
          />
          <Select
            {...editForm.register('bicycleType')}
            label="Bicycle Type"
            options={typeOptions}
            error={editForm.formState.errors.bicycleType?.message}
          />
          <Input
            {...editForm.register('batteryLevel', { valueAsNumber: true })}
            type="number"
            label="Battery Level (%)"
            placeholder="100"
            min={0}
            max={100}
            error={editForm.formState.errors.batteryLevel?.message}
          />
          <Select
            {...editForm.register('stationId')}
            label="Station"
            options={stations.filter((s) => s.value)}
            placeholder="Select a station"
            error={editForm.formState.errors.stationId?.message}
          />
          <Select
            {...editForm.register('status')}
            label="Status"
            options={[
              { value: 'AVAILABLE', label: 'Available' },
              { value: 'MAINTENANCE', label: 'Maintenance' },
            ]}
            placeholder="Select status"
            error={editForm.formState.errors.status?.message}
          />
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => setIsEditModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={editForm.formState.isSubmitting}>
              Update Bicycle
            </Button>
          </div>
        </form>
      </Modal>

      {/* QR Token Modal */}
      <Modal
        isOpen={isQrModalOpen}
        onClose={closeQrModal}
        title="Bicycle QR Code"
        size="md"
      >
        <div className="space-y-5">
          <div>
            <p className="font-medium text-[var(--color-primary-text)]">{qrBicycleCode}</p>
            <p className="mt-1 text-sm text-[var(--color-secondary-text)]">
              Scan this code to read the bicycle’s one-time QR token. Save it securely; rotating the token invalidates this code.
            </p>
          </div>
          <div className="flex justify-center rounded-xl border border-[var(--color-border)] bg-white p-6">
            <QRCodeCanvas
              ref={qrCanvasRef}
              value={qrToken}
              size={240}
              level="H"
              includeMargin
              title={`${qrBicycleCode} QR code`}
            />
          </div>
          <details className="rounded-lg border border-[var(--color-border)]">
            <summary className="cursor-pointer px-4 py-3 text-sm font-medium text-[var(--color-primary-text)]">
              Show raw QR token
            </summary>
            <div className="break-all border-t border-[var(--color-border)] bg-[var(--color-card-bg)] p-4 font-mono text-xs text-[var(--color-primary-text)]">
              {qrToken}
            </div>
          </details>
          <div className="flex justify-end gap-3">
            <Button variant="outline" onClick={downloadQrCode} leftIcon={<Download className="h-4 w-4" />}>
              Download PNG
            </Button>
            <Button variant="outline" onClick={closeQrModal}>
              Close
            </Button>
          </div>
        </div>
      </Modal>

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => setIsDeleteModalOpen(false)}
        onConfirm={handleDelete}
        title="Retire Bicycle"
        message={`Are you sure you want to retire "${selectedBicycle?.bicycleCode}"? This action cannot be undone and will make the bicycle unavailable for rentals.`}
        confirmText="Retire"
        cancelText="Cancel"
        variant="danger"
      />
    </div>
  );
};