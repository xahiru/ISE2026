import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/widgets/ebrs_primary_button.dart';
import '../../../bicycles/presentation/providers/catalog_providers.dart';

class StationDetailPage extends ConsumerWidget {
  const StationDetailPage({required this.stationId, super.key});

  final String stationId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final station = ref.watch(stationProvider(stationId));
    final bicycles = ref.watch(
      availableBicyclesProvider(
        BicycleCatalogQuery(page: 1, limit: 20, stationId: stationId),
      ),
    );

    return Scaffold(
      appBar: AppBar(title: const Text('Station details')),
      body: station.when(
        data: (item) => ListView(
          padding: const EdgeInsets.all(EbrsSpacing.page),
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(EbrsRadius.large),
              child: AspectRatio(
                aspectRatio: 16 / 10,
                child: Image.asset(
                  'assets/stations/Station_default_image.jpeg',
                  fit: BoxFit.cover,
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.lg),
            Text(item.name, style: Theme.of(context).textTheme.headlineLarge),
            const SizedBox(height: EbrsSpacing.xs),
            Text(item.address, style: Theme.of(context).textTheme.bodyLarge),
            if (item.latitude != null && item.longitude != null) ...[
              const SizedBox(height: EbrsSpacing.sm),
              Text(
                'Coordinates: '
                '${item.latitude!.toStringAsFixed(5)}, '
                '${item.longitude!.toStringAsFixed(5)}',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ],
            const SizedBox(height: EbrsSpacing.xl),
            Text(
              'Available bicycles',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            const SizedBox(height: EbrsSpacing.md),
            bicycles.when(
              data: (page) {
                if (page.items.isEmpty) {
                  return const Card(
                    child: Padding(
                      padding: EdgeInsets.all(EbrsSpacing.lg),
                      child: Text('No available bicycles at this station'),
                    ),
                  );
                }
                return Column(
                  children: page.items
                      .map(
                        (bicycle) => Padding(
                          padding: const EdgeInsets.only(
                            bottom: EbrsSpacing.sm,
                          ),
                          child: Card(
                            child: ListTile(
                              leading: const Icon(
                                Icons.pedal_bike,
                                color: EbrsColors.primaryPink,
                              ),
                              title: Text(bicycle.bicycleCode),
                              subtitle: Text(
                                '${bicycle.batteryLevel}% battery',
                              ),
                              trailing: const Icon(Icons.chevron_right),
                              onTap: () => context.push(
                                AppRoutes.bicycleDetail(bicycle.id),
                              ),
                            ),
                          ),
                        ),
                      )
                      .toList(),
                );
              },
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (error, stack) =>
                  const Text('Could not load available bicycles.'),
            ),
            const SizedBox(height: EbrsSpacing.xl),
            EbrsPrimaryButton(
              onPressed: null,
              child: const Text('Map location unavailable'),
            ),
          ],
        ),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stack) => Center(
          child: TextButton(
            onPressed: () => ref.invalidate(stationProvider(stationId)),
            child: const Text('Could not load station. Retry'),
          ),
        ),
      ),
    );
  }
}
