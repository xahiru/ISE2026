import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/app_theme.dart';
import '../../../../core/widgets/ebrs_primary_button.dart';
import '../providers/catalog_providers.dart';

class BicycleDetailPage extends ConsumerWidget {
  const BicycleDetailPage({required this.bicycleId, super.key});

  final String bicycleId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final bicycle = ref.watch(bicycleProvider(bicycleId));

    return Scaffold(
      appBar: AppBar(
        title: const Text('Bicycle details'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: EbrsSpacing.page),
            child: Center(
              child: bicycle.when(
                data: (item) => Chip(
                  label: Text(item.bicycleCode),
                  backgroundColor: EbrsColors.white,
                  side: const BorderSide(color: EbrsColors.border),
                ),
                loading: () => const SizedBox.shrink(),
                error: (_, _) => const SizedBox.shrink(),
              ),
            ),
          ),
        ],
      ),
      body: bicycle.when(
        data: (item) => ListView(
          padding: const EdgeInsets.all(EbrsSpacing.page),
          children: [
            Card(
              child: ClipRRect(
                borderRadius: BorderRadius.circular(EbrsRadius.large),
                child: AspectRatio(
                  aspectRatio: 16 / 10,
                  child: Image.asset(
                    _bicycleAsset(item.bicycleType),
                    fit: BoxFit.cover,
                  ),
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.lg),
            Text(
              item.bicycleCode,
              style: Theme.of(context).textTheme.headlineLarge,
            ),
            const SizedBox(height: EbrsSpacing.xs),
            Text(
              '${item.bicycleType[0].toUpperCase()}${item.bicycleType.substring(1)} electric bicycle',
              style: Theme.of(context).textTheme.bodyLarge,
            ),
            const SizedBox(height: EbrsSpacing.lg),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(EbrsSpacing.lg),
                child: Column(
                  children: [
                    _DetailRow(
                      icon: Icons.battery_full,
                      label: 'Battery',
                      value: '${item.batteryLevel}%',
                    ),
                    const Divider(height: EbrsSpacing.xl),
                    _DetailRow(
                      icon: Icons.location_on_outlined,
                      label: 'Station',
                      value: item.station?.name ?? 'Not assigned',
                    ),
                    const Divider(height: EbrsSpacing.xl),
                    _DetailRow(
                      icon: Icons.info_outline,
                      label: 'Status',
                      value: item.status,
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.xl),
            EbrsPrimaryButton(
              onPressed: item.status == 'AVAILABLE'
                  ? () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text(
                            'QR rental confirmation will be available in the next phase.',
                          ),
                        ),
                      );
                    }
                  : null,
              child: Text(
                item.status == 'AVAILABLE'
                    ? 'Rent this bicycle'
                    : 'Currently unavailable',
              ),
            ),
          ],
        ),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stack) => Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Could not load bicycle details'),
              TextButton(
                onPressed: () => ref.invalidate(bicycleProvider(bicycleId)),
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _bicycleAsset(String type) => switch (type) {
    'premium' => 'assets/bicycles/Premium_e-bike.jpeg',
    'compact' => 'assets/bicycles/Compact_e-bike.jpeg',
    'city' => 'assets/bicycles/City_e-bike.jpeg',
    _ => 'assets/bicycles/Classic_e-bike.jpeg',
  };
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, color: EbrsColors.primaryPurple),
        const SizedBox(width: EbrsSpacing.md),
        Expanded(
          child: Text(label, style: Theme.of(context).textTheme.bodyMedium),
        ),
        Text(value, style: Theme.of(context).textTheme.titleLarge),
      ],
    );
  }
}
