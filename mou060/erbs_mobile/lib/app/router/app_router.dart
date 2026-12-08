import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/authentication/presentation/pages/auth_page.dart';
import '../../features/authentication/presentation/providers/auth_session_provider.dart';
import '../../features/bicycles/presentation/pages/bicycle_catalog_page.dart';
import '../../features/bicycles/presentation/pages/bicycle_detail_page.dart';
import '../../features/home/presentation/pages/home_page.dart';
import '../../features/stations/presentation/pages/station_detail_page.dart';
import '../../features/stations/presentation/pages/stations_page.dart';
import '../../shared/widgets/customer_navigation_shell.dart';
import '../../shared/widgets/customer_tab_page.dart';
import '../../shared/widgets/profile_tab_page.dart';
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
                builder: (context, state) => const CustomerTabPage(
                  title: 'Scan',
                  message: 'QR scanning is being prepared.',
                  icon: Icons.qr_code_scanner,
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.history,
                builder: (context, state) => const CustomerTabPage(
                  title: 'History',
                  message: 'Rental history is being prepared.',
                  icon: Icons.history,
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.profile,
                builder: (context, state) => const ProfileTabPage(),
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
