import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/app_providers.dart';
import '../../../stations/domain/station.dart';
import '../../domain/bicycle.dart';
import '../../domain/catalog_repository.dart';

class BicycleCatalogQuery {
  const BicycleCatalogQuery({
    this.page = 1,
    this.limit = 20,
    this.stationId,
    this.minBattery,
    this.search,
  });

  final int page;
  final int limit;
  final String? stationId;
  final int? minBattery;
  final String? search;

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is BicycleCatalogQuery &&
          page == other.page &&
          limit == other.limit &&
          stationId == other.stationId &&
          minBattery == other.minBattery &&
          search == other.search;

  @override
  int get hashCode => Object.hash(page, limit, stationId, minBattery, search);
}

final availableBicyclesProvider = FutureProvider.autoDispose
    .family<BicyclePage, BicycleCatalogQuery>((ref, query) {
      return ref
          .watch(catalogRepositoryProvider)
          .getAvailableBicycles(
            page: query.page,
            limit: query.limit,
            stationId: query.stationId,
            minBattery: query.minBattery,
            search: query.search,
          );
    });

final bicycleProvider = FutureProvider.autoDispose.family<Bicycle, String>((
  ref,
  id,
) {
  return ref.watch(catalogRepositoryProvider).getBicycle(id);
});

class StationCatalogQuery {
  const StationCatalogQuery({this.page = 1, this.limit = 20, this.name});

  final int page;
  final int limit;
  final String? name;

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is StationCatalogQuery &&
          page == other.page &&
          limit == other.limit &&
          name == other.name;

  @override
  int get hashCode => Object.hash(page, limit, name);
}

final stationsProvider = FutureProvider.autoDispose
    .family<StationPage, StationCatalogQuery>((ref, query) {
      return ref
          .watch(catalogRepositoryProvider)
          .getStations(page: query.page, limit: query.limit, name: query.name);
    });

final stationProvider = FutureProvider.autoDispose.family<Station, String>((
  ref,
  id,
) {
  return ref.watch(catalogRepositoryProvider).getStation(id);
});
