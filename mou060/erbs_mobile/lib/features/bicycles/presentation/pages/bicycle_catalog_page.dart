import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../providers/catalog_providers.dart';

class BicycleCatalogPage extends ConsumerStatefulWidget {
  const BicycleCatalogPage({super.key});

  @override
  ConsumerState<BicycleCatalogPage> createState() => _BicycleCatalogPageState();
}

class _BicycleCatalogPageState extends ConsumerState<BicycleCatalogPage> {
  final _searchController = TextEditingController();
  int _minBattery = 0;
  int _page = 1;

  BicycleCatalogQuery get _query => BicycleCatalogQuery(
    page: _page,
    limit: 20,
    minBattery: _minBattery == 0 ? null : _minBattery,
    search: _searchController.text,
  );

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final bicycles = ref.watch(availableBicyclesProvider(_query));

    return Scaffold(
      appBar: AppBar(title: const Text('Available bicycles')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(EbrsSpacing.page),
            child: TextField(
              controller: _searchController,
              decoration: const InputDecoration(
                labelText: 'Search by bicycle code',
                prefixIcon: Icon(Icons.search),
              ),
              onSubmitted: (_) => setState(() => _page = 1),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: EbrsSpacing.page),
            child: SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 0, label: Text('Any')),
                ButtonSegment(value: 50, label: Text('50%+')),
                ButtonSegment(value: 80, label: Text('80%+')),
              ],
              selected: {_minBattery},
              onSelectionChanged: (value) {
                setState(() {
                  _minBattery = value.first;
                  _page = 1;
                });
              },
            ),
          ),
          const SizedBox(height: EbrsSpacing.md),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () async {
                ref.invalidate(availableBicyclesProvider(_query));
                await ref.read(availableBicyclesProvider(_query).future);
              },
              child: bicycles.when(
                data: (page) {
                  if (page.items.isEmpty) {
                    return ListView(
                      children: const [
                        SizedBox(height: EbrsSpacing.xxl),
                        Icon(
                          Icons.pedal_bike,
                          size: 56,
                          color: EbrsColors.placeholder,
                        ),
                        SizedBox(height: EbrsSpacing.lg),
                        Center(child: Text('No available bicycles found')),
                      ],
                    );
                  }
                  return ListView.separated(
                    padding: const EdgeInsets.fromLTRB(
                      EbrsSpacing.page,
                      0,
                      EbrsSpacing.page,
                      EbrsSpacing.xl,
                    ),
                    itemCount:
                        page.items.length +
                        (page.pagination.totalPages > 1 ? 1 : 0),
                    separatorBuilder: (_, _) =>
                        const SizedBox(height: EbrsSpacing.md),
                    itemBuilder: (context, index) {
                      if (index == page.items.length) {
                        return Padding(
                          padding: const EdgeInsets.symmetric(
                            vertical: EbrsSpacing.md,
                          ),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              IconButton(
                                tooltip: 'Previous page',
                                onPressed: page.pagination.page > 1
                                    ? () => setState(
                                        () => _page = page.pagination.page - 1,
                                      )
                                    : null,
                                icon: const Icon(Icons.chevron_left),
                              ),
                              Text(
                                'Page ${page.pagination.page} '
                                'of ${page.pagination.totalPages}',
                              ),
                              IconButton(
                                tooltip: 'Next page',
                                onPressed:
                                    page.pagination.page <
                                        page.pagination.totalPages
                                    ? () => setState(
                                        () => _page = page.pagination.page + 1,
                                      )
                                    : null,
                                icon: const Icon(Icons.chevron_right),
                              ),
                            ],
                          ),
                        );
                      }
                      final bicycle = page.items[index];
                      return Card(
                        child: InkWell(
                          borderRadius: BorderRadius.circular(EbrsRadius.large),
                          onTap: () =>
                              context.push(AppRoutes.bicycleDetail(bicycle.id)),
                          child: Padding(
                            padding: const EdgeInsets.all(EbrsSpacing.md),
                            child: Row(
                              children: [
                                ClipRRect(
                                  borderRadius: BorderRadius.circular(
                                    EbrsRadius.small,
                                  ),
                                  child: Image.asset(
                                    _bicycleAsset(bicycle.bicycleType),
                                    width: 112,
                                    height: 112,
                                    fit: BoxFit.cover,
                                  ),
                                ),
                                const SizedBox(width: EbrsSpacing.md),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        bicycle.bicycleCode,
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleLarge,
                                      ),
                                      const SizedBox(height: EbrsSpacing.xs),
                                      Text(
                                        '${bicycle.bicycleType[0].toUpperCase()}${bicycle.bicycleType.substring(1)}',
                                        style: Theme.of(context)
                                            .textTheme
                                            .bodyMedium,
                                      ),
                                      const SizedBox(height: EbrsSpacing.sm),
                                      Text('Battery ${bicycle.batteryLevel}%'),
                                      if (bicycle.station != null)
                                        Text(
                                          bicycle.station!.name,
                                          style: Theme.of(context)
                                              .textTheme
                                              .bodyMedium,
                                        ),
                                    ],
                                  ),
                                ),
                                const Icon(Icons.chevron_right),
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  );
                },
                loading: () => const Center(child: CircularProgressIndicator()),
                error: (error, stack) => Center(
                  child: TextButton(
                    onPressed: () =>
                        ref.invalidate(availableBicyclesProvider(_query)),
                    child: const Text('Could not load bicycles. Retry'),
                  ),
                ),
              ),
            ),
          ),
        ],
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
