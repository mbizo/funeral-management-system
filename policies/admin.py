from django.contrib import admin
from .models import (
    CompanyProfile,
    Client,
    ClientGroup,
    FuneralCase,
    FuneralCaseExpense,
    Payment,
    SalesAgent,
    PremiumPayment,
    BulkPaymentBatch,
    PolicyType,
    PolicyMember,
    PolicyChangeHistory,
    UserCompanyProfile,
)


class TenantScopedAdmin(admin.ModelAdmin):
    company_filter_field = "company"

    def get_company(self, request):
        return None

    def get_queryset(self, request):
        return super().get_queryset(request)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {
            'fields': ('company_name', 'logo', 'address', 'phone', 'email', 'footer_note')
        }),
    )
    readonly_fields = ('created_at', 'updated_at')
    list_display = ('company_name', 'phone', 'email', 'updated_at')
    search_fields = ('company_name', 'phone', 'email')

    def get_queryset(self, request):
        return super().get_queryset(request)

    def has_add_permission(self, request):
        return super().has_add_permission(request)


@admin.register(UserCompanyProfile)
class UserCompanyProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'role', 'is_active', 'created_at')
    list_filter = ('company', 'role', 'is_active')
    search_fields = ('user__username', 'user__email', 'company__company_name')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'company')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(SalesAgent)
class SalesAgentAdmin(TenantScopedAdmin):
    list_display = ('name', 'phone', 'company')
    list_filter = ('company',)
    search_fields = ('name', 'phone')


@admin.register(ClientGroup)
class ClientGroupAdmin(TenantScopedAdmin):
    list_display = ('name', 'group_type', 'company', 'phone')
    list_filter = ('company', 'group_type')
    search_fields = ('name', 'contact_person', 'phone')


@admin.register(PolicyType)
class PolicyTypeAdmin(TenantScopedAdmin):
    list_display = (
        'company',
        'plan_group',
        'name',
        'monthly_premium',
        'casket_type',
        'food_allowance',
        'grocery_allowance',
        'includes_mourners_bus',
        'waiting_period_days',
        'max_dependents',
    )
    list_filter = ('company', 'plan_group', 'includes_mourners_bus')
    search_fields = ('plan_group', 'name', 'casket_type', 'transport_benefit', 'service_package')
    fieldsets = (
        ('Product', {
            'fields': ('plan_group', 'name', 'monthly_premium', 'sum_assured')
        }),
        ('Funeral Benefits', {
            'fields': (
                'casket_type',
                'food_allowance',
                'grocery_allowance',
                'includes_mourners_bus',
                'transport_benefit',
                'service_package',
            )
        }),
        ('Rules', {
            'fields': ('waiting_period_days', 'max_dependents')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )
@admin.register(Client)
class ClientAdmin(TenantScopedAdmin):
    list_display = ('name', 'id_number', 'company', 'group', 'agent', 'monthly_premium')
    list_filter = ('company', 'group', 'agent')
    search_fields = ('name', 'id_number', 'phone', 'email')


@admin.register(FuneralCase)
class FuneralCaseAdmin(TenantScopedAdmin):
    list_display = ('deceased_name', 'client', 'company', 'status', 'service_date')
    list_filter = ('company', 'status')
    search_fields = ('deceased_name', 'client__name')


@admin.register(FuneralCaseExpense)
class FuneralCaseExpenseAdmin(admin.ModelAdmin):
    list_display = (
        'funeral_case',
        'category',
        'amount',
        'expense_date',
        'paid_to',
        'reference_number',
        'created_at',
    )
    list_filter = ('category', 'expense_date')
    search_fields = (
        'funeral_case__deceased_name',
        'funeral_case__client__name',
        'description',
        'paid_to',
        'reference_number',
        'notes',
    )
    readonly_fields = ('created_at',)


@admin.register(Payment)
class PaymentAdmin(TenantScopedAdmin):
    list_display = ('funeral_case', 'amount', 'date_paid', 'company')
    list_filter = ('company',)


@admin.register(PremiumPayment)
class PremiumPaymentAdmin(TenantScopedAdmin):
    list_display = ('client', 'amount', 'payment_date', 'month_number', 'commission_paid', 'company')
    list_filter = ('company', 'commission_paid', 'payment_date')
    search_fields = ('client__name', 'manual_receipt_number')


@admin.register(BulkPaymentBatch)
class BulkPaymentBatchAdmin(TenantScopedAdmin):
    list_display = ('client_group', 'payment_month', 'payment_year', 'total_amount_received', 'company')
    list_filter = ('company', 'payment_year', 'payment_month')


@admin.register(PolicyMember)
class PolicyMemberAdmin(TenantScopedAdmin):
    list_display = ('full_name', 'client', 'relationship', 'served', 'company')
    list_filter = ('company', 'relationship', 'served')
    search_fields = ('full_name', 'client__name')


@admin.register(PolicyChangeHistory)
class PolicyChangeHistoryAdmin(TenantScopedAdmin):
    list_display = (
        'company',
        'client',
        'old_policy_type',
        'new_policy_type',
        'old_monthly_premium',
        'new_monthly_premium',
        'effective_date',
        'changed_by',
        'created_at',
    )
    list_filter = ('company', 'effective_date', 'old_policy_type', 'new_policy_type')
    search_fields = ('client__name', 'reason', 'changed_by__username')
    readonly_fields = ('created_at',)
