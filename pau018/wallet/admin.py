from django.contrib import admin

from .models import Transaction, Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("wallet_id", "user", "balance_paisa", "created_at")
    search_fields = ("wallet_id", "user__username", "user__first_name", "user__last_name")
    readonly_fields = ("created_at",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "kind",
        "sender",
        "receiver",
        "amount_paisa",
        "created_at",
    )
    list_filter = ("kind", "created_at")
    search_fields = ("reference", "note", "sender__username", "receiver__username")
    readonly_fields = ("reference", "request_id", "created_at")
