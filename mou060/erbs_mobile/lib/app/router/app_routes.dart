abstract final class AppRoutes {
  static const splash = '/splash';
  static const signIn = '/login';
  static const register = '/register';
  static const home = '/home';
  static const stations = '/stations';
  static const scan = '/scan';
  static const history = '/history';
  static const paymentHistory = '/payments/history';
  static String rentalHistoryDetail(String id) => '/history/$id';
  static const profile = '/profile';
  static const bicycles = '/bicycles';
  static const rentalPreview = '/rentals/preview';
  static const activeRental = '/rentals/active';
  static const rentalCompleted = '/rentals/completed';

  static String bicycleDetail(String id) => '/bicycles/$id';

  static String stationDetail(String id) => '/stations/$id';
}
