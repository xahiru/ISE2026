import '../../../shared/models/pagination.dart';
import '../../stations/domain/station.dart';
import 'bicycle.dart';

class BicyclePage {
  const BicyclePage({required this.items, required this.pagination});

  final List<Bicycle> items;
  final Pagination pagination;
}

abstract interface class CatalogRepository {
  Future<BicyclePage> getAvailableBicycles({
    int page = 1,
    int limit = 20,
    String? stationId,
    int? minBattery,
    String? search,
  });

  Future<Bicycle> getBicycle(String id);

  Future<StationPage> getStations({int page = 1, int limit = 20, String? name});

  Future<Station> getStation(String id);
}

class StationPage {
  const StationPage({required this.items, required this.pagination});

  final List<Station> items;
  final Pagination pagination;
}
