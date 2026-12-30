// ERBS Admin Dashboard - Settings Page
import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Save, RefreshCw } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { useAuth } from '../hooks/useAuth';
import { pricingService } from '../services/pricing';
import { Card, CardHeader, CardContent, CardFooter } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Spinner } from '../components/ui/Spinner';
import { pricingSchema, type PricingFormData } from '../utils/validation';
import type { Pricing } from '../types/api';

export const Settings = () => {
  const { user } = useAuth();
  const [pricing, setPricing] = useState<Pricing | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const form = useForm<PricingFormData>({
    resolver: zodResolver(pricingSchema),
    defaultValues: {
      unlockFee: '1.00',
      pricePerMinute: '0.1000',
      maximumDailyFee: '20.00',
    },
  });

  const fetchPricing = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await pricingService.get();
      if (response.success && response.data) {
        setPricing(response.data.pricing);
        form.reset({
          unlockFee: response.data.pricing.unlockFee.toFixed(2),
          pricePerMinute: response.data.pricing.pricePerMinute.toFixed(4),
          maximumDailyFee: response.data.pricing.maximumDailyFee?.toFixed(2) || '',
        });
      } else {
        setError(response.message || 'Failed to load pricing');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pricing');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPricing();
  }, []);

  const onSubmit = async (data: PricingFormData) => {
    try {
      const response = await pricingService.update(data);
      if (response.success) {
        toast.success('Pricing updated successfully');
        fetchPricing();
      } else {
        toast.error(response.message || 'Failed to update pricing');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to update pricing');
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-[var(--color-primary-text)]">Settings</h1>
        <p className="text-[var(--color-secondary-text)]">Manage system configuration and pricing</p>
      </div>

      {/* Pricing Section */}
      <Card>
        <CardHeader
          title="Pricing Configuration"
          description="Configure rental pricing. Changes create a new pricing record; existing rentals keep their original pricing."
        />
        {isLoading ? (
          <CardContent>
            <div className="flex items-center justify-center py-12">
              <Spinner size="lg" />
            </div>
          </CardContent>
        ) : error ? (
          <CardContent>
            <div className="text-center py-8">
              <p className="text-[var(--color-error)] mb-4">{error}</p>
              <Button variant="outline" onClick={fetchPricing} leftIcon={<RefreshCw className="w-4 h-4" />}>
                Retry
              </Button>
            </div>
          </CardContent>
        ) : (
          <>
            <CardContent>
              <form id="pricing-form" onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <Input
                    {...form.register('unlockFee')}
                    label="Unlock Fee (CNY)"
                    placeholder="1.00"
                    type="number"
                    step="0.01"
                    min="0"
                    error={form.formState.errors.unlockFee?.message}
                  />
                  <Input
                    {...form.register('pricePerMinute')}
                    label="Price Per Minute (CNY)"
                    placeholder="0.1000"
                    type="number"
                    step="0.0001"
                    min="0"
                    error={form.formState.errors.pricePerMinute?.message}
                  />
                  <Input
                    {...form.register('maximumDailyFee')}
                    label="Maximum Daily Fee (CNY)"
                    placeholder="20.00"
                    type="number"
                    step="0.01"
                    min="0"
                    error={form.formState.errors.maximumDailyFee?.message}
                  />
                </div>

                {pricing && (
                  <div className="p-4 bg-[var(--color-card-bg)] rounded-lg border border-[var(--color-border)]">
                    <h4 className="text-sm font-semibold text-[var(--color-primary-text)] mb-3">Current Active Pricing</h4>
                    <div className="grid grid-cols-3 gap-4 text-sm">
                      <div>
                        <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Unlock Fee</p>
                        <p className="font-medium">{pricing.unlockFee.toFixed(2)} CNY</p>
                      </div>
                      <div>
                        <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Price Per Minute</p>
                        <p className="font-medium">{pricing.pricePerMinute.toFixed(4)} CNY</p>
                      </div>
                      <div>
                        <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Max Daily Fee</p>
                        <p className="font-medium">{pricing.maximumDailyFee ? `${pricing.maximumDailyFee.toFixed(2)} CNY` : 'Unlimited'}</p>
                      </div>
                    </div>
                    <div className="mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-tertiary-text)]">
                      Last updated: {new Date(pricing.updatedAt).toLocaleString()}
                    </div>
                  </div>
                )}
              </form>
            </CardContent>
            <CardFooter>
              <Button type="submit" form="pricing-form" isLoading={form.formState.isSubmitting} leftIcon={<Save className="w-4 h-4" />}>
                Save Changes
              </Button>
            </CardFooter>
          </>
        )}
      </Card>

      {/* System Info Section */}
      <Card>
        <CardHeader title="System Information" />
        <CardContent>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Logged in as</p>
                <p className="font-medium">{user?.name || 'Unknown'}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Role</p>
                <p className="font-medium capitalize">{user?.role?.toLowerCase() || 'Unknown'}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">Email</p>
                <p className="font-medium">{user?.email || 'Unknown'}</p>
              </div>
              <div>
                <p className="text-xs text-[var(--color-secondary-text)] uppercase tracking-wider mb-1">User ID</p>
                <p className="font-mono text-sm">{user?.id || 'Unknown'}</p>
              </div>
            </div>
            <div className="pt-4 border-t border-[var(--color-border)]">
              <h4 className="text-sm font-semibold text-[var(--color-primary-text)] mb-3">API Information</h4>
              <div className="text-sm text-[var(--color-secondary-text)] space-y-1 font-mono">
                <p>Base URL: {import.meta.env.VITE_API_BASE_URL || 'https://erbsbackend-production.up.railway.app/api/v1'}</p>
                <p>Version: v1</p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Danger Zone */}
      <Card className="border-[var(--color-error)]/20">
        <CardHeader title="Danger Zone" description="Irreversible actions that affect the entire system." />
        <CardContent>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-[var(--color-error-light)] rounded-lg border border-[var(--color-error)]/20">
              <div>
                <p className="font-medium text-[var(--color-error)]">Clear All Data</p>
                <p className="text-sm text-[var(--color-secondary-text)]">This action cannot be undone. Requires backend implementation.</p>
              </div>
              <Button variant="outline" disabled className="text-[var(--color-error)] border-[var(--color-error)]">
                Not Available
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};