import 'customer_profile.dart';

abstract interface class ProfileRepository {
  Future<CustomerProfile> getProfile();

  Future<CustomerProfile> updateName(String name);
}
