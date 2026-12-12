import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/authentication/presentation/pages/auth_page.dart';
import '../../features/authentication/presentation/providers/auth_session_provider.dart';
import '../../features/bicycles/presentation/pages/bicycle_catalog_page.dart';
import '../../features/bicycles/presentation/pages/bicycle_detail_page.dart';
import '../../features/home/presentation/pages/home_page.dart';
import '../../features/payments/presentation/payment_history_page.dart';
import '../../features/profile/presentation/pages/profile_page.dart';
import '../../features/rentals/domain/rental.dart';
import '../../features/rentals/presentation/pages/active_rental_page.dart';
import '../../features/rentals/presentation/pages/qr_scanner_page.dart';
import '../../features/rentals/presentation/pages/rental_completed_page.dart';
import '../../features/rentals/presentation/pages/rental_history_detail_page.dart';
import '../../features/rentals/presentation/pages/rental_history_page.dart';
import '../../features/rentals/presentation/pages/rental_preview_page.dart';
import '../../features/stations/presentation/pages/station_detail_page.dart';
import '../../features/stations/presentation/pages/stations_page.dart';
import '../../shared/widgets/customer_navigation_shell.dart';
import 'app_routes.dart';

final appRouterProvider = Provider<GoRouter>((ref) {
  final router = GoRouter(
    initialLocation: AppRoutes.splash,
    redirect: (context, state) {
      final session = ref.read(authSessionProvider);
      final sessionStatus = session.status;
      final location = state.matchedLocation;
      final isAuthenticationRoute =
          location == AppRoutes.signIn || location == AppRoutes.register;

      if (sessionStatus == AuthSessionStatus.checking) {
        return location == AppRoutes.splash ? null : AppRoutes.splash;
      }

      if (sessionStatus == AuthSessionStatus.unauthenticated) {
        if (isAuthenticationRoute) {
          return null;
        }
        return AppRoutes.signIn;
      }

      if (location == AppRoutes.splash || isAuthenticationRoute) {
        return AppRoutes.home;
      }
      return null;
    },
    routes: [
      GoRoute(path: '/', redirect: (context, state) => AppRoutes.splash),
      GoRoute(
        path: AppRoutes.splash,
        builder: (context, state) => const SplashPage(),
      ),
      GoRoute(
        path: AppRoutes.signIn,
        builder: (context, state) =>
            const AuthPage(initialMode: AuthMode.login),
      ),
      GoRoute(
        path: AppRoutes.register,
        builder: (context, state) =>
            const AuthPage(initialMode: AuthMode.register),
      ),
      GoRoute(
        path: AppRoutes.bicycles,
        builder: (context, state) => const BicycleCatalogPage(),
      ),
      GoRoute(
        path: '/bicycles/:id',
        builder: (context, state) =>
            BicycleDetailPage(bicycleId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/stations/:id',
        builder: (context, state) =>
            StationDetailPage(stationId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: AppRoutes.rentalPreview,
        builder: (context, state) {
          final args = state.extra;
          if (args is RentalPreviewRouteArgs) {
            return RentalPreviewPage(
              preview: args.preview,
              qrCode: args.qrCode,
            );
          }
          return const RentalFlowNoticePage(
            title: 'Scan a bicycle',
            message: 'Scan a bicycle QR code to review its rental details.',
          );
        },
      ),
      GoRoute(
        path: AppRoutes.activeRental,
        builder: (context, state) {
          final initialRental = state.extra;
          return ActiveRentalPage(
            initialRental: initialRental is Rental ? initialRental : null,
          );
        },
      ),
      GoRoute(
        path: AppRoutes.rentalCompleted,
        builder: (context, state) {
          final result = state.extra;
          if (result is RentalEndResult) {
            return RentalCompletedPage(result: result);
          }
          return const RentalFlowNoticePage(
            title: 'Rental summary unavailable',
            message: 'Return to Home to check your current rental status.',
          );
        },
      ),
      GoRoute(
        path: '/history/:id',
        builder: (context, state) {
          final rental = state.extra;
          return RentalHistoryDetailPage(
            rental: rental is Rental ? rental : null,
          );
        },
      ),
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) =>
            CustomerNavigationShell(navigationShell: navigationShell),
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.home,
                builder: (context, state) => const HomePage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.stations,
                builder: (context, state) => const StationsPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.scan,
                builder: (context, state) => const QrScannerPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.history,
                builder: (context, state) => const RentalHistoryScreen(),
              ),
              GoRoute(
                path: AppRoutes.paymentHistory,
                builder: (context, state) => const PaymentHistoryPage(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.profile,
                builder: (context, state) => const ProfilePage(),
              ),
            ],
          ),
        ],
      ),
    ],
  );

  ref.listen(authSessionProvider, (_, _) => router.refresh());
  ref.onDispose(router.dispose);
  return router;
});
