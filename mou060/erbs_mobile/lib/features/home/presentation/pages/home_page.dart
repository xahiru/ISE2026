import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../../../core/widgets/ebrs_primary_button.dart';
import '../../../authentication/presentation/providers/auth_session_provider.dart';
import '../../../bicycles/presentation/providers/catalog_providers.dart';
import '../../../rentals/domain/rental.dart';
import '../../../rentals/presentation/providers/rental_providers.dart';

class HomePage extends ConsumerWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    const bicycleQuery = BicycleCatalogQuery(page: 1, limit: 6);
    const stationQuery = StationCatalogQuery(page: 1, limit: 4);
    final bicycles = ref.watch(availableBicyclesProvider(bicycleQuery));
    final stations = ref.watch(stationsProvider(stationQuery));
    final activeRental = ref.watch(activeRentalProvider);
    final session = ref.watch(authSessionProvider);
    final firstName = (session.user?.name ?? '').trim().split(' ').first;

    return Scaffold(
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: () async {
            ref.invalidate(availableBicyclesProvider(bicycleQuery));
            ref.invalidate(stationsProvider(stationQuery));
            ref.invalidate(activeRentalProvider);
            await Future.wait([
              ref.read(availableBicyclesProvider(bicycleQuery).future),
              ref.read(stationsProvider(stationQuery).future),
              ref.read(activeRentalProvider.future),
            ]);
          },
          child: ListView(
            padding: const EdgeInsets.only(bottom: EbrsSpacing.xl),
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(
                  EbrsSpacing.page,
                  EbrsSpacing.lg,
                  EbrsSpacing.page,
                  EbrsSpacing.md,
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.location_on,
                      color: EbrsColors.primaryPink,
                    ),
                    const SizedBox(width: EbrsSpacing.xs),
                    const Expanded(
                      child: Text(
                        'EBRS stations',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                    CircleAvatar(
                      radius: 22,
                      backgroundColor: EbrsColors.purpleTint,
                      child: Text(
                        firstName.isEmpty
                            ? 'EB'
                            : firstName.substring(0, 1).toUpperCase(),
                        style: const TextStyle(
                          color: EbrsColors.primaryPurple,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Container(
                height: 224,
                margin: const EdgeInsets.symmetric(
                  horizontal: EbrsSpacing.page,
                ),
                decoration: BoxDecoration(
                  color: EbrsColors.white,
                  borderRadius: BorderRadius.circular(EbrsRadius.large),
                  border: Border.all(color: EbrsColors.border),
                  image: const DecorationImage(
                    image: AssetImage('assets/backgrounds/background_hero.png'),
                    fit: BoxFit.cover,
                  ),
                ),
                alignment: Alignment.bottomLeft,
                padding: const EdgeInsets.all(EbrsSpacing.lg),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      firstName.isEmpty ? 'Hello!' : 'Hello, $firstName!',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: EbrsSpacing.xs),
                    Text(
                      'Ride green, live better',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(
                  EbrsSpacing.page,
                  EbrsSpacing.lg,
                  EbrsSpacing.page,
                  EbrsSpacing.page,
                ),
                child: EbrsPrimaryButton(
                  onPressed: () => context.go(AppRoutes.scan),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.qr_code_scanner),
                      SizedBox(width: EbrsSpacing.sm),
                      Text('Scan QR to ride'),
                    ],
                  ),
                ),
              ),
              activeRental.when(
                data: (rental) => rental == null
                    ? const SizedBox.shrink()
                    : Padding(
                        padding: const EdgeInsets.fromLTRB(
                          EbrsSpacing.page,
                          0,
                          EbrsSpacing.page,
                          EbrsSpacing.lg,
                        ),
                        child: _ActiveRentalCard(
                          rental: rental,
                          onTap: () =>
                              context.go(AppRoutes.activeRental, extra: rental),
                        ),
                      ),
                loading: () => const SizedBox.shrink(),
                error: (error, stack) => _SectionError(
                  message: 'Could not check your active rental.',
                  detail: _errorDetail(error),
                  onRetry: () => ref.invalidate(activeRentalProvider),
                ),
              ),
              _sectionHeader(
                context,
                'Nearby stations',
                onSeeAll: () => context.go(AppRoutes.stations),
              ),
              stations.when(
                data: (page) {
                  if (page.items.isEmpty) {
                    return const _EmptySection(
                      message: 'No stations are available.',
                    );
                  }
                  return Column(
                    children: page.items
                        .take(3)
                        .map(
                          (station) => Padding(
                            padding: const EdgeInsets.fromLTRB(
                              EbrsSpacing.page,
                              0,
                              EbrsSpacing.page,
                              EbrsSpacing.md,
                            ),
                            child: _StationCard(
                              name: station.name,
                              address: station.address,
                              onTap: () => context.push(
                                AppRoutes.stationDetail(station.id),
                              ),
                            ),
                          ),
                        )
                        .toList(),
                  );
                },
                loading: () => const Padding(
                  padding: EdgeInsets.all(EbrsSpacing.xl),
                  child: Center(child: CircularProgressIndicator()),
                ),
                error: (error, stack) => _SectionError(
                  message: 'Could not load stations.',
                  detail: _errorDetail(error),
                  onRetry: () => ref.invalidate(stationsProvider(stationQuery)),
                ),
              ),
              _sectionHeader(
                context,
                'Available bicycles',
                onSeeAll: () => context.push(AppRoutes.bicycles),
              ),
              bicycles.when(
                data: (page) {
                  if (page.items.isEmpty) {
                    return const _EmptySection(
                      message: 'No available bicycles right now.',
                    );
                  }
                  return Column(
                    children: page.items
                        .take(4)
                        .map(
                          (bicycle) => Padding(
                            padding: const EdgeInsets.fromLTRB(
                              EbrsSpacing.page,
                              0,
                              EbrsSpacing.page,
                              EbrsSpacing.md,
                            ),
                            child: _BicycleCard(
                              bicycleId: bicycle.id,
                              code: bicycle.bicycleCode,
                              type: bicycle.bicycleType,
                              battery: bicycle.batteryLevel,
                              stationName: bicycle.station?.name,
                              onTap: () => context.push(
                                AppRoutes.bicycleDetail(bicycle.id),
                              ),
                            ),
                          ),
                        )
                        .toList(),
                  );
                },
                loading: () => const Padding(
                  padding: EdgeInsets.all(EbrsSpacing.xl),
                  child: Center(child: CircularProgressIndicator()),
                ),
                error: (error, stack) => _SectionError(
                  message: 'Could not load bicycles.',
                  detail: _errorDetail(error),
                  onRetry: () =>
                      ref.invalidate(availableBicyclesProvider(bicycleQuery)),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _errorDetail(Object error) {
    if (error is ApiException) {
      final statusCode = error.statusCode;
      return statusCode == null
          ? error.message
          : 'HTTP $statusCode: ${error.message}';
    }
    return 'The server returned an unexpected response. Please try again.';
  }

  Widget _sectionHeader(
    BuildContext context,
    String title, {
    required VoidCallback onSeeAll,
  }) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        EbrsSpacing.page,
        EbrsSpacing.lg,
        EbrsSpacing.page,
        EbrsSpacing.md,
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              title,
              style: Theme.of(context).textTheme.headlineMedium,
            ),
          ),
          TextButton(onPressed: onSeeAll, child: const Text('See all')),
        ],
      ),
    );
  }
}

class _ActiveRentalCard extends StatelessWidget {
  const _ActiveRentalCard({required this.rental, required this.onTap});

  final Rental rental;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: EbrsColors.purpleTint,
      child: ListTile(
        leading: const CircleAvatar(
          backgroundColor: EbrsColors.white,
          child: Icon(Icons.pedal_bike, color: EbrsColors.primaryPurple),
        ),
        title: Text('Active ride · ${rental.bicycleCode}'),
        subtitle: Text(rental.stationName ?? 'Station not provided'),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}

class _StationCard extends StatelessWidget {
  const _StationCard({
    required this.name,
    required this.address,
    required this.onTap,
  });

  final String name;
  final String address;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(EbrsRadius.large),
        child: Padding(
          padding: const EdgeInsets.all(EbrsSpacing.md),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(EbrsRadius.small),
                child: Image.asset(
                  'assets/stations/Station_default_image.jpeg',
                  width: 88,
                  height: 88,
                  fit: BoxFit.cover,
                ),
              ),
              const SizedBox(width: EbrsSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(name, style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: EbrsSpacing.xs),
                    Text(
                      address,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: EbrsColors.primaryPurple),
            ],
          ),
        ),
      ),
    );
  }
}

class _BicycleCard extends StatelessWidget {
  const _BicycleCard({
    required this.bicycleId,
    required this.code,
    required this.type,
    required this.battery,
    required this.stationName,
    required this.onTap,
  });

  final String bicycleId;
  final String code;
  final String type;
  final int battery;
  final String? stationName;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(EbrsRadius.large),
        child: Padding(
          padding: const EdgeInsets.all(EbrsSpacing.md),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(EbrsRadius.small),
                child: Image.asset(
                  _bicycleAsset(type),
                  width: 112,
                  height: 112,
                  fit: BoxFit.cover,
                ),
              ),
              const SizedBox(width: EbrsSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(code, style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: EbrsSpacing.xs),
                    Text(
                      '${type[0].toUpperCase()}${type.substring(1)} electric bicycle',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    if (stationName != null) ...[
                      const SizedBox(height: EbrsSpacing.xs),
                      Text(
                        stationName!,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                    const SizedBox(height: EbrsSpacing.sm),
                    Row(
                      children: [
                        const Icon(
                          Icons.battery_full,
                          size: 18,
                          color: EbrsColors.successText,
                        ),
                        const SizedBox(width: EbrsSpacing.xs),
                        Text('$battery%'),
                      ],
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: EbrsColors.primaryPurple),
            ],
          ),
        ),
      ),
    );
  }

  static String _bicycleAsset(String type) => switch (type) {
    'premium' => 'assets/bicycles/Premium_e-bike.jpeg',
    'compact' => 'assets/bicycles/Compact_e-bike.jpeg',
    'city' => 'assets/bicycles/City_e-bike.jpeg',
    _ => 'assets/bicycles/Classic_e-bike.jpeg',
  };
}

class _EmptySection extends StatelessWidget {
  const _EmptySection({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: EbrsSpacing.page,
        vertical: EbrsSpacing.lg,
      ),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(EbrsSpacing.xl),
          child: Text(message),
        ),
      ),
    );
  }
}

class _SectionError extends StatelessWidget {
  const _SectionError({
    required this.message,
    required this.detail,
    required this.onRetry,
  });

  final String message;
  final String detail;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: EbrsSpacing.page),
      child: Container(
        padding: const EdgeInsets.all(EbrsSpacing.lg),
        decoration: BoxDecoration(
          color: EbrsColors.errorBackground,
          borderRadius: BorderRadius.circular(EbrsRadius.large),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    message,
                    style: const TextStyle(color: EbrsColors.errorText),
                  ),
                  const SizedBox(height: EbrsSpacing.xs),
                  Text(
                    detail,
                    style: Theme.of(context).textTheme.bodySmall
                        ?.copyWith(color: EbrsColors.errorText),
                  ),
                ],
              ),
            ),
            TextButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    );
  }
}
