// ERBS Admin Dashboard - Stations Page
import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  Plus,
  Search,
  Edit,
  Trash2,
} from 'lucide-react';
import { toast } from 'react-hot-toast';
import { usePaginatedApi } from '../hooks/useApi';
import { stationsService } from '../services/stations';
import { bicyclesService } from '../services/bicycles';
import { Card, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Table, Pagination, type Column } from '../components/ui/Table';
import { Modal, ConfirmModal } from '../components/ui/Modal';
import { formatDate } from '../utils/format';
import { createStationSchema, updateStationSchema, type CreateStationFormData, type UpdateStationFormData } from '../utils/validation';
import type { Station } from '../types/api';

export const Stations = () => {
  const [search, setSearch] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [selectedStation, setSelectedStation] = useState<Station | null>(null);
  const [bicycleCounts, setBicycleCounts] = useState<Record<string, number>>({});

  // Fetch stations
  const {
    items: stations,
    pagination,
    isLoading,
    error,
    fetch: fetchStations,
  } = usePaginatedApi<Station, { page: number; limit: number; name?: string }>(
    (params) => stationsService.list(params),
    {
      initialParams: {
        page: 1,
        limit: 20,
        name: undefined,
      },
    }
  );

  // Fetch bicycle counts for each station
  useEffect(() => {
    const loadBicycleCounts = async () => {
      const stationIds = stations.map((s) => s.id);
      if (stationIds.length === 0) return;

      try {
        const firstPage = await bicyclesService.list({ page: 1, limit: 100 });
        if (!firstPage.success || !firstPage.data) {
          throw new Error(firstPage.message || 'Failed to load bicycle counts');
        }

        const remainingPages = await Promise.all(
          Array.from(
            { length: Math.max(firstPage.data.pagination.totalPages - 1, 0) },
            (_, index) => bicyclesService.list({ page: index + 2, limit: 100 })
          )
        );
        const bicycles = [
          ...firstPage.data.items,
          ...remainingPages.flatMap((response) => {
            if (!response.success || !response.data) {
              throw new Error(response.message || 'Failed to load bicycle counts');
            }
            return response.data.items;
          }),
        ];
        const counts: Record<string, number> = {};
        bicycles.forEach((bike) => {
          if (bike.stationId) {
            counts[bike.stationId] = (counts[bike.stationId] || 0) + 1;
          }
        });
        setBicycleCounts(counts);
      } catch (err) {
        toast.error(err instanceof Error ? err.message : 'Failed to load bicycle counts');
      }
    };
    loadBicycleCounts();
  }, [stations]);

  // Fetch stations when filters change
  useEffect(() => {
    fetchStations({
      page: currentPage,
      limit: pageSize,
      name: search || undefined,
    });
  }, [currentPage, pageSize, search, fetchStations]);

  // Form handlers
  const createForm = useForm<CreateStationFormData>({
    resolver: zodResolver(createStationSchema),
  });

  const editForm = useForm<UpdateStationFormData>({
    resolver: zodResolver(updateStationSchema),
  });

  const handleCreateSubmit = async (data: CreateStationFormData) => {
    try {
      const response = await stationsService.create(data);
      if (response.success) {
        toast.success('Station created successfully');
        setIsCreateModalOpen(false);
        createForm.reset();
        fetchStations({ page: 1, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to create station');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to create station');
    }
  };

  const handleEditSubmit = async (data: UpdateStationFormData) => {
    if (!selectedStation) return;
    try {
      const response = await stationsService.update(selectedStation.id, data);
      if (response.success) {
        toast.success('Station updated successfully');
        setIsEditModalOpen(false);
        fetchStations({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to update station');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to update station');
    }
  };

  const handleDelete = async () => {
    if (!selectedStation) return;
    try {
      const response = await stationsService.delete(selectedStation.id);
      if (response.success) {
        toast.success('Station deleted successfully');
        setIsDeleteModalOpen(false);
        fetchStations({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to delete station');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete station');
    }
  };

  const openEditModal = (station: Station) => {
    setSelectedStation(station);
    editForm.reset({
      name: station.name,
      address: station.address,
      latitude: station.latitude,
      longitude: station.longitude,
    });
    setIsEditModalOpen(true);
  };

  const openDeleteModal = (station: Station) => {
    setSelectedStation(station);
    setIsDeleteModalOpen(true);
  };

  const columns: Column<Station>[] = [
    {
      key: 'name',
      header: 'Name',
      accessor: (row: Station) => (
        <span className="font-medium">{row.name}</span>
      ),
      sortable: true,
    },
    {
      key: 'address',
      header: 'Address',
      accessor: (row: Station) => row.address,
      sortable: true,
    },
    {
      key: 'coordinates',
      header: 'Coordinates',
      accessor: (row: Station) => {
        if (row.latitude !== null && row.longitude !== null) {
          return (
            <span className="font-mono text-sm">
              {row.latitude.toFixed(6)}, {row.longitude.toFixed(6)}
            </span>
          );
        }
        return <span className="text-[var(--color-tertiary-text)]">Not set</span>;
      },
    },
    {
      key: 'bicycleCount',
      header: 'Bicycles',
      accessor: (row: Station) => {
        const count = bicycleCounts[row.id] || 0;
        return (
          <Badge variant={count > 0 ? 'available' : 'default'} dot>
            {count}
          </Badge>
        );
      },
      align: 'center',
    },
    {
      key: 'createdAt',
      header: 'Created',
      accessor: (row: Station) => formatDate(row.createdAt),
      sortable: true,
    },
    {
      key: 'actions',
      header: 'Actions',
      accessor: (row: Station) => (
        <div className="flex items-center gap-2 justify-center">
          <Button variant="ghost" size="sm" onClick={() => openEditModal(row)} aria-label="Edit">
            <Edit className="w-4 h-4" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => openDeleteModal(row)}
            aria-label="Delete"
            className="text-[var(--color-error)] hover:text-[var(--color-error)] hover:bg-[var(--color-error-light)]"
            disabled={bicycleCounts[row.id] > 0}
          >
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
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Stations</h1>
          <p className="text-[var(--color-secondary-text)]">Manage station locations and capacity</p>
        </div>
        <Button onClick={() => setIsCreateModalOpen(true)} leftIcon={<Plus className="w-4 h-4" />}>
          Add Station
        </Button>
      </div>

      {/* Search */}
      <Card>
        <CardContent className="p-4">
          <div className="relative max-w-sm">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-tertiary-text)]" />
            <Input
              placeholder="Search by station name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              leftIcon={<Search className="w-4 h-4" />}
              className="pl-10"
            />
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <Table
          columns={columns}
          data={stations}
          keyExtractor={(row) => row.id}
          isLoading={isLoading}
          emptyMessage={error?.message || 'No stations found'}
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
        title="Add New Station"
        size="lg"
      >
        <form onSubmit={createForm.handleSubmit(handleCreateSubmit)} className="space-y-4">
          <Input
            {...createForm.register('name')}
            label="Station Name"
            placeholder="University Station"
            error={createForm.formState.errors.name?.message}
          />
          <Input
            {...createForm.register('address')}
            label="Address"
            placeholder="1 Campus Road"
            error={createForm.formState.errors.address?.message}
          />
          <div className="grid grid-cols-2 gap-4">
            <Input
              {...createForm.register('latitude', { valueAsNumber: true })}
              type="number"
              label="Latitude"
              placeholder="51.5"
              step="0.000001"
              min={-90}
              max={90}
              error={createForm.formState.errors.latitude?.message}
            />
            <Input
              {...createForm.register('longitude', { valueAsNumber: true })}
              type="number"
              label="Longitude"
              placeholder="-0.12"
              step="0.000001"
              min={-180}
              max={180}
              error={createForm.formState.errors.longitude?.message}
            />
          </div>
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => setIsCreateModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={createForm.formState.isSubmitting}>
              Create Station
            </Button>
          </div>
        </form>
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        title="Edit Station"
        size="lg"
      >
        <form onSubmit={editForm.handleSubmit(handleEditSubmit)} className="space-y-4">
          <Input
            {...editForm.register('name')}
            label="Station Name"
            placeholder="University Station"
            error={editForm.formState.errors.name?.message}
          />
          <Input
            {...editForm.register('address')}
            label="Address"
            placeholder="1 Campus Road"
            error={editForm.formState.errors.address?.message}
          />
          <div className="grid grid-cols-2 gap-4">
            <Input
              {...editForm.register('latitude', { valueAsNumber: true })}
              type="number"
              label="Latitude"
              placeholder="51.5"
              step="0.000001"
              min={-90}
              max={90}
              error={editForm.formState.errors.latitude?.message}
            />
            <Input
              {...editForm.register('longitude', { valueAsNumber: true })}
              type="number"
              label="Longitude"
              placeholder="-0.12"
              step="0.000001"
              min={-180}
              max={180}
              error={editForm.formState.errors.longitude?.message}
            />
          </div>
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => setIsEditModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={editForm.formState.isSubmitting}>
              Update Station
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => setIsDeleteModalOpen(false)}
        onConfirm={handleDelete}
        title="Delete Station"
        message={selectedStation
          ? `Are you sure you want to delete "${selectedStation.name}"? This action cannot be undone.${bicycleCounts[selectedStation.id] > 0 ? ` There are ${bicycleCounts[selectedStation.id]} bicycles assigned to this station.` : ''}`
          : 'Are you sure you want to delete this station? This action cannot be undone.'}
        confirmText="Delete"
        cancelText="Cancel"
        variant="danger"
      />
    </div>
  );
};