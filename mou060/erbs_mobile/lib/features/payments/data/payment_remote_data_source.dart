import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../../../shared/models/pagination.dart';
import '../domain/payment.dart';
import '../domain/payment_repository.dart';

class PaymentRemoteDataSource implements PaymentRepository {
  const PaymentRemoteDataSource(this._dio);

  final Dio _dio;

  @override
  Future<PaymentIntentDetails> createPaymentIntent(String rentalId) async {
    try {
      final response = await _dio.post<dynamic>(
        '/payments/$rentalId/intent',
        data: <String, dynamic>{},
      );
      final data = _map(_map(response.data)['data']);
      return PaymentIntentDetails.fromJson(data);
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<Payment> getPaymentStatus(String rentalId) async {
    try {
      final response = await _dio.get<dynamic>('/payments/$rentalId/status');
      final data = _map(_map(response.data)['data']);
      return Payment.fromJson(_map(data['payment']));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<PaymentHistoryResult> getPaymentHistory({
    int page = 1,
    int limit = 20,
    String? paymentStatus,
  }) async {
    try {
      final response = await _dio.get<dynamic>(
        '/payments/history',
        queryParameters: {
          'page': page,
          'limit': limit,
          'paymentStatus': ?paymentStatus,
        },
      );
      final data = _map(_map(response.data)['data']);
      final payments = (data['payments'] as List)
          .map((item) => Payment.fromJson(_map(item)))
          .toList(growable: false);
      return PaymentHistoryResult(
        payments: payments,
        pagination: Pagination.fromJson(_map(data['pagination'])),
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
      message: 'The server returned an unexpected payment response.',
      code: 'INVALID_PAYMENT_RESPONSE',
    );
  }
}
