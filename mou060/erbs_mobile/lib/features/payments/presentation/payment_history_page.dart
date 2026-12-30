import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme/app_theme.dart';
import '../../../core/network/api_exception.dart';
import '../domain/payment.dart';
import 'payment_providers.dart';

class PaymentHistoryPage extends ConsumerStatefulWidget {
  const PaymentHistoryPage({super.key});

  @override
  ConsumerState<PaymentHistoryPage> createState() => _PaymentHistoryPageState();
}

class _PaymentHistoryPageState extends ConsumerState<PaymentHistoryPage> {
  static const _statuses = <String?, String>{
    null: 'All',
    'PENDING': 'Pending',
    'PAID': 'Paid',
    'FAILED': 'Failed',
    'CANCELLED': 'Cancelled',
  };

  final List<Payment> _payments = [];
  String? _selectedStatus;
  String? _errorMessage;
  var _currentPage = 0;
  var _totalPages = 0;
  var _requestGeneration = 0;
  var _isLoading = true;
  var _isLoadingMore = false;

  @override
  void initState() {
    super.initState();
    _loadPage(reset: true);
  }

  Future<void> _loadPage({required bool reset}) async {
    if (!reset && (_isLoadingMore || _currentPage >= _totalPages)) return;
    if (reset) _requestGeneration++;
    final requestGeneration = _requestGeneration;
    setState(() {
      _errorMessage = null;
      if (reset) {
        _isLoading = true;
        _currentPage = 0;
        _totalPages = 0;
      } else {
        _isLoadingMore = true;
      }
    });

    final requestedPage = reset ? 1 : _currentPage + 1;
    try {
      final result = await ref
          .read(paymentRepositoryProvider)
          .getPaymentHistory(
            page: requestedPage,
            limit: 20,
            paymentStatus: _selectedStatus,
          );
      if (!mounted || requestGeneration != _requestGeneration) return;
      setState(() {
        if (reset) _payments.clear();
        _payments.addAll(result.payments);
        _currentPage = result.pagination.page;
        _totalPages = result.pagination.totalPages;
        _isLoading = false;
        _isLoadingMore = false;
      });
    } on ApiException catch (error) {
      if (!mounted || requestGeneration != _requestGeneration) return;
      setState(() {
        _errorMessage = error.message;
        _isLoading = false;
        _isLoadingMore = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Payment history')),
      body: RefreshIndicator(
        onRefresh: () => _loadPage(reset: true),
        child: ListView(
          padding: const EdgeInsets.all(EbrsSpacing.page),
          children: [
            Wrap(
              spacing: EbrsSpacing.sm,
              runSpacing: EbrsSpacing.sm,
              children: _statuses.entries.map((entry) {
                return FilterChip(
                  label: Text(entry.value),
                  selected: _selectedStatus == entry.key,
                  onSelected: (_) {
                    setState(() => _selectedStatus = entry.key);
                    _loadPage(reset: true);
                  },
                );
              }).toList(),
            ),
            const SizedBox(height: EbrsSpacing.lg),
            if (_isLoading)
              const Center(
                child: Padding(
                  padding: EdgeInsets.all(EbrsSpacing.xl),
                  child: CircularProgressIndicator(),
                ),
              )
            else if (_errorMessage != null && _payments.isEmpty)
              _HistoryError(
                message: _errorMessage!,
                onRetry: () => _loadPage(reset: true),
              )
            else if (_payments.isEmpty)
              const _HistoryEmpty()
            else ...[
              for (final payment in _payments)
                Padding(
                  padding: const EdgeInsets.only(bottom: EbrsSpacing.md),
                  child: _PaymentCard(payment: payment),
                ),
              if (_errorMessage != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: EbrsSpacing.md),
                  child: Text(
                    _errorMessage!,
                    style: const TextStyle(color: EbrsColors.errorText),
                  ),
                ),
              if (_currentPage < _totalPages)
                OutlinedButton(
                  onPressed: _isLoadingMore
                      ? null
                      : () => _loadPage(reset: false),
                  child: _isLoadingMore
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Load more'),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class _PaymentCard extends StatelessWidget {
  const _PaymentCard({required this.payment});

  final Payment payment;

  @override
  Widget build(BuildContext context) {
    final title = payment.bicycleCode == null
        ? 'Rental payment'
        : 'Bicycle ${payment.bicycleCode}';
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(EbrsSpacing.lg),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
                Text(
                  _formatAmount(payment.amount, payment.currency),
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              ],
            ),
            const SizedBox(height: EbrsSpacing.sm),
            Text(
              'Payment ${payment.id}',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: EbrsSpacing.md),
            Row(
              children: [
                _PaymentStatusChip(status: payment.paymentStatus),
                const Spacer(),
                Text(
                  _formatDate(payment.paidAt ?? payment.createdAt),
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _PaymentStatusChip extends StatelessWidget {
  const _PaymentStatusChip({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final (label, background, foreground) = switch (status) {
      'PAID' => ('Paid', EbrsColors.successBackground, EbrsColors.successText),
      'FAILED' => ('Failed', EbrsColors.errorBackground, EbrsColors.errorText),
      'CANCELLED' => (
        'Cancelled',
        EbrsColors.cardBackground,
        EbrsColors.secondaryText,
      ),
      'PENDING' => (
        'Pending',
        EbrsColors.warningBackground,
        EbrsColors.warningText,
      ),
      _ => (status, EbrsColors.cardBackground, EbrsColors.secondaryText),
    };
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: EbrsSpacing.md,
        vertical: EbrsSpacing.xs,
      ),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(EbrsRadius.extraLarge),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelMedium
            ?.copyWith(color: foreground),
      ),
    );
  }
}

class _HistoryEmpty extends StatelessWidget {
  const _HistoryEmpty();

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(EbrsSpacing.xl),
      child: Column(
        children: [
          const Icon(Icons.receipt_long_outlined, size: 44),
          const SizedBox(height: EbrsSpacing.md),
          Text(
            'No payments found',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: EbrsSpacing.xs),
          Text(
            'Completed rental payments will appear here.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class _HistoryError extends StatelessWidget {
  const _HistoryError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(EbrsSpacing.xl),
      child: Column(
        children: [
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: EbrsSpacing.md),
          OutlinedButton(onPressed: onRetry, child: const Text('Try again')),
        ],
      ),
    );
  }
}

String _formatAmount(double amount, String currency) {
  final value = amount.toStringAsFixed(2);
  return currency.toLowerCase() == 'cny'
      ? '¥$value'
      : '$value ${currency.toUpperCase()}';
}

String _formatDate(DateTime value) {
  final date = value.toLocal();
  return '${date.year}-${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')}';
}
