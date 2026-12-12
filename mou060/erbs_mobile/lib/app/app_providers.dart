import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/network/api_client.dart';
import '../core/storage/token_storage.dart';
import '../features/authentication/data/auth_remote_data_source.dart';
import '../features/authentication/domain/auth_repository.dart';
import '../features/authentication/presentation/providers/auth_session_provider.dart';
import '../features/bicycles/data/catalog_remote_data_source.dart';
import '../features/bicycles/domain/catalog_repository.dart';
import '../features/rentals/data/rental_remote_data_source.dart';
import '../features/rentals/domain/rental_repository.dart';
import 'config/app_config.dart';

final appConfigProvider = Provider<AppConfig>((ref) => AppConfig());

final tokenStorageProvider = Provider<TokenStorage>(
  (ref) => SecureTokenStorage(),
);

final apiClientProvider = Provider<ApiClient>((ref) {
  final config = ref.watch(appConfigProvider);
  final tokenStorage = ref.watch(tokenStorageProvider);
  final client = ApiClient(
    config: config,
    tokenStorage: tokenStorage,
    onUnauthorized: () async {
      try {
        await tokenStorage.deleteToken();
      } finally {
        ref.read(authSessionProvider.notifier).markUnauthenticated();
      }
    },
  );
  ref.onDispose(client.close);
  return client;
});

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  final tokenStorage = ref.watch(tokenStorageProvider);
  return AuthRemoteDataSource(dio: dio, tokenStorage: tokenStorage);
});

final catalogRepositoryProvider = Provider<CatalogRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  return CatalogRemoteDataSource(dio);
});

final rentalRepositoryProvider = Provider<RentalRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  return RentalRemoteDataSource(dio);
});
