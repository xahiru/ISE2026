import 'payment.dart';

abstract interface class PaymentRepository {
  Future<PaymentIntentDetails> createPaymentIntent(String rentalId);

  Future<Payment> getPaymentStatus(String rentalId);

  Future<PaymentHistoryResult> getPaymentHistory({
    int page = 1,
    int limit = 20,
    String? paymentStatus,
  });
}
