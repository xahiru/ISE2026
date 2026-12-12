import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/features/bicycles/data/catalog_remote_data_source.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('maps available bicycles and pagination', () async {
    final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test/api/v1'));
    final adapter = _CatalogAdapter(
      body: '{"success":true,"data":{"bicycles":[{"id":"00000000-0000-4000-8000-000000000001","bicycleCode":"EB-1001","bicycleType":"classic","batteryLevel":92,"status":"AVAILABLE","stationId":"00000000-0000-4000-8000-000000000002","station":{"id":"00000000-0000-4000-8000-000000000002","name":"Central Park"},"createdAt":"2026-12-08T00:00:00.000Z","updatedAt":"2026-12-08T00:00:00.000Z"}],"pagination":{"page":1,"limit":20,"total":1,"totalPages":1}}}',
    );
    dio.httpClientAdapter = adapter;
    final repository = CatalogRemoteDataSource(dio);

    final page = await repository.getAvailableBicycles();

    expect(page.items, hasLength(1));
    expect(page.items.single.bicycleCode, 'EB-1001');
    expect(page.items.single.station?.name, 'Central Park');
    expect(page.pagination.total, 1);
    expect(adapter.request?.uri.path, '/api/v1/bicycles/available');
  });

  test('maps stations with nullable coordinates', () async {
    final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test/api/v1'));
    dio.httpClientAdapter = _CatalogAdapter(
      body: '{"success":true,"data":{"stations":[{"id":"00000000-0000-4000-8000-000000000002","name":"Central Park","address":"123 Park Road","latitude":null,"longitude":null,"createdAt":"2026-12-08T00:00:00.000Z","updatedAt":"2026-12-08T00:00:00.000Z"}],"pagination":{"page":1,"limit":20,"total":1,"totalPages":1}}}',
    );
    final repository = CatalogRemoteDataSource(dio);

    final page = await repository.getStations();

    expect(page.items.single.name, 'Central Park');
    expect(page.items.single.latitude, isNull);
    expect(page.items.single.longitude, isNull);
  });
}

class _CatalogAdapter implements HttpClientAdapter {
  _CatalogAdapter({required this.body});

  final String body;
  RequestOptions? request;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    request = options;
    return ResponseBody.fromString(
      body,
      200,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
