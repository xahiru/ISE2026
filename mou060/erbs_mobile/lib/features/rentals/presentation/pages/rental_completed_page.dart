import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_stripe/flutter_stripe.dart' hide Card;
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../../payments/domain/payment.dart';
import '../../../payments/presentation/payment_providers.dart';
import '../../../payments/presentation/payment_sheet_presenter.dart';
import '../../domain/rental.dart';

class RentalCompletedPage extends ConsumerStatefulWidget {
  const RentalCompletedPage({required this.result, super.key});

  final RentalEndResult result;

  @override
  ConsumerState<RentalCompletedPage> createState() =>
      _RentalCompletedPageState();
}

class _RentalCompletedPageState extends ConsumerState<RentalCompletedPage>
    with WidgetsBindingObserver {
  Payment? _latestPayment;
  String? _actionMessage;
  var _statusRefreshGeneration = 0;
  var _isSubmitting = false;
  var _isRefreshing = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refreshPaymentStatus();
    }
  }

  Future<void> _startPayment() async {
    if (_isSubmitting || _isRefreshing) return;
    setState(() {
      _isSubmitting = true;
      _actionMessage = null;
    });

    try {
      final intent = await ref
          .read(paymentRepositoryProvider)
          .createPaymentIntent(widget.result.rental.id);
      final outcome = await ref
          .read(paymentSheetPresenterProvider)
          .present(intent);
      await _refreshPaymentStatus(sheetResult: outcome);
    } on ApiException catch (error) {
      _setActionMessage(error.message);
    } on StripeException catch (error) {
      _setActionMessage(
        error.error.localizedMessage ??
            error.error.message ??
            'Stripe could not open the payment sheet.',
      );
    } on PlatformException catch (error) {
      _setActionMessage(
        error.message ?? 'The payment sheet could not be opened.',
      );
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  Future<void> _refreshPaymentStatus({PaymentSheetResult? sheetResult}) async {
    final requestGeneration = ++_statusRefreshGeneration;
    setState(() => _isRefreshing = true);
    try {
      final payment = await ref
          .read(paymentRepositoryProvider)
          .getPaymentStatus(widget.result.rental.id);
      if (!mounted || requestGeneration != _statusRefreshGeneration) return;
      setState(() {
        _latestPayment = payment;
        _actionMessage = _paymentMessage(payment, sheetResult);
      });
    } on ApiException catch (error) {
      if (mounted && requestGeneration == _statusRefreshGeneration) {
        _setActionMessage(
          'Could not confirm payment status with EBRS: ${error.message}',
        );
      }
    } finally {
      if (mounted && requestGeneration == _statusRefreshGeneration) {
        setState(() => _isRefreshing = false);
      }
    }
  }

  void _setActionMessage(String message) {
    if (mounted) setState(() => _actionMessage = message);
  }

  @override
  Widget build(BuildContext context) {
    final result = widget.result;
    final rental = result.rental;
    final paymentStatus = ref.watch(paymentStatusProvider(rental.id));
    final payment = _latestPayment ?? paymentStatus.asData?.value;
    final paymentStatusValue =
        payment?.paymentStatus ?? result.payment?.paymentStatus;
    final paymentAmount = payment?.amount ?? result.payment?.amount;
    final paymentCurrency = payment?.currency ?? 'cny';
    final canPay =
        paymentStatusValue == 'PENDING' ||
        paymentStatusValue == 'FAILED' ||
        paymentStatusValue == 'CANCELLED';
    return Scaffold(
      appBar: AppBar(title: const Text('Rental summary')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(EbrsSpacing.page),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(EbrsSpacing.xl),
                child: Column(
                  children: [
                    const Icon(
                      Icons.check_circle_outline,
                      size: 56,
                      color: EbrsColors.successText,
                    ),
                    const SizedBox(height: EbrsSpacing.md),
                    Text(
                      'Rental completed',
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                    const SizedBox(height: EbrsSpacing.xl),
                    Text(
                      rental.totalFee == null
                          ? 'Final amount unavailable'
                          : '¥${rental.totalFee!.toStringAsFixed(2)}',
                      style: Theme.of(context).textTheme.displayLarge,
                    ),
                    const SizedBox(height: EbrsSpacing.xs),
                    Text(
                      'Final amount calculated by EBRS',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    const SizedBox(height: EbrsSpacing.xl),
                    _SummaryRow(label: 'Bicycle', value: rental.bicycleCode),
                    _SummaryRow(
                      label: 'Duration',
                      value: rental.durationMinutes == null
                          ? 'Not provided'
                          : '${rental.durationMinutes} minutes',
                    ),
                    _SummaryRow(label: 'Rental status', value: rental.status),
                  ],
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(EbrsSpacing.lg),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Payment status',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: EbrsSpacing.sm),
                    Text(
                      paymentStatusValue == null
                          ? 'Not available'
                          : _paymentStatus(paymentStatusValue),
                      style: Theme.of(context).textTheme.bodyLarge,
                    ),
                    if (paymentStatusValue == null &&
                        paymentStatus.hasError) ...[
                      const SizedBox(height: EbrsSpacing.sm),
                      Text(
                        'Payment status could not be loaded.',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      TextButton(
                        onPressed: _isRefreshing
                            ? null
                            : () => _refreshPaymentStatus(),
                        child: const Text('Refresh status'),
                      ),
                    ],
                    if (paymentStatusValue != null &&
                        paymentStatusValue != 'PAID') ...[
                      const SizedBox(height: EbrsSpacing.md),
                      TextButton(
                        onPressed: _isRefreshing || _isSubmitting
                            ? null
                            : () => _refreshPaymentStatus(),
                        child: const Text('Refresh payment status'),
                      ),
                      FilledButton(
                        onPressed: _isSubmitting || _isRefreshing || !canPay
                            ? null
                            : _startPayment,
                        child: _isSubmitting
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.white,
                                ),
                              )
                            : Text(
                                paymentStatusValue == 'PENDING'
                                    ? paymentAmount == null
                                          ? 'Pay now'
                                          : 'Pay ${_formatAmount(paymentAmount, paymentCurrency)}'
                                    : 'Retry payment',
                              ),
                      ),
                    ],
                    if (_isRefreshing && !_isSubmitting)
                      const Padding(
                        padding: EdgeInsets.only(top: EbrsSpacing.sm),
                        child: LinearProgressIndicator(),
                      ),
                    if (_actionMessage != null) ...[
                      const SizedBox(height: EbrsSpacing.sm),
                      Text(
                        _actionMessage!,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                    const SizedBox(height: EbrsSpacing.xs),
                    Text(
                      'Ending a rental and completing its payment are separate '
                      'steps.',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.xl),
            FilledButton(
              onPressed: () => context.go(AppRoutes.home),
              child: const Text('Back to Home'),
            ),
            OutlinedButton(
              onPressed: () => context.go(AppRoutes.paymentHistory),
              child: const Text('View payment history'),
            ),
          ],
        ),
      ),
    );
  }
}

class RentalFlowNoticePage extends StatelessWidget {
  const RentalFlowNoticePage({
    required this.title,
    required this.message,
    super.key,
  });

  final String title;
  final String message;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(EbrsSpacing.xl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(message, textAlign: TextAlign.center),
              const SizedBox(height: EbrsSpacing.lg),
              FilledButton(
                onPressed: () => context.go(AppRoutes.home),
                child: const Text('Back to Home'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  const _SummaryRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: EbrsSpacing.md),
      child: Row(
        children: [
          Expanded(
            child: Text(label, style: Theme.of(context).textTheme.bodyMedium),
          ),
          Text(value, style: Theme.of(context).textTheme.bodyLarge),
        ],
      ),
    );
  }
}

String _paymentStatus(String status) => switch (status) {
  'PENDING' => 'Pending',
  'PAID' => 'Paid',
  'FAILED' => 'Failed',
  'CANCELLED' => 'Cancelled',
  _ => status,
};

String _paymentMessage(Payment payment, PaymentSheetResult? sheetResult) {
  final status = _paymentStatus(payment.paymentStatus);
  if (sheetResult == null) {
    return 'Payment status refreshed from EBRS: $status.';
  }
  return switch (sheetResult.status) {
    PaymentSheetStatus.submitted =>
      payment.paymentStatus == 'PAID'
          ? 'Payment confirmed by EBRS.'
          : 'Payment submitted. EBRS currently reports $status.',
    PaymentSheetStatus.cancelled =>
      'Payment sheet closed. EBRS currently reports $status.',
    PaymentSheetStatus.failed =>
      '${sheetResult.message ?? 'Payment was not completed.'} '
          'EBRS currently reports $status.',
  };
}

String _formatAmount(double amount, String currency) {
  final value = amount.toStringAsFixed(2);
  return currency.toLowerCase() == 'cny'
      ? '¥$value'
      : '$value ${currency.toUpperCase()}';
}
