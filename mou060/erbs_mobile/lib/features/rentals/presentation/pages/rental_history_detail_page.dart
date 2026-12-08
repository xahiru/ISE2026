import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../domain/rental.dart';

class RentalHistoryDetailPage extends StatelessWidget {
  const RentalHistoryDetailPage({required this.rental, super.key});

  final Rental? rental;

  @override
  Widget build(BuildContext context) {
    final value = rental;
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Back to rental history',
          onPressed: () => context.go(AppRoutes.history),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Rental details'),
      ),
      body: value == null
          ? const Center(
              child: Padding(
                padding: EdgeInsets.all(EbrsSpacing.xl),
                child: Text(
                  'Rental details are unavailable. Return to history and '
                  'select a rental again.',
                  textAlign: TextAlign.center,
                ),
              ),
            )
          : SafeArea(
              child: ListView(
                padding: const EdgeInsets.all(EbrsSpacing.page),
                children: [
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(EbrsSpacing.xl),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Bicycle ${value.bicycleCode}',
                            style: Theme.of(context).textTheme.headlineMedium,
                          ),
                          const SizedBox(height: EbrsSpacing.sm),
                          Text(
                            value.stationName ?? 'Station not provided',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          const SizedBox(height: EbrsSpacing.lg),
                          _DetailRow(
                            label: 'Rental status',
                            value: _statusLabel(value.status),
                          ),
                          _DetailRow(
                            label: 'Start time',
                            value: _formatDateTime(value.startTime),
                          ),
                          _DetailRow(
                            label: 'End time',
                            value: value.endTime == null
                                ? 'Not available'
                                : _formatDateTime(value.endTime!),
                          ),
                          _DetailRow(
                            label: 'Duration',
                            value: value.durationMinutes == null
                                ? 'Not available'
                                : '${value.durationMinutes} min',
                          ),
                          _DetailRow(
                            label: 'Final rental fee',
                            value: value.totalFee == null
                                ? 'Not available'
                                : '¥${value.totalFee!.toStringAsFixed(2)}',
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: EbrsSpacing.lg),
                  Text(
                    'Payment status',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: EbrsSpacing.sm),
                  if (value.payments.isEmpty)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(EbrsSpacing.lg),
                        child: Text(
                          'No payment details were returned for this rental.',
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                      ),
                    )
                  else
                    for (final payment in value.payments)
                      Padding(
                        padding: const EdgeInsets.only(bottom: EbrsSpacing.sm),
                        child: Card(
                          child: Padding(
                            padding: const EdgeInsets.all(EbrsSpacing.lg),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _DetailRow(
                                  label: 'Status',
                                  value: _statusLabel(payment.paymentStatus),
                                ),
                                _DetailRow(
                                  label: 'Amount',
                                  value:
                                      '¥${payment.amount.toStringAsFixed(2)}',
                                ),
                                _DetailRow(
                                  label: 'Method',
                                  value: payment.paymentMethod,
                                ),
                                _DetailRow(
                                  label: 'Created',
                                  value: _formatDateTime(payment.createdAt),
                                ),
                                if (payment.paidAt != null)
                                  _DetailRow(
                                    label: 'Paid at',
                                    value: _formatDateTime(payment.paidAt!),
                                  ),
                              ],
                            ),
                          ),
                        ),
                      ),
                ],
              ),
            ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: EbrsSpacing.xs),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 2,
            child: Text(label, style: Theme.of(context).textTheme.bodyMedium),
          ),
          const SizedBox(width: EbrsSpacing.md),
          Expanded(flex: 3, child: Text(value, textAlign: TextAlign.end)),
        ],
      ),
    );
  }
}

String _statusLabel(String status) {
  if (status.isEmpty) return 'Unknown';
  return '${status[0]}${status.substring(1).toLowerCase()}';
}

String _formatDateTime(DateTime value) {
  final date = value.toLocal();
  return '${date.year}-${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')} '
      '${date.hour.toString().padLeft(2, '0')}:'
      '${date.minute.toString().padLeft(2, '0')}';
}
