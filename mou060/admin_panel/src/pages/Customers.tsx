// ERBS Admin Dashboard - Customers Page
import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  Search,
  Edit,
  Eye,
  Users,
  Shield,
} from 'lucide-react';
import { toast } from 'react-hot-toast';
import { usePaginatedApi } from '../hooks/useApi';
import { usersService } from '../services/users';
import { Card, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Select, SelectOption } from '../components/ui/Select';
import { Table, Pagination, type Column } from '../components/ui/Table';
import { Modal } from '../components/ui/Modal';
import { formatDate, getInitials, getAvatarColor } from '../utils/format';
import { updateUserSchema, type UpdateUserFormData } from '../utils/validation';
import type { User, UserFilters } from '../types/api';

const roleOptions: SelectOption[] = [
  { value: '', label: 'All Roles' },
  { value: 'CUSTOMER', label: 'Customer' },
  { value: 'ADMIN', label: 'Admin' },
];

export const Customers = () => {
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  // Fetch users
  const {
    items: users,
    pagination,
    isLoading,
    error,
    fetch: fetchUsers,
  } = usePaginatedApi<User, UserFilters>(
    (params) => usersService.list(params),
    {
      initialParams: {
        page: 1,
        limit: 20,
        role: undefined,
        search: undefined,
      },
    }
  );

  // Fetch users when filters change
  useEffect(() => {
    fetchUsers({
      page: currentPage,
      limit: pageSize,
      search: search || undefined,
      role: roleFilter ? roleFilter as UserFilters['role'] : undefined,
    });
  }, [currentPage, pageSize, search, roleFilter, fetchUsers]);

  // Form handlers
  const editForm = useForm<UpdateUserFormData>({
    resolver: zodResolver(updateUserSchema),
  });

  const handleEditSubmit = async (data: UpdateUserFormData) => {
    if (!selectedUser) return;
    try {
      const response = await usersService.update(selectedUser.id, data);
      if (response.success) {
        toast.success('User updated successfully');
        setIsEditModalOpen(false);
        fetchUsers({ page: currentPage, limit: pageSize });
      } else {
        toast.error(response.message || 'Failed to update user');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to update user');
    }
  };

  const openDetailModal = (user: User) => {
    setSelectedUser(user);
    setIsDetailModalOpen(true);
  };

  const openEditModal = (user: User) => {
    setSelectedUser(user);
    editForm.reset({
      name: user.name,
      email: user.email,
    });
    setIsEditModalOpen(true);
  };

  const columns: Column<User>[] = [
    {
      key: 'avatar',
      header: '',
      accessor: (row: User) => (
        <div className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-medium" style={{ backgroundColor: getAvatarColor(row.name) }}>
          {getInitials(row.name)}
        </div>
      ),
      width: '50px',
    },
    {
      key: 'name',
      header: 'Name',
      accessor: (row: User) => (
        <div>
          <p className="font-medium">{row.name}</p>
          <p className="text-sm text-[var(--color-secondary-text)]">{row.email}</p>
        </div>
      ),
      sortable: true,
    },
    {
      key: 'role',
      header: 'Role',
      accessor: (row: User) => (
        <Badge variant={row.role === 'ADMIN' ? 'default' : 'default'}>
          {row.role === 'ADMIN' ? (
            <span className="flex items-center gap-1">
              <Shield className="w-3 h-3" />
              Admin
            </span>
          ) : (
            <span className="flex items-center gap-1">
              <Users className="w-3 h-3" />
              Customer
            </span>
          )}
        </Badge>
      ),
      align: 'center',
      sortable: true,
    },
    {
      key: 'createdAt',
      header: 'Joined',
      accessor: (row: User) => formatDate(row.createdAt),
      sortable: true,
    },
    {
      key: 'actions',
      header: 'Actions',
      accessor: (row: User) => (
        <div className="flex items-center justify-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => openDetailModal(row)} aria-label="View details">
            <Eye className="w-4 h-4" />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => openEditModal(row)} aria-label="Edit">
            <Edit className="w-4 h-4" />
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
          <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Customers</h1>
          <p className="text-[var(--color-secondary-text)]">Manage customer accounts and administrators</p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-tertiary-text)]" />
              <Input
                placeholder="Search by name or email..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                leftIcon={<Search className="w-4 h-4" />}
                className="pl-10"
              />
            </div>
            <Select
              options={roleOptions}
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              placeholder="Filter by role"
            />
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <Table
          columns={columns}
          data={users}
          keyExtractor={(row) => row.id}
          isLoading={isLoading}
          emptyMessage={error?.message || 'No users found'}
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
        title="User Details"
        size="md"
      >
        {selectedUser && (
          <div className="space-y-4">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-full flex items-center justify-center text-white text-2xl font-bold" style={{ backgroundColor: getAvatarColor(selectedUser.name) }}>
                {getInitials(selectedUser.name)}
              </div>
              <div>
                <h3 className="text-lg font-semibold text-[var(--color-primary-text)]">{selectedUser.name}</h3>
                <p className="text-[var(--color-secondary-text)]">{selectedUser.email}</p>
                <Badge variant="default" className="mt-2">
                  {selectedUser.role === 'ADMIN' ? 'Administrator' : 'Customer'}
                </Badge>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4 pt-4 border-t border-[var(--color-border)]">
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">User ID</p>
                <p className="font-mono text-sm">{selectedUser.id}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Joined</p>
                <p>{formatDate(selectedUser.createdAt)}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Last Updated</p>
                <p>{formatDate(selectedUser.updatedAt)}</p>
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        title="Edit User"
        size="md"
      >
        <form onSubmit={editForm.handleSubmit(handleEditSubmit)} className="space-y-4">
          <Input
            {...editForm.register('name')}
            label="Full Name"
            placeholder="John Doe"
            error={editForm.formState.errors.name?.message}
          />
          <Input
            {...editForm.register('email')}
            type="email"
            label="Email Address"
            placeholder="john@example.com"
            error={editForm.formState.errors.email?.message}
          />
          <p className="text-sm text-[var(--color-secondary-text)]">
            Note: Role changes are not supported through this interface.
          </p>
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => setIsEditModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" isLoading={editForm.formState.isSubmitting}>
              Update User
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};