import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/features/profile/data/profile_remote_data_source.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('reads the authenticated customer profile contract', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {'user': _profile},
    });
    final repository = _repository(adapter);

    final profile = await repository.getProfile();

    expect(adapter.request?.method, 'GET');
    expect(adapter.request?.path, '/users/me');
    expect(profile.id, 'customer-1');
    expect(profile.createdAt, DateTime.parse('2026-12-01T10:00:00.000Z'));
  });

  test('updates only the documented name field', () async {
    final adapter = _JsonAdapter({
      'success': true,
      'data': {'user': _profile},
    });
    final repository = _repository(adapter);

    await repository.updateName('  New Customer  ');

    expect(adapter.request?.method, 'PATCH');
    expect(adapter.request?.path, '/users/me');
    expect(adapter.request?.data, {'name': 'New Customer'});
  });
}

ProfileRemoteDataSource _repository(_JsonAdapter adapter) {
  final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'))
    ..httpClientAdapter = adapter;
  return ProfileRemoteDataSource(dio);
}

const _profile = {
  'id': 'customer-1',
  'name': 'Test Customer',
  'email': 'customer@example.test',
  'role': 'CUSTOMER',
  'createdAt': '2026-12-01T10:00:00.000Z',
  'updatedAt': '2026-12-01T10:00:00.000Z',
};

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
