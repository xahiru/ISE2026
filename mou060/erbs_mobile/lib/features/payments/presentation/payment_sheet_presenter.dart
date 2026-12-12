import 'package:flutter_stripe/flutter_stripe.dart';

import '../domain/payment.dart';

enum PaymentSheetStatus { submitted, cancelled, failed }

class PaymentSheetResult {
  const PaymentSheetResult(this.status, {this.message});

  final PaymentSheetStatus status;
  final String? message;
}

abstract interface class PaymentSheetPresenter {
  Future<PaymentSheetResult> present(PaymentIntentDetails intent);
}

class StripePaymentSheetPresenter implements PaymentSheetPresenter {
  const StripePaymentSheetPresenter();

  @override
  Future<PaymentSheetResult> present(PaymentIntentDetails intent) async {
    Stripe.publishableKey = intent.publishableKey;
    Stripe.urlScheme = 'ebrs';
    await Stripe.instance.applySettings();

    try {
      await Stripe.instance.initPaymentSheet(
        paymentSheetParameters: SetupPaymentSheetParameters(
          paymentIntentClientSecret: intent.clientSecret,
          merchantDisplayName: 'EBRS',
          returnURL: 'ebrs://stripe-redirect',
        ),
      );
      await Stripe.instance.presentPaymentSheet();
      return const PaymentSheetResult(PaymentSheetStatus.submitted);
    } on StripeException catch (error) {
      if (error.error.code == FailureCode.Canceled) {
        return const PaymentSheetResult(PaymentSheetStatus.cancelled);
      }
      return PaymentSheetResult(
        PaymentSheetStatus.failed,
        message:
            error.error.localizedMessage ??
            error.error.message ??
            'Stripe could not complete the payment sheet.',
      );
    }
  }
}
