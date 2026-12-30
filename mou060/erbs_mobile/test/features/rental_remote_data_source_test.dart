import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/features/rentals/data/rental_remote_data_source.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'posts supported QR tokens to preview without starting a rental',
    () async {
      final adapter = _JsonAdapter({
        'success': true,
        'data': {
          'bicycleId': 'bike-1',
          'bicycleCode': 'EB-1024',
          'batteryLevel': 88,
          'status': 'AVAILABLE',
          'station': {'id': 'station-1', 'name': 'Central Park'},
          'pricing': {
            'unlockFee': 2.0,
            'pricePerMinute': 0.5,
            'maximumDailyFee': 80.0,
          },
          'canStartRental': true,
        },
      });
      final repository = _repository(adapter);

      final preview = await repository.scanBicycle('A' * 43);

      expect(adapter.request?.method, 'POST');
      expect(adapter.request?.path, '/rentals/scan');
      expect(adapter.request?.data, {'qrCode': 'A' * 43});
      expect(preview.bicycleCode, 'EB-1024');
      expect(preview.stationName, 'Central Park');
      expect(preview.pricing?.unlockFee, 2.0);
      expect(preview.canStartRental, isTrue);
    },
  );

  test(
    'starts rental with the confirmed QR and backend response fields',
    () async {
      final qrCode = 'A' * 43;
      final adapter = _JsonAdapter({
        'success': true,
        'data': {
          'rental': {
            'id': 'rental-1',
            'bicycle': {'id': 'bike-1', 'bicycleCode': 'EB-1024'},
            'startTime': '2026-12-08T05:00:00.000Z',
            'status': 'ACTIVE',
          },
        },
      });
      final repository = _repository(adapter);

      final rental = await repository.startRental(qrCode);

      expect(adapter.request?.method, 'POST');
      expect(adapter.request?.path, '/rentals/start');
      expect(adapter.request?.data, {'qrCode': qrCode});
      expect(rental.id, 'rental-1');
      expect(rental.bicycleCode, 'EB-1024');
      expect(rental.status, 'ACTIVE');
      expect(rental.endTime, isNull);
    },
  );

  test('maps active rental response with nullable end fields', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {
        'rental': {
          'id': 'rental-1',
          'bicycle': {
            'id': 'bike-1',
            'bicycleCode': 'EB-1024',
            'station': {'id': 'station-1', 'name': 'Central Park'},
          },
          'startTime': '2026-12-08T05:00:00.000Z',
          'endTime': null,
          'durationMinutes': null,
          'totalFee': null,
          'status': 'ACTIVE',
          'payments': [],
        },
      },
    });
    final repository = _repository(adapter);

    final active = await repository.getActiveRental();

    expect(active?.id, 'rental-1');
    expect(active?.bicycleCode, 'EB-1024');
    expect(active?.stationName, 'Central Park');
    expect(active?.endTime, isNull);
    expect(active?.totalFee, isNull);
  });

  test('requests paginated rental history with the selected status', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {
        'rentals': [
          {
            'id': 'rental-1',
            'bicycle': {
              'id': 'bike-1',
              'bicycleCode': 'EB-1024',
              'station': {'id': 'station-1', 'name': 'Central Park'},
            },
            'startTime': '2026-12-08T05:00:00.000Z',
            'endTime': '2026-12-08T05:15:00.000Z',
            'durationMinutes': 15,
            'totalFee': 9.5,
            'status': 'COMPLETED',
            'payments': [
              {
                'id': 'payment-1',
                'amount': 9.5,
                'paymentMethod': 'STRIPE',
                'paymentStatus': 'PENDING',
                'paidAt': null,
                'createdAt': '2026-12-08T05:15:00.000Z',
              },
            ],
          },
        ],
        'pagination': {'page': 2, 'limit': 1, 'total': 3, 'totalPages': 3},
      },
    });
    final repository = _repository(adapter);

    final history = await repository.getRentalHistory(
      page: 2,
      limit: 1,
      status: 'COMPLETED',
    );

    expect(adapter.request?.method, 'GET');
    expect(adapter.request?.path, '/rentals/history');
    expect(adapter.request?.queryParameters, {
      'page': 2,
      'limit': 1,
      'status': 'COMPLETED',
    });
    expect(history.pagination.totalPages, 3);
    expect(history.rentals.single.totalFee, 9.5);
    expect(history.rentals.single.payments.single.paymentStatus, 'PENDING');
  });

  test('keeps the backend final fee separate from payment status', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {
        'rental': {
          'id': 'rental-1',
          'bicycle': {'id': 'bike-1', 'bicycleCode': 'EB-1024'},
          'startTime': '2026-12-08T05:00:00.000Z',
          'endTime': '2026-12-08T05:15:00.000Z',
          'durationMinutes': 15,
          'totalFee': 9.5,
          'status': 'COMPLETED',
          'payments': [],
        },
        'payment': {
          'id': 'payment-1',
          'amount': 9.5,
          'paymentMethod': 'SIMULATED',
          'paymentStatus': 'PENDING',
          'paidAt': null,
          'createdAt': '2026-12-08T05:15:00.000Z',
        },
      },
    });
    final repository = _repository(adapter);

    final result = await repository.endRental('rental-1');

    expect(adapter.request?.method, 'POST');
    expect(adapter.request?.path, '/rentals/rental-1/end');
    expect(result.rental.totalFee, 9.5);
    expect(result.payment?.paymentStatus, 'PENDING');
  });
}

RentalRemoteDataSource _repository(_JsonAdapter adapter) {
  final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'))
    ..httpClientAdapter = adapter;
  return RentalRemoteDataSource(dio);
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
