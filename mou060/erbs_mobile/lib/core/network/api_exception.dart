import 'package:dio/dio.dart';

class ApiException implements Exception {
  const ApiException({
    required this.message,
    this.statusCode,
    this.code,
    this.details = const [],
  });

  final String message;
  final int? statusCode;
  final String? code;
  final List<ApiFieldError> details;

  factory ApiException.fromDio(DioException exception) {
    final body = _asObjectMap(exception.response?.data);
    final error = _asObjectMap(body?['error']);
    final rawDetails = error?['details'];
    final details = <ApiFieldError>[];

    if (rawDetails is List) {
      for (final item in rawDetails) {
        final detail = _asObjectMap(item);
        final field = _nonEmptyString(detail?['field']);
        final message = _nonEmptyString(detail?['message']);
        if (field != null && message != null) {
          details.add(ApiFieldError(field: field, message: message));
        }
      }
    }

    return ApiException(
      message:
          _nonEmptyString(body?['message']) ?? _fallbackMessage(exception.type),
      statusCode: exception.response?.statusCode,
      code: _nonEmptyString(error?['code']),
      details: List.unmodifiable(details),
    );
  }

  static Map<Object?, Object?>? _asObjectMap(Object? value) =>
      value is Map<Object?, Object?> ? value : null;

  static String? _nonEmptyString(Object? value) {
    if (value is String && value.trim().isNotEmpty) {
      return value.trim();
    }
    return null;
  }

  static String _fallbackMessage(DioExceptionType type) => switch (type) {
    DioExceptionType.connectionTimeout ||
    DioExceptionType.sendTimeout ||
    DioExceptionType.receiveTimeout => 'The server took too long to respond.',
    DioExceptionType.connectionError => 'Could not connect to the server.',
    DioExceptionType.cancel => 'The request was cancelled.',
    _ => 'The request could not be completed.',
  };

  @override
  String toString() => 'ApiException($statusCode, $code): $message';
}

class ApiFieldError {
  const ApiFieldError({required this.field, required this.message});

  final String field;
  final String message;
}
