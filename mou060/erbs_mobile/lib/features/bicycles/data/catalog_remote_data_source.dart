import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../../../shared/models/pagination.dart';
import '../../stations/domain/station.dart';
import '../domain/bicycle.dart';
import '../domain/catalog_repository.dart';

class CatalogRemoteDataSource implements CatalogRepository {
  const CatalogRemoteDataSource(this._dio);

  final Dio _dio;

  @override
  Future<BicyclePage> getAvailableBicycles({
    int page = 1,
    int limit = 20,
    String? stationId,
    int? minBattery,
    String? search,
  }) async {
    try {
      final response = await _dio.get<dynamic>(
        '/bicycles/available',
        queryParameters: {
          'page': page,
          'limit': limit,
          'stationId': ?stationId,
          'minBattery': ?minBattery,
          'search': ?(search != null && search.trim().isNotEmpty
              ? search.trim()
              : null),
        },
      );
      final body = _map(response.data);
      final data = _map(body['data']);
      final bicycles = (data['bicycles'] as List)
          .map((item) => Bicycle.fromJson(_map(item)))
          .toList(growable: false);
      return BicyclePage(
        items: bicycles,
        pagination: Pagination.fromJson(_map(data['pagination'])),
      );
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<Bicycle> getBicycle(String id) async {
    try {
      final response = await _dio.get<dynamic>('/bicycles/$id');
      final body = _map(response.data);
      final data = _map(body['data']);
      return Bicycle.fromJson(_map(data['bicycle']));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<StationPage> getStations({
    int page = 1,
    int limit = 20,
    String? name,
  }) async {
    try {
      final response = await _dio.get<dynamic>(
        '/stations',
        queryParameters: {
          'page': page,
          'limit': limit,
          if (name != null && name.trim().isNotEmpty) 'name': name.trim(),
        },
      );
      final body = _map(response.data);
      final data = _map(body['data']);
      final stations = (data['stations'] as List)
          .map((item) => Station.fromJson(_map(item)))
          .toList(growable: false);
      return StationPage(
        items: stations,
        pagination: Pagination.fromJson(_map(data['pagination'])),
      );
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<Station> getStation(String id) async {
    try {
      final response = await _dio.get<dynamic>('/stations/$id');
      final body = _map(response.data);
      final data = _map(body['data']);
      return Station.fromJson(_map(data['station']));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  Map<String, dynamic> _map(Object? value) {
    if (value is Map) {
      return value.map((key, item) => MapEntry(key.toString(), item));
    }
    throw const ApiException(
      message: 'The server returned an unexpected catalog response.',
      code: 'INVALID_CATALOG_RESPONSE',
    );
  }
}
