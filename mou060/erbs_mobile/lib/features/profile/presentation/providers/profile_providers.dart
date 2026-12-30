import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/app_providers.dart';
import '../../data/profile_remote_data_source.dart';
import '../../domain/customer_profile.dart';
import '../../domain/profile_repository.dart';

final profileRepositoryProvider = Provider<ProfileRepository>(
  (ref) => ProfileRemoteDataSource(ref.watch(apiClientProvider).dio),
);

final profileProvider = FutureProvider.autoDispose<CustomerProfile>(
  (ref) => ref.watch(profileRepositoryProvider).getProfile(),
);
