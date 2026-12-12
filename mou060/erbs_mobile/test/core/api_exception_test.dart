import 'package:dio/dio.dart';
import 'package:erbs_mobile/core/network/api_exception.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('maps backend error messages and validation details', () {
    final request = RequestOptions(path: '/api/v1/auth/register');
    final exception = DioException(
      requestOptions: request,
      response: Response<Object?>(
        requestOptions: request,
        statusCode: 400,
        data: {
          'success': false,
          'message': 'Request validation failed',
          'error': {
            'code': 'VALIDATION_ERROR',
            'details': [
              {'field': 'password', 'message': 'Password is too short'},
            ],
          },
        },
      ),
    );

    final mapped = ApiException.fromDio(exception);

    expect(mapped.statusCode, 400);
    expect(mapped.code, 'VALIDATION_ERROR');
    expect(mapped.message, 'Request validation failed');
    expect(mapped.details, hasLength(1));
    expect(mapped.details.single.field, 'password');
    expect(mapped.details.single.message, 'Password is too short');
  });

  test('provides a clear message for connection failures', () {
    final exception = DioException(
      requestOptions: RequestOptions(path: '/api/v1/health'),
      type: DioExceptionType.connectionError,
    );

    expect(
      ApiException.fromDio(exception).message,
      'Could not connect to the server.',
    );
  });
}
