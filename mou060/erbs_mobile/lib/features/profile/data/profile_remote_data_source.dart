import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../domain/customer_profile.dart';
import '../domain/profile_repository.dart';

class ProfileRemoteDataSource implements ProfileRepository {
  const ProfileRemoteDataSource(this._dio);

  final Dio _dio;

  @override
  Future<CustomerProfile> getProfile() async {
    try {
      final response = await _dio.get<dynamic>('/users/me');
      final data = _map(_map(response.data)['data']);
      final profile = CustomerProfile.fromJson(_map(data['user']));
      _ensureCustomer(profile);
      return profile;
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<CustomerProfile> updateName(String name) async {
    try {
      final response = await _dio.patch<dynamic>(
        '/users/me',
        data: {'name': name.trim()},
      );
      final data = _map(_map(response.data)['data']);
      final profile = CustomerProfile.fromJson(_map(data['user']));
      _ensureCustomer(profile);
      return profile;
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  void _ensureCustomer(CustomerProfile profile) {
    if (profile.role != 'CUSTOMER') {
      throw const ApiException(
        message: 'This application is available to customer accounts only.',
        code: 'CUSTOMER_ACCOUNT_REQUIRED',
      );
    }
  }

  Map<String, dynamic> _map(Object? value) {
    if (value is Map) {
      return value.map((key, item) => MapEntry(key.toString(), item));
    }
    throw const ApiException(
      message: 'The server returned an unexpected profile response.',
      code: 'INVALID_PROFILE_RESPONSE',
    );
  }
}
