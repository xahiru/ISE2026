import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/features/payments/data/payment_remote_data_source.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'creates an intent with an empty body and parses mobile-safe data',
    () async {
      final adapter = _JsonAdapter({
        'success': true,
        'data': {
          'paymentId': 'payment-1',
          'clientSecret': 'pi_test_secret',
          'publishableKey': 'pk_test_example',
          'amount': 9.5,
          'currency': 'cny',
          'status': 'PENDING',
        },
      });
      final repository = _repository(adapter);

      final intent = await repository.createPaymentIntent('rental-1');

      expect(adapter.request?.method, 'POST');
      expect(adapter.request?.path, '/payments/rental-1/intent');
      expect(adapter.request?.data, isEmpty);
      expect(intent.paymentId, 'payment-1');
      expect(intent.amount, 9.5);
      expect(intent.currency, 'cny');
    },
  );

  test('reads authoritative rental payment status', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {
        'payment': {
          'paymentId': 'payment-1',
          'rentalId': 'rental-1',
          'amount': 9.5,
          'currency': 'cny',
          'paymentMethod': 'STRIPE',
          'paymentStatus': 'PAID',
          'paidAt': '2026-12-08T05:30:00.000Z',
          'createdAt': '2026-12-08T05:15:00.000Z',
        },
      },
    });
    final repository = _repository(adapter);

    final payment = await repository.getPaymentStatus('rental-1');

    expect(adapter.request?.method, 'GET');
    expect(adapter.request?.path, '/payments/rental-1/status');
    expect(payment.id, 'payment-1');
    expect(payment.rentalId, 'rental-1');
    expect(payment.paymentStatus, 'PAID');
    expect(payment.paidAt, DateTime.parse('2026-12-08T05:30:00.000Z'));
  });

  test('requests filtered paginated payment history', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {
        'payments': [
          {
            'id': 'payment-1',
            'rentalId': 'rental-1',
            'amount': 9.5,
            'currency': 'cny',
            'paymentMethod': 'STRIPE',
            'paymentStatus': 'PENDING',
            'paidAt': null,
            'createdAt': '2026-12-08T05:15:00.000Z',
            'rental': {
              'id': 'rental-1',
              'status': 'COMPLETED',
              'startTime': '2026-12-08T05:00:00.000Z',
              'endTime': '2026-12-08T05:15:00.000Z',
              'bicycle': {'id': 'bike-1', 'bicycleCode': 'EB-1024'},
            },
          },
        ],
        'pagination': {'page': 2, 'limit': 1, 'total': 3, 'totalPages': 3},
      },
    });
    final repository = _repository(adapter);

    final history = await repository.getPaymentHistory(
      page: 2,
      limit: 1,
      paymentStatus: 'PENDING',
    );

    expect(adapter.request?.path, '/payments/history');
    expect(adapter.request?.queryParameters, {
      'page': 2,
      'limit': 1,
      'paymentStatus': 'PENDING',
    });
    expect(history.pagination.totalPages, 3);
    expect(history.payments.single.bicycleCode, 'EB-1024');
    expect(history.payments.single.paymentStatus, 'PENDING');
  });
}

PaymentRemoteDataSource _repository(_JsonAdapter adapter) {
  final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'))
    ..httpClientAdapter = adapter;
  return PaymentRemoteDataSource(dio);
}

class _JsonAdapter implements HttpClientAdapter {
  _JsonAdapter(this.body);

  final Map<String, Object?> body;
  RequestOptions? request;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    request = options;
    return ResponseBody.fromString(
      jsonEncode(body),
      200,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
