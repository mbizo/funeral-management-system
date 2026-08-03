from decimal import Decimal
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    Client as PolicyClient,
    ClientGroup,
    CompanyProfile,
    FuneralCase,
    FuneralCaseExpense,
    PolicyChangeHistory,
    PolicyType,
    PremiumPayment,
)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SingleCompanyVisibilityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.company_a = CompanyProfile.objects.create(company_name="Company A", is_active=True)
        self.company_b = CompanyProfile.objects.create(company_name="Company B", is_active=True)
        self.user_a = User.objects.create_user(
            username="staff-a",
            password="pass",
            is_staff=True,
        )
        self.user_b = User.objects.create_user(
            username="staff-b",
            password="pass",
            is_staff=True,
        )
        self.admin_a = User.objects.create_user(
            username="admin-a",
            password="pass",
        )
        self.viewer_a = User.objects.create_user(
            username="viewer-a",
            password="pass",
        )
        self.unlinked_user = User.objects.create_user(
            username="unlinked",
            password="pass",
        )
        self.superuser = User.objects.create_superuser(
            username="root",
            password="pass",
            email="root@example.com",
        )
        self.group_a = ClientGroup.objects.create(
            company=self.company_a,
            name="A Group",
            group_type="Individual",
        )
        self.group_b = ClientGroup.objects.create(
            company=self.company_b,
            name="B Group",
            group_type="Individual",
        )
        self.client_a = PolicyClient.objects.create(
            company=self.company_a,
            group=self.group_a,
            name="Alice A",
            id_number="A001",
            phone="0811111111",
            address="A Street",
            monthly_premium=Decimal("10.00"),
        )
        self.client_b = PolicyClient.objects.create(
            company=self.company_b,
            group=self.group_b,
            name="Bob B",
            id_number="B001",
            phone="0822222222",
            address="B Street",
            monthly_premium=Decimal("20.00"),
        )
        PremiumPayment.objects.create(
            company=self.company_a,
            client=self.client_a,
            amount=Decimal("10.00"),
            month_number=1,
        )
        PremiumPayment.objects.create(
            company=self.company_b,
            client=self.client_b,
            amount=Decimal("20.00"),
            month_number=1,
        )
        self.client_a.policy_start_date = "2026-05-01"
        self.client_a.save(update_fields=["policy_start_date"])
        self.funeral_case = FuneralCase.objects.create(
            client=self.client_a,
            deceased_name="Alice A",
            date_of_death="2026-05-01",
            service_date="2026-05-05",
            service_location="Main Chapel",
            status=FuneralCase.STATUS_SERVED,
        )

    def test_client_list_shows_all_clients_to_logged_in_user(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("client_list"))
        self.assertContains(response, "Alice A")
        self.assertContains(response, "Bob B")

        self.client.force_login(self.user_b)
        response = self.client.get(reverse("client_list"))
        self.assertContains(response, "Bob B")
        self.assertContains(response, "Alice A")

    def test_backup_clients_export_includes_all_clients(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("backup_clients_csv"))
        content = response.content.decode()
        self.assertIn("Alice A", content)
        self.assertIn("Bob B", content)

    def test_premium_payment_report_export_includes_all_clients(self):
        self.client.force_login(self.user_b)
        response = self.client.get(reverse("premium_payment_report_export_csv"))
        content = response.content.decode()
        self.assertIn("Bob B", content)
        self.assertIn("Alice A", content)

    def test_unlinked_user_can_use_business_pages(self):
        self.client.force_login(self.unlinked_user)
        response = self.client.get(reverse("client_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alice A")
        self.assertContains(response, "Bob B")

    def test_receipt_page_is_print_to_pdf_ready(self):
        payment = PremiumPayment.objects.filter(client=self.client_a).first()

        self.client.force_login(self.user_a)
        response = self.client.get(reverse("premium_payment_receipt", args=[payment.id]))

        self.assertContains(response, "Print / Save as PDF")
        self.assertContains(response, f"PAY-{payment.id:06d}")
        self.assertContains(response, "Use Print / Save as PDF")
        self.assertContains(response, "Date Printed")
        self.assertContains(response, "Received By / Signature")

    def test_premium_payment_create_records_payment(self):
        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("premium_payment_create"),
            {
                "client": self.client_a.id,
                "amount": "15.50",
                "manual_receipt_number": "R-001",
                "month_number": "6",
            },
        )

        self.assertRedirects(response, reverse("premium_payment_list"))
        payment = PremiumPayment.objects.get(manual_receipt_number="R-001")
        self.assertEqual(payment.client, self.client_a)
        self.assertEqual(payment.amount, Decimal("15.50"))
        self.assertEqual(payment.month_number, 6)

    def test_premium_payment_create_rejects_invalid_amount(self):
        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("premium_payment_create"),
            {
                "client": self.client_a.id,
                "amount": "0",
                "manual_receipt_number": "R-002",
                "month_number": "6",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(PremiumPayment.objects.filter(manual_receipt_number="R-002").exists())

    def test_policy_document_page_is_print_to_pdf_ready(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("client_policy_document", args=[self.client_a.id]))

        self.assertContains(response, "Print / Save as PDF")
        self.assertContains(response, "Policy Document / Certificate")
        self.assertContains(response, "Alice A")
        self.assertContains(response, "Client Signature")

    def test_client_policy_change_creates_history_record(self):
        basic_policy = PolicyType.objects.create(
            plan_group="Demo",
            name="Basic",
            casket_type="Standard",
            monthly_premium=Decimal("10.00"),
            food_allowance=Decimal("100.00"),
            grocery_allowance=Decimal("50.00"),
            sum_assured=Decimal("1000.00"),
        )
        premium_policy = PolicyType.objects.create(
            plan_group="Demo",
            name="Premium",
            casket_type="Executive",
            monthly_premium=Decimal("25.00"),
            food_allowance=Decimal("250.00"),
            grocery_allowance=Decimal("100.00"),
            sum_assured=Decimal("2500.00"),
        )
        self.client_a.policy_type = basic_policy
        self.client_a.monthly_premium = basic_policy.monthly_premium
        self.client_a.save(update_fields=["policy_type", "monthly_premium"])

        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("client_update", args=[self.client_a.id]),
            {
                "agent": "",
                "group": self.group_a.id,
                "policy_type": premium_policy.id,
                "policy_change_effective_date": "2026-05-01",
                "policy_change_reason": "Client upgraded cover.",
                "name": self.client_a.name,
                "id_number": self.client_a.id_number,
                "phone": self.client_a.phone,
                "address": self.client_a.address,
                "email": self.client_a.email or "",
            },
        )

        self.assertRedirects(response, reverse("client_list"))
        self.client_a.refresh_from_db()
        self.assertEqual(self.client_a.policy_type, premium_policy)
        self.assertEqual(self.client_a.monthly_premium, Decimal("25.00"))

        change = PolicyChangeHistory.objects.get(client=self.client_a)
        self.assertEqual(change.old_policy_type, basic_policy)
        self.assertEqual(change.new_policy_type, premium_policy)
        self.assertEqual(change.old_monthly_premium, Decimal("10.00"))
        self.assertEqual(change.new_monthly_premium, Decimal("25.00"))
        self.assertEqual(str(change.effective_date), "2026-05-01")
        self.assertEqual(change.reason, "Client upgraded cover.")
        self.assertEqual(change.changed_by, self.user_a)

    def test_client_policy_unchanged_does_not_create_history_record(self):
        basic_policy = PolicyType.objects.create(
            plan_group="Demo",
            name="Basic",
            casket_type="Standard",
            monthly_premium=Decimal("10.00"),
            food_allowance=Decimal("100.00"),
            grocery_allowance=Decimal("50.00"),
            sum_assured=Decimal("1000.00"),
        )
        self.client_a.policy_type = basic_policy
        self.client_a.monthly_premium = basic_policy.monthly_premium
        self.client_a.save(update_fields=["policy_type", "monthly_premium"])

        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("client_update", args=[self.client_a.id]),
            {
                "agent": "",
                "group": self.group_a.id,
                "policy_type": basic_policy.id,
                "policy_change_effective_date": "2026-05-01",
                "policy_change_reason": "No product change.",
                "name": self.client_a.name,
                "id_number": self.client_a.id_number,
                "phone": self.client_a.phone,
                "address": self.client_a.address,
                "email": self.client_a.email or "",
            },
        )

        self.assertRedirects(response, reverse("client_list"))
        self.assertFalse(PolicyChangeHistory.objects.filter(client=self.client_a).exists())

    def test_funeral_case_detail_adds_expense(self):
        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("funeralcase_detail", args=[self.funeral_case.id]),
            {
                "expense_date": "2026-05-06",
                "category": FuneralCaseExpense.CATEGORY_CASKET,
                "description": "Standard casket",
                "amount": "350.75",
                "paid_to": "Casket Supplier",
                "reference_number": "EXP-001",
                "notes": "Paid on delivery",
            },
        )

        self.assertRedirects(response, reverse("funeralcase_detail", args=[self.funeral_case.id]))
        expense = FuneralCaseExpense.objects.get(funeral_case=self.funeral_case)
        self.assertEqual(expense.category, FuneralCaseExpense.CATEGORY_CASKET)
        self.assertEqual(expense.amount, Decimal("350.75"))
        self.assertEqual(expense.paid_to, "Casket Supplier")

    def test_claim_cost_report_and_export_include_expense_totals(self):
        FuneralCaseExpense.objects.create(
            funeral_case=self.funeral_case,
            expense_date="2026-05-06",
            category=FuneralCaseExpense.CATEGORY_CASKET,
            description="Standard casket",
            amount=Decimal("350.75"),
        )
        FuneralCaseExpense.objects.create(
            funeral_case=self.funeral_case,
            expense_date="2026-05-06",
            category=FuneralCaseExpense.CATEGORY_TRANSPORT,
            description="Hearse transport",
            amount=Decimal("90.25"),
        )

        self.client.force_login(self.user_a)
        response = self.client.get(reverse("claim_cost_report"))
        self.assertContains(response, "Alice A")
        self.assertContains(response, "441.00")
        self.assertContains(response, "Casket")
        self.assertContains(response, "Transport")

        response = self.client.get(reverse("claim_cost_report_export_csv"))
        content = response.content.decode()
        self.assertIn("Alice A", content)
        self.assertIn("441.00", content)
        self.assertIn("Casket: 350.75", content)
        self.assertIn("Transport: 90.25", content)

    def test_management_summary_report_and_export(self):
        PremiumPayment.objects.all().update(payment_date=date(2026, 4, 1))
        self.client_a.agent = None
        self.client_a.save(update_fields=["agent"])
        payment = PremiumPayment.objects.create(
            client=self.client_a,
            amount=Decimal("100.00"),
            month_number=1,
            commission_paid=True,
        )
        payment.payment_date = date(2026, 5, 10)
        payment.save(update_fields=["payment_date"])
        self.client_a.monthly_premium = Decimal("100.00")
        self.client_a.save(update_fields=["monthly_premium"])

        FuneralCaseExpense.objects.create(
            funeral_case=self.funeral_case,
            expense_date="2026-05-12",
            category=FuneralCaseExpense.CATEGORY_CASKET,
            amount=Decimal("30.00"),
        )

        self.client.force_login(self.user_a)
        response = self.client.get(
            reverse("management_summary_report"),
            {"date_from": "2026-05-01", "date_to": "2026-05-31"},
        )
        self.assertContains(response, "Total Premiums Collected")
        self.assertContains(response, "100.00")
        self.assertContains(response, "30.00")
        self.assertContains(response, "70.00")
        self.assertContains(response, "Served")

        response = self.client.get(
            reverse("management_summary_report_export_csv"),
            {"date_from": "2026-05-01", "date_to": "2026-05-31"},
        )
        content = response.content.decode()
        self.assertIn("Total Premiums Collected,100.00", content)
        self.assertIn("Total Funeral Claim Expenses,30.00", content)
        self.assertIn("Net Position,70.00", content)
