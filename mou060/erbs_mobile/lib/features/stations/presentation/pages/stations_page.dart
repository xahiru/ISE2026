import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../bicycles/presentation/providers/catalog_providers.dart';

class StationsPage extends ConsumerStatefulWidget {
  const StationsPage({super.key});

  @override
  ConsumerState<StationsPage> createState() => _StationsPageState();
}

class _StationsPageState extends ConsumerState<StationsPage> {
  final _searchController = TextEditingController();
  int _page = 1;

  StationCatalogQuery get _query =>
      StationCatalogQuery(page: _page, limit: 20, name: _searchController.text);

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final stations = ref.watch(stationsProvider(_query));

    return Scaffold(
      appBar: AppBar(title: const Text('Stations')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(EbrsSpacing.page),
            child: TextField(
              controller: _searchController,
              decoration: const InputDecoration(
                labelText: 'Search stations',
                prefixIcon: Icon(Icons.search),
              ),
              onSubmitted: (_) => setState(() => _page = 1),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () async {
                ref.invalidate(stationsProvider(_query));
                await ref.read(stationsProvider(_query).future);
              },
              child: stations.when(
                data: (page) {
                  if (page.items.isEmpty) {
                    return ListView(
                      children: const [
                        SizedBox(height: EbrsSpacing.xxl),
                        Icon(
                          Icons.location_off_outlined,
                          size: 56,
                          color: EbrsColors.placeholder,
                        ),
                        SizedBox(height: EbrsSpacing.lg),
                        Center(child: Text('No stations found')),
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
                      final station = page.items[index];
                      return Card(
                        child: InkWell(
                          borderRadius: BorderRadius.circular(EbrsRadius.large),
                          onTap: () =>
                              context.push(AppRoutes.stationDetail(station.id)),
                          child: Padding(
                            padding: const EdgeInsets.all(EbrsSpacing.md),
                            child: Row(
                              children: [
                                ClipRRect(
                                  borderRadius: BorderRadius.circular(
                                    EbrsRadius.small,
                                  ),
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
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        station.name,
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleLarge,
                                      ),
                                      const SizedBox(height: EbrsSpacing.xs),
                                      Text(
                                        station.address,
                                        maxLines: 2,
                                        overflow: TextOverflow.ellipsis,
                                        style: Theme.of(context)
                                            .textTheme
                                            .bodyMedium,
                                      ),
                                      if (station.latitude != null &&
                                          station.longitude != null) ...[
                                        const SizedBox(height: EbrsSpacing.sm),
                                        Text(
                                          '${station.latitude!.toStringAsFixed(5)}, '
                                          '${station.longitude!.toStringAsFixed(5)}',
                                          style: Theme.of(context)
                                              .textTheme
                                              .labelMedium,
                                        ),
                                      ],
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
                    onPressed: () => ref.invalidate(stationsProvider(_query)),
                    child: const Text('Could not load stations. Retry'),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
