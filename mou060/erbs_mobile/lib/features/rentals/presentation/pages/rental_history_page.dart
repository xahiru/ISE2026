import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/app_providers.dart';
import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../domain/rental.dart';

class RentalHistoryScreen extends ConsumerStatefulWidget {
  const RentalHistoryScreen({super.key});

  @override
  ConsumerState<RentalHistoryScreen> createState() => _RentalHistoryPageState();
}

class _RentalHistoryPageState extends ConsumerState<RentalHistoryScreen> {
  static const _statuses = <String?, String>{
    null: 'All',
    'ACTIVE': 'Active',
    'COMPLETED': 'Completed',
    'CANCELLED': 'Cancelled',
  };

  final List<Rental> _rentals = [];
  String? _selectedStatus;
  String? _errorMessage;
  var _currentPage = 0;
  var _totalPages = 0;
  var _totalCount = 0;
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
        _rentals.clear();
      } else {
        _isLoadingMore = true;
      }
    });

    final requestedPage = reset ? 1 : _currentPage + 1;
    try {
      final result = await ref
          .read(rentalRepositoryProvider)
          .getRentalHistory(
            page: requestedPage,
            limit: 20,
            status: _selectedStatus,
          );
      if (!mounted || requestGeneration != _requestGeneration) return;
      setState(() {
        _rentals.addAll(result.rentals);
        _currentPage = result.pagination.page;
        _totalPages = result.pagination.totalPages;
        _totalCount = result.pagination.total;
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
      appBar: AppBar(
        title: const Text('My rentals'),
        actions: [
          IconButton(
            tooltip: 'Refresh rental history',
            onPressed: _isLoading ? null : () => _loadPage(reset: true),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadPage(reset: true),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(
            EbrsSpacing.page,
            EbrsSpacing.md,
            EbrsSpacing.page,
            EbrsSpacing.xl,
          ),
          children: [
            if (!_isLoading && _errorMessage == null && _rentals.isNotEmpty)
              Align(
                alignment: Alignment.centerRight,
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: EbrsSpacing.md,
                    vertical: EbrsSpacing.xs,
                  ),
                  decoration: BoxDecoration(
                    color: EbrsColors.white,
                    borderRadius: BorderRadius.circular(EbrsRadius.extraLarge),
                    border: Border.all(color: EbrsColors.border),
                  ),
                  child: Text(
                    '$_totalCount ${_totalCount == 1 ? 'ride' : 'rides'}',
                    style: Theme.of(context).textTheme.labelMedium,
                  ),
                ),
              ),
            const SizedBox(height: EbrsSpacing.md),
            Wrap(
              spacing: EbrsSpacing.sm,
              runSpacing: EbrsSpacing.sm,
              children: _statuses.entries.map((entry) {
                return FilterChip(
                  label: Text(entry.value),
                  selected: _selectedStatus == entry.key,
                  onSelected: (_) {
                    if (_selectedStatus == entry.key) return;
                    setState(() => _selectedStatus = entry.key);
                    _loadPage(reset: true);
                  },
                );
              }).toList(),
            ),
            const SizedBox(height: EbrsSpacing.lg),
            if (_isLoading)
              const Padding(
                padding: EdgeInsets.all(EbrsSpacing.xl),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (_errorMessage != null && _rentals.isEmpty)
              _HistoryError(
                message: _errorMessage!,
                onRetry: () => _loadPage(reset: true),
              )
            else if (_rentals.isEmpty)
              const _HistoryEmpty()
            else ...[
              for (final rental in _rentals)
                Padding(
                  padding: const EdgeInsets.only(bottom: EbrsSpacing.md),
                  child: _RentalCard(
                    rental: rental,
                    onTap: () => context.push(
                      AppRoutes.rentalHistoryDetail(rental.id),
                      extra: rental,
                    ),
                  ),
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

class _RentalCard extends StatelessWidget {
  const _RentalCard({required this.rental, required this.onTap});

  final Rental rental;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final title = 'Bicycle ${rental.bicycleCode}';
    return Semantics(
      button: true,
      label: '$title, ${_statusLabel(rental.status)}. View rental details.',
      child: Card(
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(EbrsRadius.large),
          child: Padding(
            padding: const EdgeInsets.all(EbrsSpacing.lg),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            title,
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                          const SizedBox(height: EbrsSpacing.xs),
                          Text(
                            '${_formatDate(rental.startTime)} · '
                            '${_formatDuration(rental.durationMinutes)}',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: EbrsSpacing.sm),
                    Text(
                      _formatAmount(rental.totalFee),
                      textAlign: TextAlign.end,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ],
                ),
                const SizedBox(height: EbrsSpacing.md),
                const Divider(height: 1),
                const SizedBox(height: EbrsSpacing.md),
                Wrap(
                  spacing: EbrsSpacing.sm,
                  runSpacing: EbrsSpacing.xs,
                  children: [
                    _StatusChip(
                      label: _statusLabel(rental.status),
                      status: rental.status,
                    ),
                    for (final payment in rental.payments)
                      _StatusChip(
                        label: 'Payment ${_statusLabel(payment.paymentStatus)}',
                        status: payment.paymentStatus,
                      ),
                  ],
                ),
                if (rental.payments.isEmpty) ...[
                  const SizedBox(height: EbrsSpacing.sm),
                  Text(
                    'Payment status unavailable',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.label, required this.status});

  final String label;
  final String status;

  @override
  Widget build(BuildContext context) {
    final colors = switch (status) {
      'PAID' ||
      'COMPLETED' => (EbrsColors.successBackground, EbrsColors.successText),
      'ACTIVE' ||
      'PENDING' => (EbrsColors.warningBackground, EbrsColors.warningText),
      'FAILED' ||
      'CANCELLED' => (EbrsColors.errorBackground, EbrsColors.errorText),
      _ => (EbrsColors.cardBackground, EbrsColors.secondaryText),
    };
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: EbrsSpacing.sm,
        vertical: EbrsSpacing.xs,
      ),
      decoration: BoxDecoration(
        color: colors.$1,
        borderRadius: BorderRadius.circular(EbrsRadius.extraLarge),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelMedium
            ?.copyWith(color: colors.$2),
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
          const Icon(Icons.directions_bike_outlined, size: 44),
          const SizedBox(height: EbrsSpacing.md),
          Text(
            'No rentals found',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: EbrsSpacing.xs),
          Text(
            'Your rides will appear here after you start a rental.',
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
          const Icon(Icons.cloud_off_outlined, size: 40),
          const SizedBox(height: EbrsSpacing.md),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: EbrsSpacing.md),
          OutlinedButton(onPressed: onRetry, child: const Text('Try again')),
        ],
      ),
    );
  }
}

String _statusLabel(String status) {
  if (status.isEmpty) return 'Unknown';
  return '${status[0]}${status.substring(1).toLowerCase()}';
}

String _formatAmount(double? amount) =>
    amount == null ? 'Fee unavailable' : '¥${amount.toStringAsFixed(2)}';

String _formatDuration(int? minutes) =>
    minutes == null ? 'Duration unavailable' : '$minutes min';

String _formatDate(DateTime value) {
  final date = value.toLocal();
  return '${date.year}-${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')}';
}
