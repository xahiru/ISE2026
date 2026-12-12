import 'package:erbs_mobile/app/app_providers.dart';
import 'package:erbs_mobile/features/bicycles/domain/bicycle.dart';
import 'package:erbs_mobile/features/bicycles/domain/catalog_repository.dart';
import 'package:erbs_mobile/features/bicycles/presentation/pages/bicycle_catalog_page.dart';
import 'package:erbs_mobile/features/bicycles/presentation/pages/bicycle_detail_page.dart';
import 'package:erbs_mobile/features/bicycles/presentation/providers/catalog_providers.dart';
import 'package:erbs_mobile/features/stations/domain/station.dart';
import 'package:erbs_mobile/features/stations/presentation/pages/stations_page.dart';
import 'package:erbs_mobile/shared/models/pagination.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

void main() {
  testWidgets('bicycle catalogue loads the next backend page', (tester) async {
    final repository = _PagedCatalogRepository();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [catalogRepositoryProvider.overrideWithValue(repository)],
        child: const MaterialApp(home: BicycleCatalogPage()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('EB-001'), findsOneWidget);
    expect(find.text('Page 1 of 2'), findsOneWidget);

    await tester.ensureVisible(find.byTooltip('Next page'));
    await tester.tap(find.byTooltip('Next page'));
    await tester.pumpAndSettle();

    expect(find.text('EB-002'), findsOneWidget);
    expect(repository.bicyclePages, [1, 2]);
  });

  testWidgets('station catalogue loads the next backend page', (tester) async {
    final repository = _PagedCatalogRepository();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [catalogRepositoryProvider.overrideWithValue(repository)],
        child: const MaterialApp(home: StationsPage()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Station 1'), findsOneWidget);
    expect(find.text('Page 1 of 2'), findsOneWidget);

    await tester.ensureVisible(find.byTooltip('Next page'));
    await tester.tap(find.byTooltip('Next page'));
    await tester.pumpAndSettle();

    expect(find.text('Station 2'), findsOneWidget);
    expect(repository.stationPages, [1, 2]);
  });

  testWidgets('available bicycle CTA opens QR scanning', (tester) async {
    final router = GoRouter(
      initialLocation: '/bicycles/bicycle-1',
      routes: [
        GoRoute(
          path: '/bicycles/:id',
          builder: (context, state) =>
              BicycleDetailPage(bicycleId: state.pathParameters['id']!),
        ),
        GoRoute(
          path: '/scan',
          builder: (context, state) =>
              const Scaffold(body: Text('QR scanner screen')),
        ),
      ],
    );

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          bicycleProvider.overrideWith(
            (ref, id) async => _bicycle(id, 'EB-001'),
          ),
        ],
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.pumpAndSettle();

    await tester.drag(find.byType(ListView), const Offset(0, -1200));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Scan QR to rent'));
    await tester.pumpAndSettle();

    expect(find.text('QR scanner screen'), findsOneWidget);
    router.dispose();
  });
}

Bicycle _bicycle(String id, String code) => Bicycle(
  id: id,
  bicycleCode: code,
  bicycleType: 'classic',
  batteryLevel: 90,
  status: 'AVAILABLE',
  stationId: 'station-1',
  station: null,
  createdAt: '2026-12-01T00:00:00.000Z',
  updatedAt: '2026-12-01T00:00:00.000Z',
);

class _PagedCatalogRepository implements CatalogRepository {
  final bicyclePages = <int>[];
  final stationPages = <int>[];

  @override
  Future<BicyclePage> getAvailableBicycles({
    int page = 1,
    int limit = 20,
    String? stationId,
    int? minBattery,
    String? search,
  }) async {
    bicyclePages.add(page);
    return BicyclePage(
      items: [
        _bicycle('bicycle-$page', 'EB-${page.toString().padLeft(3, '0')}'),
      ],
      pagination: Pagination(page: page, limit: limit, total: 2, totalPages: 2),
    );
  }

  @override
  Future<Bicycle> getBicycle(String id) async => throw UnimplementedError();

  @override
  Future<StationPage> getStations({
    int page = 1,
    int limit = 20,
    String? name,
  }) async {
    stationPages.add(page);
    return StationPage(
      items: [
        Station(
          id: 'station-$page',
          name: 'Station $page',
          address: 'Address $page',
          latitude: null,
          longitude: null,
          createdAt: '2026-12-01T00:00:00.000Z',
          updatedAt: '2026-12-01T00:00:00.000Z',
        ),
      ],
      pagination: Pagination(page: page, limit: limit, total: 2, totalPages: 2),
    );
  }

  @override
  Future<Station> getStation(String id) async => throw UnimplementedError();
}
