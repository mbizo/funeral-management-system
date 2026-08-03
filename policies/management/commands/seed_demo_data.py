from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from policies.models import (
    BulkPaymentBatch,
    Client,
    CompanyProfile,
    ClientGroup,
    FuneralCase,
    PolicyMember,
    PolicyType,
    PremiumPayment,
    SalesAgent,
)


class Command(BaseCommand):
    help = "Seed safe, idempotent demo data for customer demonstrations."

    def handle(self, *args, **options):
        with transaction.atomic():
            company = self.get_demo_company()
            agents = self.create_agents(company)
            groups = self.create_groups(company)
            policy_types = self.create_policy_types(company)
            clients = self.create_clients(company, agents, groups, policy_types)
            members = self.create_policy_members(company, clients)
            batches, payments = self.create_payments_and_batches(company, clients, groups)
            cases = self.create_funeral_cases(company, clients, members)

        self.stdout.write(self.style.SUCCESS("Demo data seeding complete."))
        self.stdout.write("")
        self.stdout.write("Summary:")
        self.stdout.write(f"- Agents created/updated: {len(agents)}")
        self.stdout.write(f"- Groups created/updated: {len(groups)}")
        self.stdout.write(f"- Clients created/updated: {len(clients)}")
        self.stdout.write(f"- Dependents created/updated: {len(members)}")
        self.stdout.write(f"- Payments created/updated: {len(payments)}")
        self.stdout.write(f"- Funeral cases created/updated: {len(cases)}")
        self.stdout.write(f"- Bulk batches created/updated: {len(batches)}")
        self.stdout.write("")
        self.stdout.write("The command is safe to run again. It reuses demo IDs, receipt numbers, and batch references.")

    def get_demo_company(self):
        company, _ = CompanyProfile.objects.update_or_create(
            company_name="Funeral Management System Demo Company",
            defaults={
                "address": "Demo Address",
                "phone": "0810000000",
                "email": "demo@example.com",
                "footer_note": "Demo company data for training and testing.",
                "is_active": True,
            },
        )
        return company

    def create_agents(self, company):
        agent_data = [
            ("John Moyo", "0812001001"),
            ("Sarah Banda", "0812001002"),
            ("Peter Ncube", "0812001003"),
            ("Memory Dube", "0812001004"),
            ("Tawanda Zhou", "0812001005"),
        ]

        agents = {}
        for name, phone in agent_data:
            agent, _ = SalesAgent.objects.get_or_create(company=company, name=name, defaults={"phone": phone})
            if not agent.phone:
                agent.phone = phone
                agent.save(update_fields=["phone"])
            agents[name] = agent
        return agents

    def create_groups(self, company):
        group_data = [
            {
                "name": "Individual Clients",
                "group_type": "Individual",
                "contact_person": "Front Office",
                "phone": "0813001001",
                "notes": "DEMO: Walk-in and individually paying clients.",
            },
            {
                "name": "Ministry of Education Stop Order",
                "group_type": "Workplace Stop Order",
                "contact_person": "Mrs Chikomo",
                "phone": "0813001002",
                "notes": "DEMO: Monthly payroll deduction group.",
            },
            {
                "name": "City Council Stop Order",
                "group_type": "Workplace Stop Order",
                "contact_person": "Mr Matongo",
                "phone": "0813001003",
                "notes": "DEMO: Municipal employee stop-order group.",
            },
            {
                "name": "Church Association Group",
                "group_type": "Church/Association",
                "contact_person": "Pastor Nyathi",
                "phone": "0813001004",
                "notes": "DEMO: Association members paying through group collections.",
            },
            {
                "name": "Factory Workers Group",
                "group_type": "Other",
                "contact_person": "Ms Charamba",
                "phone": "0813001005",
                "notes": "DEMO: Factory staff group collection.",
            },
        ]

        groups = {}
        for data in group_data:
            group, _ = ClientGroup.objects.update_or_create(
                company=company,
                name=data["name"],
                defaults={
                    "group_type": data["group_type"],
                    "contact_person": data["contact_person"],
                    "phone": data["phone"],
                    "notes": data["notes"],
                },
            )
            groups[group.name] = group
        return groups

    def create_policy_types(self, company):
        plan_data = [
            {
                "name": "Basic Plan",
                "casket_type": "Standard coffin",
                "includes_mourners_bus": False,
                "monthly_premium": Decimal("15.00"),
                "food_allowance": Decimal("150.00"),
                "grocery_allowance": Decimal("100.00"),
                "transport_benefit": "Local hearse transport within town limits.",
                "service_package": "Basic funeral setup with standard coffin and graveside support.",
                "waiting_period_days": 30,
                "max_dependents": 2,
                "sum_assured": Decimal("1200.00"),
                "notes": "Entry level cover for individual policyholders.",
            },
            {
                "name": "Standard Plan",
                "casket_type": "Executive coffin",
                "includes_mourners_bus": True,
                "monthly_premium": Decimal("25.00"),
                "food_allowance": Decimal("250.00"),
                "grocery_allowance": Decimal("180.00"),
                "transport_benefit": "Hearse/local transport plus mourners bus for local service.",
                "service_package": "Executive coffin, local transport, and standard family service support.",
                "waiting_period_days": 30,
                "max_dependents": 4,
                "sum_assured": Decimal("2500.00"),
                "notes": "Balanced family package with transport included.",
            },
            {
                "name": "Executive Plan",
                "casket_type": "Premium casket",
                "includes_mourners_bus": True,
                "monthly_premium": Decimal("40.00"),
                "food_allowance": Decimal("400.00"),
                "grocery_allowance": Decimal("300.00"),
                "transport_benefit": "Premium hearse, local transport, and mourners bus.",
                "service_package": "Premium casket, chapel setup, transport, and enhanced family support.",
                "waiting_period_days": 30,
                "max_dependents": 4,
                "sum_assured": Decimal("5000.00"),
                "notes": "Higher benefit package for larger funeral arrangements.",
            },
            {
                "name": "Family Plan",
                "casket_type": "Family service casket",
                "includes_mourners_bus": True,
                "monthly_premium": Decimal("35.00"),
                "food_allowance": Decimal("350.00"),
                "grocery_allowance": Decimal("250.00"),
                "transport_benefit": "Family hearse/local transport and mourners bus.",
                "service_package": "Family service casket with covered member service support.",
                "waiting_period_days": 30,
                "max_dependents": 6,
                "sum_assured": Decimal("4000.00"),
                "notes": "Designed for policyholders with several covered dependents.",
            },
        ]

        policy_types = {}
        for data in plan_data:
            policy_type, _ = PolicyType.objects.update_or_create(
                company=company,
                plan_group="Demo Funeral Assurance",
                name=data["name"],
                defaults=data,
            )
            policy_types[data["name"]] = policy_type
        return policy_types

    def create_clients(self, company, agents, groups, policy_types):
        today = date.today()
        names = [
            "Blessing Moyo",
            "Ruth Banda",
            "Farai Ncube",
            "Chipo Dube",
            "Tatenda Zhou",
            "Nyasha Sibanda",
            "Tendai Mlambo",
            "Grace Nyoni",
            "Kudakwashe Phiri",
            "Mavis Gumbo",
            "Collen Mapfumo",
            "Linda Maseko",
            "Joseph Mutasa",
            "Anna Chirwa",
            "Kelvin Gono",
            "Mercy Hove",
            "Leonard Mpofu",
            "Patience Ndlovu",
            "Brian Chari",
            "Eunice Zulu",
            "Victor Chuma",
            "Sandra Moyo",
            "Patrick Banda",
            "Agnes Ncube",
            "Michael Dube",
            "Rosemary Zhou",
            "Simbarashe Sibanda",
            "Nomsa Mlambo",
            "Douglas Nyoni",
            "Lydia Phiri",
        ]
        group_cycle = [
            "Individual Clients",
            "Ministry of Education Stop Order",
            "City Council Stop Order",
            "Church Association Group",
            "Factory Workers Group",
        ]
        agent_cycle = ["John Moyo", "Sarah Banda", "Peter Ncube", "Memory Dube", "Tawanda Zhou", None]
        plan_cycle = ["Basic Plan", "Standard Plan", "Executive Plan", "Family Plan"]
        manual_status_cycle = [None, None, None, "Lapsed", "Cancelled", "Reinstated"]

        clients = []
        for index, name in enumerate(names, start=1):
            policy_type = policy_types[plan_cycle[(index - 1) % len(plan_cycle)]]
            agent_name = agent_cycle[(index - 1) % len(agent_cycle)]
            manual_status = manual_status_cycle[(index - 1) % len(manual_status_cycle)]
            start_months_ago = 10 - ((index - 1) % 8)
            start_date = today - timedelta(days=30 * start_months_ago)
            id_number = f"DEMO-{index:04d}"

            client, _ = Client.objects.update_or_create(
                company=company,
                id_number=id_number,
                defaults={
                    "name": name,
                    "phone": f"0815{index:06d}",
                    "address": f"{100 + index} Demo Street, Sampletown",
                    "email": f"demo.client{index}@example.com",
                    "monthly_premium": policy_type.monthly_premium,
                    "policy_start_date": start_date,
                    "manual_status": manual_status,
                    "agent": agents[agent_name] if agent_name else None,
                    "group": groups[group_cycle[(index - 1) % len(group_cycle)]],
                    "policy_type": policy_type,
                },
            )
            clients.append(client)
        return clients

    def create_policy_members(self, company, clients):
        today = date.today()
        members = []
        relationship_patterns = [
            [],
            [("Spouse", "Spouse", 42)],
            [("Child", "Child", 12), ("Child", "Child", 8)],
            [("Spouse", "Spouse", 39), ("Child", "Child", 14), ("Parent", "Dependent", 68)],
            [("Child", "Child", 10), ("Parent", "Dependent", 71), ("Sibling", "Dependent", 64), ("Child", "Child", 6)],
        ]

        for index, client in enumerate(clients, start=1):
            pattern = relationship_patterns[(index - 1) % len(relationship_patterns)]
            for member_index, (label, relationship, age) in enumerate(pattern, start=1):
                member, _ = PolicyMember.objects.update_or_create(
                    company=company,
                    client=client,
                    full_name=f"{client.name.split()[0]} Demo {label} {member_index}",
                    defaults={
                        "relationship": relationship,
                        "date_of_birth": today - timedelta(days=365 * age),
                    },
                )
                members.append(member)

        if members:
            served_member = members[0]
            served_member.served = True
            served_member.date_served = today - timedelta(days=20)
            served_member.save(update_fields=["served", "date_served"])

        return members

    def create_payments_and_batches(self, company, clients, groups):
        today = date.today()
        payments = []

        batch_specs = [
            ("DEMO-BATCH-EXACT", "Ministry of Education Stop Order", Decimal("0.00"), "Exact received amount matches allocated payments."),
            ("DEMO-BATCH-SHORT", "City Council Stop Order", Decimal("-20.00"), "Shortfall: received amount is lower than allocated payments."),
            ("DEMO-BATCH-OVER", "Church Association Group", Decimal("30.00"), "Overpayment: received amount is higher than allocated payments."),
        ]

        batches = []
        batch_by_group = {}
        for reference, group_name, variance, note in batch_specs:
            group = groups[group_name]
            batch, _ = BulkPaymentBatch.objects.update_or_create(
                company=company,
                reference_number=reference,
                defaults={
                    "client_group": group,
                    "payment_date": today.replace(day=1),
                    "payment_month": today.month,
                    "payment_year": today.year,
                    "total_amount_received": Decimal("0.00"),
                    "notes": f"DEMO: {note}",
                },
            )
            batches.append(batch)
            batch_by_group[group_name] = (batch, variance)

        batch_allocations = {batch.id: Decimal("0.00") for batch in batches}

        for client_index, client in enumerate(clients, start=1):
            is_cancelled = client.manual_status == "Cancelled"
            is_lapsed = client.manual_status == "Lapsed"
            months_to_create = 8 if client_index <= 12 else 6

            for month_number in range(1, months_to_create + 1):
                if is_lapsed and month_number > 3:
                    continue

                payment_age_days = 30 * (months_to_create - month_number)
                if is_lapsed:
                    payment_age_days += 120
                payment_date = today - timedelta(days=payment_age_days)

                amount = client.monthly_premium
                receipt_prefix = self.receipt_prefix_for_client(client)
                receipt_number = f"DEMO-{receipt_prefix}-{client.id_number}-{month_number:02d}"
                batch = None

                if month_number == months_to_create and client.group.name in batch_by_group and not is_cancelled:
                    batch = batch_by_group[client.group.name][0]

                payment, _ = PremiumPayment.objects.update_or_create(
                    company=company,
                    manual_receipt_number=receipt_number,
                    defaults={
                        "client": client,
                        "bulk_batch": batch,
                        "amount": amount,
                        "payment_date": payment_date,
                        "month_number": month_number,
                        "commission_paid": month_number in [1, 2] and client_index % 4 == 0,
                    },
                )
                payments.append(payment)
                if payment.payment_date != payment_date:
                    payment.payment_date = payment_date
                    payment.save(update_fields=["payment_date"])
                if batch:
                    batch_allocations[batch.id] += amount

        for batch in batches:
            variance = next(item[2] for item in batch_specs if item[0] == batch.reference_number)
            batch.total_amount_received = batch_allocations[batch.id] + variance
            batch.save(update_fields=["total_amount_received"])

        return batches, payments

    def receipt_prefix_for_client(self, client):
        if client.group.group_type == "Workplace Stop Order":
            return "STOP"
        if client.group.group_type == "Church/Association":
            return "GROUP"
        return "IND"

    def create_funeral_cases(self, company, clients, members):
        today = date.today()
        case_specs = [
            (clients[0], clients[0].name, -60, -52, "Main Chapel", "DEMO: Served policyholder claim."),
            (clients[1], clients[1].name, -20, 8, "Northside Service Hall", "DEMO: Scheduled future service for policyholder."),
            (clients[2], self.member_name(members, clients[2]) or clients[2].name, -40, -35, "Family Homestead", "DEMO: Served dependent claim."),
            (clients[5], clients[5].name, -10, 12, "City Memorial Hall", "DEMO: Future service booking."),
            (clients[7], self.member_name(members, clients[7]) or clients[7].name, -90, -84, "Church Association Hall", "DEMO: Association member family claim."),
            (clients[10], clients[10].name, -15, -7, "Factory Community Centre", "DEMO: Recently served case."),
            (clients[12], self.member_name(members, clients[12]) or clients[12].name, -5, 5, "Council Cemetery Chapel", "DEMO: Upcoming dependent service."),
            (clients[17], clients[17].name, -140, -132, "Regional Chapel", "DEMO: Historic served claim."),
        ]

        cases = []
        for client, deceased_name, death_offset, service_offset, location, notes in case_specs:
            service_date = today + timedelta(days=service_offset)
            status = (
                FuneralCase.STATUS_SERVED
                if service_date <= today
                else FuneralCase.STATUS_SCHEDULED
            )
            funeral_case, _ = FuneralCase.objects.update_or_create(
                company=company,
                client=client,
                deceased_name=deceased_name,
                date_of_death=today + timedelta(days=death_offset),
                defaults={
                    "service_date": service_date,
                    "service_location": location,
                    "status": status,
                    "notes": notes,
                },
            )
            cases.append(funeral_case)
        return cases

    def member_name(self, members, client):
        for member in members:
            if member.client_id == client.id:
                return member.full_name
        return None
