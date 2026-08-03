from django.db import models
from django.db.models import Q
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class CompanyProfile(models.Model):
    company_name = models.CharField(max_length=150, default="Funeral Management System")
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    logo = models.FileField(upload_to="company_logos/", blank=True, null=True)
    footer_note = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        ordering = ["company_name"]

    def __str__(self):
        return self.company_name or "Funeral Management System"


class UserCompanyProfile(models.Model):
    ROLE_OWNER = "Owner"
    ROLE_ADMIN = "Admin"
    ROLE_STAFF = "Staff"
    ROLE_VIEWER = "Viewer"

    ROLE_CHOICES = [
        (ROLE_OWNER, ROLE_OWNER),
        (ROLE_ADMIN, ROLE_ADMIN),
        (ROLE_STAFF, ROLE_STAFF),
        (ROLE_VIEWER, ROLE_VIEWER),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    company = models.ForeignKey(CompanyProfile, on_delete=models.CASCADE, related_name="user_memberships")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STAFF)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "User Company Profile"
        verbose_name_plural = "User Company Profiles"
        constraints = [
            models.UniqueConstraint(fields=["user", "company"], name="unique_user_company_profile"),
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_active=True),
                name="unique_active_company_per_user",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.company} ({self.role})"


class SalesAgent(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return self.name

class PolicyType(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    plan_group = models.CharField(max_length=100, default="Decavine Plan")
    name = models.CharField(max_length=100)
    casket_type = models.CharField(max_length=100)
    includes_mourners_bus = models.BooleanField(default=False)
    monthly_premium = models.DecimalField(max_digits=10, decimal_places=2)
    food_allowance = models.DecimalField(max_digits=10, decimal_places=2)
    grocery_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    transport_benefit = models.CharField(max_length=200, blank=True)
    service_package = models.TextField(blank=True)
    waiting_period_days = models.PositiveIntegerField(default=30)
    max_dependents = models.PositiveIntegerField(default=4)
    sum_assured = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)

    def mourners_transport_display(self):
        return "Included" if self.includes_mourners_bus else "Not included"

    def __str__(self):
        return f"{self.plan_group} - {self.name}"


class ClientGroup(models.Model):
    GROUP_TYPE_CHOICES = [
        ('Individual', 'Individual'),
        ('Workplace Stop Order', 'Workplace Stop Order'),
        ('Church/Association', 'Church/Association'),
        ('Other', 'Other'),
    ]

    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    name = models.CharField(max_length=100)
    group_type = models.CharField(max_length=30, choices=GROUP_TYPE_CHOICES, default='Individual')
    contact_person = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "name"], name="unique_client_group_per_company"),
        ]


class Client(models.Model):
    LAPSE_DAYS = 60
    WAITING_PERIOD_DAYS = 30

    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Lapsed', 'Lapsed'),
        ('Cancelled', 'Cancelled'),
        ('Reinstated', 'Reinstated'),
    ]

    POLICY_STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Active - Waiting Period', 'Active - Waiting Period'),
        ('Lapsed', 'Lapsed'),
        ('Cancelled', 'Cancelled'),
    ]

    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    agent = models.ForeignKey(SalesAgent, on_delete=models.SET_NULL, blank=True, null=True)
    group = models.ForeignKey(ClientGroup, on_delete=models.PROTECT)
    policy_type = models.ForeignKey(PolicyType, on_delete=models.SET_NULL, blank=True, null=True)
    name = models.CharField(max_length=100)
    id_number = models.CharField(max_length=20)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    email = models.EmailField(blank=True, null=True)
    monthly_premium = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    policy_start_date = models.DateField(blank=True, null=True)

    manual_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        blank=True,
        null=True
    )

    def latest_payment(self):
        return self.premiumpayment_set.order_by('-payment_date', '-id').first()

    def first_payment(self):
        return self.premiumpayment_set.order_by('payment_date', 'id').first()

    def waiting_period_start_date(self):
        first_payment = self.first_payment()
        return self.policy_start_date or (first_payment.payment_date if first_payment else None)

    def is_in_waiting_period(self, as_of=None):
        from datetime import date, timedelta

        as_of = as_of or date.today()
        waiting_period_start = self.waiting_period_start_date()

        if not waiting_period_start:
            return False

        return as_of < waiting_period_start + timedelta(days=self.WAITING_PERIOD_DAYS)

    def current_policy_status(self, as_of=None):
        from datetime import date

        as_of = as_of or date.today()

        if self.manual_status == "Cancelled":
            return "Cancelled"

        last_payment = self.latest_payment()

        if not last_payment:
            if not self.policy_start_date:
                return "Lapsed"

            days_since_start = (as_of - self.policy_start_date).days

            if days_since_start > self.LAPSE_DAYS:
                return "Lapsed"

            if self.is_in_waiting_period(as_of):
                return "Active - Waiting Period"

            return "Active"

        days_since_payment = (as_of - last_payment.payment_date).days

        if days_since_payment > self.LAPSE_DAYS:
            return "Lapsed"

        if self.is_in_waiting_period(as_of):
            return "Active - Waiting Period"

        return "Active"

    def policy_status(self):
        return self.current_policy_status()

    def policy_status_display(self):
        return self.current_policy_status()

    def is_cancelled(self):
        return self.current_policy_status() == "Cancelled"

    def is_lapsed(self):
        return self.current_policy_status() == "Lapsed"

    def is_active(self):
        return self.current_policy_status() in ["Active", "Active - Waiting Period"]

    def total_paid(self):
        return sum(
            (payment.amount for payment in self.premiumpayment_set.all()),
            Decimal('0.00')
        )

    def arrears_info(self, as_of=None):
        from datetime import date

        as_of = as_of or date.today()
        payments = list(self.premiumpayment_set.all().order_by('payment_date', 'id'))
        latest_payment = payments[-1] if payments else None
        start_date = self.policy_start_date

        if not start_date and latest_payment:
            start_date = latest_payment.payment_date

        if not start_date:
            total_paid = sum((payment.amount for payment in payments), Decimal('0.00'))
            status = "Cancelled" if self.is_cancelled() else "Up to date"

            return {
                "expected_months": 0,
                "months_paid": 0,
                "months_missed": 0,
                "total_expected": Decimal('0.00'),
                "total_paid": total_paid,
                "outstanding_balance": Decimal('0.00'),
                "latest_payment": latest_payment,
                "status": status,
            }

        end_date = as_of
        if self.is_cancelled():
            end_date = latest_payment.payment_date if latest_payment else start_date

        start_year = start_date.year
        start_month = start_date.month
        end_year = end_date.year
        end_month = end_date.month

        expected_month_keys = []
        year = start_year
        month = start_month

        while (year, month) <= (end_year, end_month):
            expected_month_keys.append((year, month))
            month += 1
            if month > 12:
                month = 1
                year += 1

        expected_month_set = set(expected_month_keys)
        paid_month_keys = {
            (payment.payment_date.year, payment.month_number)
            for payment in payments
            if (payment.payment_date.year, payment.month_number) in expected_month_set
        }
        paid_payments = [
            payment for payment in payments
            if (payment.payment_date.year, payment.month_number) in expected_month_set
        ]

        expected_months = len(expected_month_keys)
        months_paid = len(paid_month_keys)
        months_missed = expected_months - months_paid
        total_expected = self.monthly_premium * Decimal(expected_months)
        total_paid = sum((payment.amount for payment in paid_payments), Decimal('0.00'))
        outstanding_balance = total_expected - total_paid

        if outstanding_balance < Decimal('0.00'):
            outstanding_balance = Decimal('0.00')

        if self.is_cancelled():
            status = "Cancelled"
        elif outstanding_balance > Decimal('0.00') or months_missed > 0:
            status = "In arrears"
        else:
            status = "Up to date"

        return {
            "expected_months": expected_months,
            "months_paid": months_paid,
            "months_missed": months_missed,
            "total_expected": total_expected,
            "total_paid": total_paid,
            "outstanding_balance": outstanding_balance,
            "latest_payment": latest_payment,
            "status": status,
        }

    def policy_status_badge_class(self):
        status = self.policy_status()

        if status == "Active":
            return "status-active"

        if status == "Active - Waiting Period":
            return "status-waiting"

        if status == "Cancelled":
            return "status-cancelled"

        return "status-lapsed"

    def claim_eligibility_info(self):
        from datetime import date, timedelta

        if self.is_cancelled():
            return {
                "eligible": False,
                "message": "Policy is cancelled.",
                "days_remaining": None
            }

        if self.is_lapsed():
            return {
                "eligible": False,
                "message": "Policy is lapsed because there is no recent premium payment.",
                "days_remaining": None
            }

        first_payment = self.first_payment()

        if not first_payment:
            return {
                "eligible": False,
                "message": "No premium payment made yet.",
                "days_remaining": None
            }

        waiting_period_start = self.policy_start_date or first_payment.payment_date
        eligible_date = waiting_period_start + timedelta(days=self.WAITING_PERIOD_DAYS)
        today = date.today()

        if today >= eligible_date:
            return {
                "eligible": True,
                "message": "Policyholder/spouse/children are eligible for claims.",
                "days_remaining": 0
            }

        days_remaining = (eligible_date - today).days

        return {
            "eligible": False,
            "message": "Waiting period still active.",
            "days_remaining": days_remaining
        }

    def member_claim_eligibility_info(self, member):
        from datetime import date, timedelta

        if member.served:
            return {
                "eligible": False,
                "message": "This policy member has already been served.",
                "days_remaining": None
            }

        if self.is_cancelled():
            return {
                "eligible": False,
                "message": "Policy is cancelled.",
                "days_remaining": None
            }

        if self.is_lapsed():
            return {
                "eligible": False,
                "message": "Policy is lapsed because there is no recent premium payment.",
                "days_remaining": None
            }

        first_payment = self.first_payment()

        if not first_payment:
            return {
                "eligible": False,
                "message": "No premium payment made yet.",
                "days_remaining": None
            }

        waiting_days = 180 if member.relationship == "Dependent" else self.WAITING_PERIOD_DAYS
        waiting_period_start = self.policy_start_date or first_payment.payment_date
        eligible_date = waiting_period_start + timedelta(days=waiting_days)
        today = date.today()

        if today >= eligible_date:
            return {
                "eligible": True,
                "message": f"{member.relationship} is eligible for claim service.",
                "days_remaining": 0
            }

        days_remaining = (eligible_date - today).days

        return {
            "eligible": False,
            "message": f"{member.relationship} waiting period still active.",
            "days_remaining": days_remaining
        }

    def __str__(self):
        return self.name


class PolicyMember(models.Model):
    RELATIONSHIP_CHOICES = [
        ('Spouse', 'Spouse'),
        ('Child', 'Child'),
        ('Dependent', 'Dependent'),
    ]

    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES)
    date_of_birth = models.DateField(blank=True, null=True)

    served = models.BooleanField(default=False)
    date_served = models.DateField(blank=True, null=True)

    def __str__(self):
        return f"{self.full_name} - {self.relationship}"


class PolicyChangeHistory(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='policy_change_history'
    )
    old_policy_type = models.ForeignKey(
        PolicyType,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='old_policy_changes'
    )
    new_policy_type = models.ForeignKey(
        PolicyType,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='new_policy_changes'
    )
    old_monthly_premium = models.DecimalField(max_digits=10, decimal_places=2)
    new_monthly_premium = models.DecimalField(max_digits=10, decimal_places=2)
    effective_date = models.DateField(default=timezone.localdate)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )

    class Meta:
        ordering = ['-effective_date', '-created_at']

    def __str__(self):
        return f"{self.client} policy change on {self.effective_date}"


class PremiumPayment(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    bulk_batch = models.ForeignKey(
        'BulkPaymentBatch',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='premium_payments'
    )
    manual_receipt_number = models.CharField(max_length=50, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField(auto_now_add=True)
    month_number = models.PositiveIntegerField()
    commission_paid = models.BooleanField(default=False)

    def commission_rate(self):
        if self.client.manual_status == "Cancelled" and not self.commission_paid:
            return Decimal('0.00')

        if not self.client.agent:
            return Decimal('0.00')

        if self.month_number == 1:
            return Decimal('0.50')
        elif self.month_number == 2:
            return Decimal('0.50')
        elif self.month_number in [3, 4, 5, 6]:
            return Decimal('0.25')
        return Decimal('0.00')

    def commission_amount(self):
        return self.client.monthly_premium * self.commission_rate()

    def commission_percentage(self):
        return self.commission_rate() * Decimal('100')

    def __str__(self):
        return f"{self.client.name} - {self.amount}"


class BulkPaymentBatch(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    client_group = models.ForeignKey(ClientGroup, on_delete=models.PROTECT)
    payment_date = models.DateField()
    payment_month = models.PositiveIntegerField()
    payment_year = models.PositiveIntegerField()
    total_amount_received = models.DecimalField(max_digits=10, decimal_places=2)
    reference_number = models.CharField(max_length=100, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def amount_allocated(self):
        total = self.premium_payments.aggregate(
            models.Sum('amount')
        )['amount__sum']
        return total or Decimal('0.00')

    def variance(self):
        return self.total_amount_received - self.amount_allocated()

    def __str__(self):
        return f"{self.client_group.name} - {self.payment_month}/{self.payment_year}"


class FuneralCase(models.Model):
    STATUS_SUBMITTED = "Submitted"
    STATUS_UNDER_REVIEW = "Under Review"
    STATUS_APPROVED = "Approved"
    STATUS_REJECTED = "Rejected"
    STATUS_SCHEDULED = "Scheduled"
    STATUS_SERVED = "Served"

    STATUS_CHOICES = [
        (STATUS_SUBMITTED, STATUS_SUBMITTED),
        (STATUS_UNDER_REVIEW, STATUS_UNDER_REVIEW),
        (STATUS_APPROVED, STATUS_APPROVED),
        (STATUS_REJECTED, STATUS_REJECTED),
        (STATUS_SCHEDULED, STATUS_SCHEDULED),
        (STATUS_SERVED, STATUS_SERVED),
    ]

    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    policy_member = models.ForeignKey(
        PolicyMember,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='funeral_cases'
    )
    deceased_name = models.CharField(max_length=100)
    date_of_death = models.DateField()
    service_date = models.DateField(blank=True, null=True)
    service_location = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SUBMITTED)
    rejection_reason = models.TextField(blank=True)
    eligibility_checked_at = models.DateTimeField(blank=True, null=True)
    eligibility_result = models.BooleanField(blank=True, null=True)
    eligibility_message = models.TextField(blank=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    served_at = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def eligibility_info(self):
        if self.policy_member:
            return self.client.member_claim_eligibility_info(self.policy_member)

        return self.client.claim_eligibility_info()

    def refresh_eligibility_snapshot(self):
        eligibility_info = self.eligibility_info()
        self.eligibility_checked_at = timezone.now()
        self.eligibility_result = eligibility_info["eligible"]
        self.eligibility_message = eligibility_info["message"]
        return eligibility_info

    def status_badge_class(self):
        if self.status == self.STATUS_APPROVED:
            return "status-active"
        if self.status == self.STATUS_REJECTED:
            return "status-lapsed"
        if self.status == self.STATUS_SERVED:
            return "status-cancelled"
        if self.status in [self.STATUS_UNDER_REVIEW, self.STATUS_SCHEDULED]:
            return "status-waiting"
        return "status-submitted"

    def __str__(self):
        return self.deceased_name


class FuneralCaseExpense(models.Model):
    CATEGORY_CASKET = "Casket"
    CATEGORY_FOOD_ALLOWANCE = "Food Allowance"
    CATEGORY_GROCERY_ALLOWANCE = "Grocery Allowance"
    CATEGORY_TRANSPORT = "Transport"
    CATEGORY_GRAVE_SERVICES = "Grave Services"
    CATEGORY_CASH_PAYOUT = "Cash Payout"
    CATEGORY_OTHER = "Other"

    CATEGORY_CHOICES = [
        (CATEGORY_CASKET, CATEGORY_CASKET),
        (CATEGORY_FOOD_ALLOWANCE, CATEGORY_FOOD_ALLOWANCE),
        (CATEGORY_GROCERY_ALLOWANCE, CATEGORY_GROCERY_ALLOWANCE),
        (CATEGORY_TRANSPORT, CATEGORY_TRANSPORT),
        (CATEGORY_GRAVE_SERVICES, CATEGORY_GRAVE_SERVICES),
        (CATEGORY_CASH_PAYOUT, CATEGORY_CASH_PAYOUT),
        (CATEGORY_OTHER, CATEGORY_OTHER),
    ]

    funeral_case = models.ForeignKey(
        FuneralCase,
        on_delete=models.CASCADE,
        related_name="expenses",
    )
    expense_date = models.DateField(default=timezone.localdate)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    description = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_to = models.CharField(max_length=150, blank=True)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-expense_date", "-created_at"]

    def __str__(self):
        return f"{self.funeral_case} - {self.category} - {self.amount}"


class Payment(models.Model):
    company = models.ForeignKey(CompanyProfile, on_delete=models.PROTECT, blank=True, null=True)
    funeral_case = models.ForeignKey(FuneralCase, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date_paid = models.DateField(auto_now_add=True)
    method = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.funeral_case.deceased_name} - {self.amount}"

