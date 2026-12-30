import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../../authentication/domain/customer_user.dart';
import '../../../authentication/presentation/providers/auth_session_provider.dart';
import '../../domain/customer_profile.dart';
import '../providers/profile_providers.dart';

class ProfilePage extends ConsumerWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(profileProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Profile'),
        actions: [
          IconButton(
            tooltip: 'Refresh profile',
            onPressed: () => ref.invalidate(profileProvider),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: () async => ref.invalidate(profileProvider),
          child: profile.when(
            loading: () => ListView(
              physics: AlwaysScrollableScrollPhysics(),
              children: [
                SizedBox(
                  height: 240,
                  child: Center(child: CircularProgressIndicator()),
                ),
              ],
            ),
            error: (error, stackTrace) => ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.all(EbrsSpacing.page),
              children: [
                _ProfileError(
                  message: error is ApiException
                      ? error.message
                      : 'Could not load your profile. Please try again.',
                  onRetry: () => ref.invalidate(profileProvider),
                ),
              ],
            ),
            data: (value) => ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.all(EbrsSpacing.page),
              children: [
                Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 430),
                    child: _ProfileContent(
                      profile: value,
                      onEditName: () => _editName(context, ref, value),
                      onLogout: () => _confirmLogout(context, ref),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _editName(
    BuildContext context,
    WidgetRef ref,
    CustomerProfile profile,
  ) async {
    final updatedName = await showDialog<String>(
      context: context,
      builder: (context) => _EditNameDialog(
        initialName: profile.name,
        onSave: (name) async {
          final updated = await ref
              .read(profileRepositoryProvider)
              .updateName(name);
          ref
              .read(authSessionProvider.notifier)
              .markAuthenticated(
                CustomerUser(
                  id: updated.id,
                  name: updated.name,
                  email: updated.email,
                  role: updated.role,
                ),
              );
          ref.invalidate(profileProvider);
        },
      ),
    );
    if (updatedName != null && context.mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Name updated')));
    }
  }

  Future<void> _confirmLogout(BuildContext context, WidgetRef ref) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Sign out?'),
        content: const Text(
          'You will need to sign in again to start a new rental.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: EbrsColors.errorText,
            ),
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Sign out'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await ref.read(authSessionProvider.notifier).logout();
    }
  }
}

class _ProfileContent extends StatelessWidget {
  const _ProfileContent({
    required this.profile,
    required this.onEditName,
    required this.onLogout,
  });

  final CustomerProfile profile;
  final VoidCallback onEditName;
  final VoidCallback onLogout;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(EbrsSpacing.lg),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 32,
                  backgroundColor: EbrsColors.purpleTint,
                  child: Text(
                    _initials(profile.name),
                    style: Theme.of(context).textTheme.titleLarge
                        ?.copyWith(color: EbrsColors.primaryPurple),
                  ),
                ),
                const SizedBox(width: EbrsSpacing.lg),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        profile.name,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: EbrsSpacing.xs),
                      Text(
                        profile.email,
                        style: Theme.of(context).textTheme.bodyMedium,
                        softWrap: true,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: EbrsSpacing.lg),
        Text(
          'Personal information',
          style: Theme.of(context).textTheme.labelMedium,
        ),
        const SizedBox(height: EbrsSpacing.sm),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(
                  Icons.badge_outlined,
                  color: EbrsColors.primaryPink,
                ),
                title: const Text('Full name'),
                subtitle: Text(profile.name),
                trailing: TextButton(
                  onPressed: onEditName,
                  child: const Text('Edit'),
                ),
                minTileHeight: 64,
              ),
              const Divider(height: 1, indent: EbrsSpacing.page),
              ListTile(
                leading: const Icon(Icons.email_outlined),
                title: const Text('Email'),
                subtitle: Text(profile.email),
                minTileHeight: 64,
              ),
            ],
          ),
        ),
        const SizedBox(height: EbrsSpacing.lg),
        Text('Account', style: Theme.of(context).textTheme.labelMedium),
        const SizedBox(height: EbrsSpacing.sm),
        Card(
          child: Column(
            children: [
              ListTile(
                title: const Text('Account ID'),
                subtitle: SelectableText(profile.id),
              ),
              const Divider(height: 1, indent: EbrsSpacing.page),
              ListTile(
                title: const Text('Registered'),
                subtitle: Text(_formatDate(profile.createdAt)),
              ),
            ],
          ),
        ),
        const SizedBox(height: EbrsSpacing.lg),
        Text('Security', style: Theme.of(context).textTheme.labelMedium),
        const SizedBox(height: EbrsSpacing.sm),
        Card(
          child: ListTile(
            leading: const Icon(Icons.logout, color: EbrsColors.errorText),
            title: const Text('Sign out'),
            trailing: const Icon(Icons.chevron_right),
            onTap: onLogout,
            minTileHeight: 56,
          ),
        ),
      ],
    );
  }
}

class _ProfileError extends StatelessWidget {
  const _ProfileError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(EbrsSpacing.xl),
      child: Column(
        children: [
          const Icon(Icons.cloud_off_outlined, size: 44),
          const SizedBox(height: EbrsSpacing.md),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: EbrsSpacing.md),
          OutlinedButton(onPressed: onRetry, child: const Text('Try again')),
        ],
      ),
    );
  }
}

class _EditNameDialog extends StatefulWidget {
  const _EditNameDialog({required this.initialName, required this.onSave});

  final String initialName;
  final Future<void> Function(String name) onSave;

  @override
  State<_EditNameDialog> createState() => _EditNameDialogState();
}

class _EditNameDialogState extends State<_EditNameDialog> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _controller;
  var _isSaving = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.initialName);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Edit full name'),
      content: SingleChildScrollView(
        child: Form(
          key: _formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextFormField(
                controller: _controller,
                autofocus: true,
                maxLength: 120,
                textCapitalization: TextCapitalization.words,
                decoration: const InputDecoration(labelText: 'Full name'),
                validator: (value) {
                  final name = value?.trim() ?? '';
                  if (name.isEmpty) return 'Enter your name.';
                  if (name.length > 120) {
                    return 'Name must be 120 characters or fewer.';
                  }
                  return null;
                },
              ),
              if (_errorMessage != null) ...[
                const SizedBox(height: EbrsSpacing.sm),
                Text(
                  _errorMessage!,
                  style: const TextStyle(color: EbrsColors.errorText),
                ),
              ],
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _isSaving ? null : () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: _isSaving ? null : _submit,
          child: _isSaving
              ? const SizedBox(
                  width: 20,
                  height: 20,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Text('Save'),
        ),
      ],
    );
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _isSaving = true;
      _errorMessage = null;
    });
    try {
      await widget.onSave(_controller.text.trim());
      if (mounted) Navigator.of(context).pop(_controller.text.trim());
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _errorMessage = error.message;
          _isSaving = false;
        });
      }
    }
  }
}

String _initials(String name) {
  final parts = name.trim().split(RegExp(r'\s+'));
  if (parts.isEmpty || parts.first.isEmpty) return 'EB';
  final first = parts.first.substring(0, 1).toUpperCase();
  final last = parts.length > 1 ? parts.last.substring(0, 1).toUpperCase() : '';
  return '$first$last';
}

String _formatDate(DateTime value) {
  final date = value.toLocal();
  return '${date.year}-${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')}';
}
