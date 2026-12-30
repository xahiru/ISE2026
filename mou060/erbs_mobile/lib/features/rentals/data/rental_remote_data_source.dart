import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../../../shared/models/pagination.dart';
import '../domain/rental.dart';
import '../domain/rental_repository.dart';

class RentalRemoteDataSource implements RentalRepository {
  const RentalRemoteDataSource(this._dio);

  final Dio _dio;

  @override
  Future<RentalPreview> scanBicycle(String qrCode) async {
    try {
      final response = await _dio.post<dynamic>(
        '/rentals/scan',
        data: {'qrCode': qrCode},
      );
      final data = _map(_map(response.data)['data']);
      return RentalPreview.fromJson(data);
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<Rental> startRental(String qrCode) async {
    try {
      final response = await _dio.post<dynamic>(
        '/rentals/start',
        data: {'qrCode': qrCode},
      );
      final data = _map(_map(response.data)['data']);
      return Rental.fromJson(_map(data['rental']));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<Rental?> getActiveRental() async {
    try {
      final response = await _dio.get<dynamic>('/rentals/active');
      final data = _map(_map(response.data)['data']);
      final rental = data['rental'];
      return rental == null ? null : Rental.fromJson(_map(rental));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  }) async {
    try {
      final response = await _dio.get<dynamic>(
        '/rentals/history',
        queryParameters: {
          'page': page,
          'limit': limit,
          'status': ?status,
        },
      );
      final data = _map(_map(response.data)['data']);
      final rentals = (data['rentals'] as List)
          .map((item) => Rental.fromJson(_map(item)))
          .toList(growable: false);
      return RentalHistoryPage(
        rentals: rentals,
        pagination: Pagination.fromJson(_map(data['pagination'])),
      );
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<RentalEndResult> endRental(String rentalId) async {
    try {
      final response = await _dio.post<dynamic>('/rentals/$rentalId/end');
      final data = _map(_map(response.data)['data']);
      return RentalEndResult(
        rental: Rental.fromJson(_map(data['rental'])),
        payment: data['payment'] == null
            ? null
            : RentalPayment.fromJson(_map(data['payment'])),
      );
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  Map<String, dynamic> _map(Object? value) {
    if (value is Map) {
      return value.map((key, item) => MapEntry(key.toString(), item));
    }
    throw const ApiException(
      message: 'The server returned an unexpected rental response.',
      code: 'INVALID_RENTAL_RESPONSE',
    );
  }
}
