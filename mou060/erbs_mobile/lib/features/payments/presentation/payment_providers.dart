import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/app_providers.dart';
import '../data/payment_remote_data_source.dart';
import '../domain/payment.dart';
import '../domain/payment_repository.dart';
import 'payment_sheet_presenter.dart';

final paymentRepositoryProvider = Provider<PaymentRepository>(
  (ref) => PaymentRemoteDataSource(ref.watch(apiClientProvider).dio),
);

final paymentSheetPresenterProvider = Provider<PaymentSheetPresenter>(
  (ref) => const StripePaymentSheetPresenter(),
);

final paymentStatusProvider = FutureProvider.autoDispose
    .family<Payment, String>(
      (ref, rentalId) =>
          ref.watch(paymentRepositoryProvider).getPaymentStatus(rentalId),
    );
