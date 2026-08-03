import csv
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from .models import Client, ClientGroup, FuneralCase, FuneralCaseExpense, Payment, SalesAgent, PremiumPayment, BulkPaymentBatch, PolicyType, PolicyMember, PolicyChangeHistory
from django.db.models import Sum
from calendar import month_name, monthrange
from datetime import date
from decimal import Decimal, InvalidOperation


def csv_response(filename):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def clients_for_request(request):
    return Client.objects.all()


def groups_for_request(request):
    return ClientGroup.objects.all()


def agents_for_request(request):
    return SalesAgent.objects.all()


def policy_types_for_request(request):
    return PolicyType.objects.all()


def payments_for_request(request):
    return PremiumPayment.objects.all()


def batches_for_request(request):
    return BulkPaymentBatch.objects.all()


def cases_for_request(request):
    return FuneralCase.objects.all()


def expenses_for_request(request):
    return FuneralCaseExpense.objects.all()


def members_for_request(request):
    return PolicyMember.objects.all()


@staff_member_required(login_url='login')
def backup_data(request):
    return render(request, 'backup_data.html')


def demo_guide(request):
    return render(request, 'demo_guide.html')


@staff_member_required(login_url='login')
def backup_clients_csv(request):
    response = csv_response('backup-clients.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Name',
        'ID Number',
        'Phone',
        'Address',
        'Email',
        'Monthly Premium',
        'Policy Start Date',
        'Manual Status',
        'Policy Status',
        'Sales Agent',
        'Client Group',
        'Policy Type',
    ])

    clients = clients_for_request(request).select_related('agent', 'group', 'policy_type').order_by('name')
    for client in clients:
        writer.writerow([
            client.id,
            client.name,
            client.id_number,
            client.phone,
            client.address,
            client.email or '',
            client.monthly_premium,
            client.policy_start_date or '',
            client.manual_status or '',
            client.policy_status(),
            client.agent.name if client.agent else '',
            client.group.name if client.group else '',
            client.policy_type.name if client.policy_type else '',
        ])

    return response


@staff_member_required(login_url='login')
def backup_policy_members_csv(request):
    response = csv_response('backup-policy-members.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Client ID',
        'Client Name',
        'Full Name',
        'Relationship',
        'Date of Birth',
        'Served',
        'Date Served',
    ])

    members = members_for_request(request).select_related('client').order_by('client__name', 'full_name')
    for member in members:
        writer.writerow([
            member.id,
            member.client.id,
            member.client.name,
            member.full_name,
            member.relationship,
            member.date_of_birth or '',
            member.served,
            member.date_served or '',
        ])

    return response


@staff_member_required(login_url='login')
def backup_premium_payments_csv(request):
    response = csv_response('backup-premium-payments.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'PaymentID',
        'Client ID',
        'Client Name',
        'Bulk Batch ID',
        'Manual Receipt Number',
        'Amount',
        'Payment Date',
        'Month Number',
        'Commission Paid',
        'Commission Percentage',
        'Commission Amount',
    ])

    payments = payments_for_request(request).select_related('client', 'bulk_batch').order_by('-payment_date', '-id')
    for payment in payments:
        writer.writerow([
            payment.id,
            f'PAY-{payment.id:06d}',
            payment.client.id,
            payment.client.name,
            payment.bulk_batch.id if payment.bulk_batch else '',
            payment.manual_receipt_number or '',
            payment.amount,
            payment.payment_date,
            payment.month_number,
            payment.commission_paid,
            payment.commission_percentage(),
            payment.commission_amount(),
        ])

    return response


@staff_member_required(login_url='login')
def backup_funeral_cases_csv(request):
    response = csv_response('backup-funeral-cases.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Client ID',
        'Client Name',
        'Person Served / Deceased',
        'Policy Member',
        'Date of Death',
        'Service Date',
        'Service Location',
        'Claim Status',
        'Rejection Reason',
        'Notes',
    ])

    cases = cases_for_request(request).select_related('client', 'policy_member').order_by('-service_date', 'deceased_name')
    for case in cases:
        writer.writerow([
            case.id,
            case.client.id,
            case.client.name,
            case.deceased_name,
            case.policy_member.full_name if case.policy_member else '',
            case.date_of_death,
            case.service_date,
            case.service_location,
            case.status,
            case.rejection_reason,
            case.notes or '',
        ])

    return response


@staff_member_required(login_url='login')
def backup_sales_agents_csv(request):
    response = csv_response('backup-sales-agents.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Name',
        'Phone',
    ])

    agents = agents_for_request(request).order_by('name')
    for agent in agents:
        writer.writerow([
            agent.id,
            agent.name,
            agent.phone or '',
        ])

    return response


@staff_member_required(login_url='login')
def backup_client_groups_csv(request):
    response = csv_response('backup-client-groups.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Name',
        'Group Type',
        'Contact Person',
        'Phone',
        'Notes',
        'Created At',
    ])

    groups = groups_for_request(request).order_by('name')
    for group in groups:
        writer.writerow([
            group.id,
            group.name,
            group.group_type,
            group.contact_person or '',
            group.phone or '',
            group.notes or '',
            group.created_at,
        ])

    return response


@staff_member_required(login_url='login')
def backup_bulk_payment_batches_csv(request):
    response = csv_response('backup-bulk-payment-batches.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Client Group ID',
        'Client Group',
        'Payment Date',
        'Payment Month',
        'Payment Year',
        'Total Amount Received',
        'Amount Allocated',
        'Variance',
        'Reference Number',
        'Notes',
        'Created At',
    ])

    batches = batches_for_request(request).select_related('client_group').order_by('-payment_date', '-created_at')
    for batch in batches:
        amount_allocated = batch.amount_allocated()
        writer.writerow([
            batch.id,
            batch.client_group.id,
            batch.client_group.name,
            batch.payment_date,
            batch.payment_month,
            batch.payment_year,
            batch.total_amount_received,
            amount_allocated,
            batch.total_amount_received - amount_allocated,
            batch.reference_number or '',
            batch.notes or '',
            batch.created_at,
        ])

    return response

def client_list(request):
    search = request.GET.get('search')
    group_id = request.GET.get('group')
    agent_id = request.GET.get('agent')
    policy_status = request.GET.get('policy_status')

    clients = clients_for_request(request).select_related('agent', 'group', 'policy_type').all()

    if search:
        clients = clients.filter(
            Q(name__icontains=search) |
            Q(phone__icontains=search)
        )

    if group_id:
        clients = clients.filter(group_id=group_id)

    if agent_id:
        clients = clients.filter(agent_id=agent_id)

    clients = list(clients.order_by('name'))

    if policy_status:
        clients = [
            client for client in clients
            if client.policy_status() == policy_status
        ]

    groups = groups_for_request(request).order_by('name')
    agents = agents_for_request(request).order_by('name')

    return render(request, 'client_list.html', {
        'clients': clients,
        'search': search,
        'groups': groups,
        'agents': agents,
        'group_id': group_id,
        'agent_id': agent_id,
        'policy_status': policy_status,
        'status_choices': Client.POLICY_STATUS_CHOICES,
    })


def client_delete(request, id):
    client = get_object_or_404(clients_for_request(request), id=id)
    client.delete()
    return redirect('client_list')

def client_create(request):
    agents = agents_for_request(request)
    groups = groups_for_request(request).order_by('name')
    policy_types = policy_types_for_request(request)

    if request.method == 'POST':
        agent_id = request.POST.get('agent')
        group_id = request.POST.get('group')
        policy_type_id = request.POST.get('policy_type')

        name = request.POST.get('name')
        id_number = request.POST.get('id_number')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        email = request.POST.get('email')

        agent = None
        if agent_id:
            agent = agents_for_request(request).get(id=agent_id)

        group = groups_for_request(request).get(id=group_id) if group_id else get_default_client_group()

        policy_type = None
        if policy_type_id:
            policy_type = policy_types_for_request(request).get(id=policy_type_id)

        Client.objects.create(
            agent=agent,
            group=group,
            policy_type=policy_type,
            name=name,
            id_number=id_number,
            phone=phone,
            address=address,
            email=email,
            monthly_premium=policy_type.monthly_premium if policy_type else 0
        )

        return redirect('client_list')

    return render(request, 'client_create.html', {
        'agents': agents,
        'groups': groups,
        'policy_types': policy_types
    })


def get_default_client_group():
    group = ClientGroup.objects.filter(name='Individual Clients').order_by('id').first()
    if group:
        return group

    group = ClientGroup.objects.create(
        name='Individual Clients',
        group_type='Individual',
        notes='Default group for individual clients.',
    )
    return group

def funeralcase_list(request):
    search = request.GET.get('search')
    case_status = request.GET.get('status')
    month = request.GET.get('month')
    year = request.GET.get('year')
    cases = cases_for_request(request).select_related('client', 'policy_member').order_by('-service_date', '-id')
    case_data = []
    today = date.today()

    if search:
        cases = cases.filter(client__name__icontains=search)

    if case_status:
        cases = cases.filter(status=case_status)

    if month:
        cases = cases.filter(service_date__month=month)

    if year:
        cases = cases.filter(service_date__year=year)

    for case in cases:
        eligibility_info = case.eligibility_info()

        case_data.append({
            'case': case,
            'status': case.status,
            'eligibility_info': eligibility_info,
        })

    return render(request, 'funeralcase_list.html', {
        'case_data': case_data,
        'search': search,
        'status': case_status,
        'month': month,
        'year': year,
        'status_choices': FuneralCase.STATUS_CHOICES,
    })
def client_update(request, id):
    client = get_object_or_404(clients_for_request(request).select_related('policy_type'), id=id)
    agents = agents_for_request(request)
    groups = groups_for_request(request).order_by('name')
    policy_types = policy_types_for_request(request)

    if request.method == 'POST':
        agent_id = request.POST.get('agent')
        group_id = request.POST.get('group')
        policy_type_id = request.POST.get('policy_type')
        policy_change_effective_date = request.POST.get('policy_change_effective_date')
        policy_change_reason = request.POST.get('policy_change_reason', '').strip()

        old_policy_type = client.policy_type
        old_monthly_premium = client.monthly_premium

        if agent_id:
            client.agent = agents_for_request(request).get(id=agent_id)
        else:
            client.agent = None

        client.group = groups_for_request(request).get(id=group_id) if group_id else get_default_client_group()
        new_policy_type = policy_types_for_request(request).get(id=policy_type_id) if policy_type_id else None
        policy_type_changed = (
            (old_policy_type.id if old_policy_type else None)
            != (new_policy_type.id if new_policy_type else None)
        )

        client.policy_type = new_policy_type
        client.monthly_premium = client.policy_type.monthly_premium if client.policy_type else 0
        client.name = request.POST.get('name')
        client.id_number = request.POST.get('id_number')
        client.phone = request.POST.get('phone')
        client.address = request.POST.get('address')
        client.email = request.POST.get('email')

        client.save()

        if policy_type_changed:
            changed_by = request.user if request.user.is_authenticated else None
            effective_date = parse_date(policy_change_effective_date) if policy_change_effective_date else date.today()

            PolicyChangeHistory.objects.create(
                client=client,
                old_policy_type=old_policy_type,
                new_policy_type=new_policy_type,
                old_monthly_premium=old_monthly_premium,
                new_monthly_premium=client.monthly_premium,
                effective_date=effective_date or date.today(),
                reason=policy_change_reason,
                changed_by=changed_by,
            )

        return redirect('client_list')

    return render(request, 'client_update.html', {
        'client': client,
        'agents': agents,
        'groups': groups,
        'policy_types': policy_types,
    })

def funeralcase_create(request):
    clients = clients_for_request(request)
    selected_client_id = request.GET.get('client')
    next_page = request.GET.get('next')
    selected_client = None
    eligibility_info = None
    member_data = []

    if selected_client_id:
        selected_client = get_object_or_404(clients_for_request(request), id=selected_client_id)
        eligibility_info = selected_client.claim_eligibility_info()

        for member in members_for_request(request).filter(client=selected_client):
            member_data.append({
                'member': member,
                'eligibility_info': selected_client.member_claim_eligibility_info(member),
            })

    if request.method == 'POST':
        client_id = request.POST.get('client')
        next_page = request.POST.get('next')
        member_id = request.POST.get('policy_member')
        deceased_name = request.POST.get('deceased_name')
        date_of_death = request.POST.get('date_of_death')
        service_date = request.POST.get('service_date')
        service_location = request.POST.get('service_location')
        notes = request.POST.get('notes')

        client = get_object_or_404(clients_for_request(request), id=client_id)
        selected_client = client
        selected_client_id = str(client.id)
        eligibility_info = client.claim_eligibility_info()
        selected_member = None
        error = None

        if member_id:
            selected_member = get_object_or_404(members_for_request(request), id=member_id, client=client)

            if selected_member.served:
                error = "This policy member has already been served. Review existing claims before creating another one."
            else:
                deceased_name = selected_member.full_name
                member_note = f"{selected_member.relationship} claim under policy."
                notes = f"{member_note} {notes}" if notes else member_note
        elif not deceased_name:
            error = "Deceased name is required for a policyholder claim."

        if error:
            member_data = []
            for member in members_for_request(request).filter(client=client):
                member_data.append({
                    'member': member,
                    'eligibility_info': client.member_claim_eligibility_info(member),
                })

            return render(request, 'funeralcase_create.html', {
                'clients': clients,
                'selected_client_id': selected_client_id,
                'selected_client': selected_client,
                'eligibility_info': eligibility_info,
                'member_data': member_data,
                'next_page': next_page,
                'error': error,
            })

        funeral_case = FuneralCase.objects.create(
            client=client,
            policy_member=selected_member,
            deceased_name=deceased_name,
            date_of_death=date_of_death,
            service_date=service_date or None,
            service_location=service_location or '',
            notes=notes,
            status=FuneralCase.STATUS_SUBMITTED,
        )
        funeral_case.refresh_eligibility_snapshot()
        funeral_case.save(update_fields=[
            'eligibility_checked_at',
            'eligibility_result',
            'eligibility_message',
        ])

        if next_page == 'client_profile':
            return redirect('client_profile', client_id=client.id)

        return redirect('funeralcase_detail', case_id=funeral_case.id)

    return render(request, 'funeralcase_create.html', {
        'clients': clients,
        'selected_client_id': selected_client_id,
        'selected_client': selected_client,
        'eligibility_info': eligibility_info,
        'member_data': member_data,
        'next_page': next_page,
    })


def funeralcase_detail(request, case_id):
    funeral_case = get_object_or_404(
        cases_for_request(request).select_related('client', 'client__policy_type', 'policy_member'),
        id=case_id
    )

    if request.method == 'POST':
        expense_date = parse_date(request.POST.get('expense_date') or '') or date.today()
        category = request.POST.get('category')
        description = request.POST.get('description', '').strip()
        amount_value = request.POST.get('amount') or '0'
        paid_to = request.POST.get('paid_to', '').strip()
        reference_number = request.POST.get('reference_number', '').strip()
        notes = request.POST.get('notes', '').strip()

        try:
            amount = Decimal(amount_value)
        except (InvalidOperation, TypeError):
            amount = Decimal('0.00')

        if category not in dict(FuneralCaseExpense.CATEGORY_CHOICES):
            messages.error(request, "Select a valid expense category.")
        elif amount <= Decimal('0.00'):
            messages.error(request, "Expense amount must be greater than zero.")
        else:
            FuneralCaseExpense.objects.create(
                funeral_case=funeral_case,
                expense_date=expense_date,
                category=category,
                description=description,
                amount=amount,
                paid_to=paid_to,
                reference_number=reference_number,
                notes=notes,
            )
            messages.success(request, "Claim expense added.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

    current_eligibility = funeral_case.eligibility_info()
    duplicate_member_claims = FuneralCase.objects.none()
    expenses = expenses_for_request(request).filter(funeral_case=funeral_case).order_by('-expense_date', '-created_at')
    total_expenses = sum((expense.amount for expense in expenses), Decimal('0.00'))

    if funeral_case.policy_member:
        duplicate_member_claims = cases_for_request(request).filter(
            policy_member=funeral_case.policy_member
        ).exclude(id=funeral_case.id).order_by('-service_date', '-id')

    return render(request, 'funeralcase_detail.html', {
        'case': funeral_case,
        'current_eligibility': current_eligibility,
        'duplicate_member_claims': duplicate_member_claims,
        'expense_categories': FuneralCaseExpense.CATEGORY_CHOICES,
        'expenses': expenses,
        'total_expenses': total_expenses,
        'status_choices': FuneralCase.STATUS_CHOICES,
    })


def funeralcase_status_action(request, case_id, action):
    funeral_case = get_object_or_404(
        cases_for_request(request).select_related('client', 'policy_member'),
        id=case_id
    )

    if request.method != 'POST':
        messages.error(request, "Claim status changes must be submitted from the claim detail form.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    if action == 'review':
        funeral_case.status = FuneralCase.STATUS_UNDER_REVIEW
        funeral_case.refresh_eligibility_snapshot()
        funeral_case.save(update_fields=[
            'status',
            'eligibility_checked_at',
            'eligibility_result',
            'eligibility_message',
        ])
        messages.success(request, "Claim marked under review.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    if action == 'approve':
        eligibility_info = funeral_case.refresh_eligibility_snapshot()

        if not eligibility_info["eligible"]:
            funeral_case.save(update_fields=[
                'eligibility_checked_at',
                'eligibility_result',
                'eligibility_message',
            ])
            messages.error(request, eligibility_info["message"])
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        funeral_case.status = FuneralCase.STATUS_APPROVED
        funeral_case.approved_at = timezone.now()
        funeral_case.rejection_reason = ''
        funeral_case.save(update_fields=[
            'status',
            'approved_at',
            'rejection_reason',
            'eligibility_checked_at',
            'eligibility_result',
            'eligibility_message',
        ])
        messages.success(request, "Claim approved.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    if action == 'reject':
        rejection_reason = request.POST.get('rejection_reason', '').strip()

        if not rejection_reason:
            messages.error(request, "A rejection reason is required.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        funeral_case.status = FuneralCase.STATUS_REJECTED
        funeral_case.rejection_reason = rejection_reason
        funeral_case.save(update_fields=['status', 'rejection_reason'])
        messages.success(request, "Claim rejected.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    if action == 'schedule':
        if funeral_case.status != FuneralCase.STATUS_APPROVED:
            messages.error(request, "Approve the claim before scheduling it.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        service_date = parse_date(request.POST.get('service_date') or '')
        service_location = request.POST.get('service_location', '').strip()

        if not service_date:
            messages.error(request, "A service date is required before a claim can be scheduled.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        funeral_case.service_date = service_date
        funeral_case.service_location = service_location
        funeral_case.status = FuneralCase.STATUS_SCHEDULED
        funeral_case.save(update_fields=['service_date', 'service_location', 'status'])
        messages.success(request, "Claim scheduled.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    if action == 'serve':
        if funeral_case.status not in [FuneralCase.STATUS_APPROVED, FuneralCase.STATUS_SCHEDULED]:
            messages.error(request, "Approve and schedule the claim before marking it served.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        service_date = parse_date(request.POST.get('service_date') or '') or funeral_case.service_date

        if not service_date:
            messages.error(request, "A service date is required before a claim can be marked served.")
            return redirect('funeralcase_detail', case_id=funeral_case.id)

        if funeral_case.policy_member and funeral_case.policy_member.served:
            duplicate_served_case_exists = cases_for_request(request).filter(
                policy_member=funeral_case.policy_member,
                status=FuneralCase.STATUS_SERVED,
            ).exclude(id=funeral_case.id).exists()

            if duplicate_served_case_exists or funeral_case.status != FuneralCase.STATUS_SERVED:
                messages.error(
                    request,
                    "This policy member is already marked served. Review existing claims before marking another claim served."
                )
                return redirect('funeralcase_detail', case_id=funeral_case.id)

        funeral_case.service_date = service_date
        funeral_case.status = FuneralCase.STATUS_SERVED
        funeral_case.served_at = timezone.now()
        funeral_case.save(update_fields=['service_date', 'status', 'served_at'])

        if funeral_case.policy_member:
            funeral_case.policy_member.served = True
            funeral_case.policy_member.date_served = service_date
            funeral_case.policy_member.save(update_fields=['served', 'date_served'])

        messages.success(request, "Claim marked served.")
        return redirect('funeralcase_detail', case_id=funeral_case.id)

    messages.error(request, "Unknown claim action.")
    return redirect('funeralcase_detail', case_id=funeral_case.id)


def client_cases(request, client_id):
    client = clients_for_request(request).get(id=client_id)
    cases = cases_for_request(request).filter(client=client).select_related('policy_member').order_by('-service_date', '-id')

    return render(request, 'client_cases.html', {
        'client': client,
        'cases': cases
    })
def premium_payment_list(request):
    status = request.GET.get('status')
    agent_id = request.GET.get('agent')
    client_id = request.GET.get('client')
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    payment_method = request.GET.get('payment_method')

    payments = payments_for_request(request).select_related('client', 'client__agent', 'client__group').order_by('-payment_date')

    if status == 'unpaid':
        payments = payments.filter(commission_paid=False)
    elif status == 'paid':
        payments = payments.filter(commission_paid=True)

    if agent_id:
        payments = payments.filter(client__agent_id=agent_id)

    if client_id:
        payments = payments.filter(client_id=client_id)

    if group_id:
        payments = payments.filter(client__group_id=group_id)

    if month:
        payments = payments.filter(payment_date__month=month)

    if year:
        payments = payments.filter(payment_date__year=year)

    if payment_method == 'bulk':
        payments = payments.filter(bulk_batch__isnull=False)
    elif payment_method == 'individual':
        payments = payments.filter(bulk_batch__isnull=True)

    agents = agents_for_request(request).order_by('name')
    clients = clients_for_request(request).order_by('name')
    groups = groups_for_request(request).order_by('name')

    return render(request, 'premium_payment_list.html', {
        'payments': payments,
        'status': status,
        'agents': agents,
        'clients': clients,
        'groups': groups,
        'agent_id': agent_id,
        'client_id': client_id,
        'group_id': group_id,
        'month': month,
        'year': year,
        'payment_method': payment_method,
        'export_query': request.GET.urlencode(),
    })


def premium_payment_receipt(request, payment_id):
    payment = get_object_or_404(
        payments_for_request(request).select_related('client', 'client__group'),
        id=payment_id
    )

    return render(request, 'premium_payment_receipt.html', {
        'payment': payment,
        'date_printed': date.today(),
    })


def premium_payment_create(request):
    clients = clients_for_request(request).order_by('name')
    selected_client_id = request.GET.get('client')
    next_page = request.GET.get('next')
    today = date.today()

    if request.method == 'POST':
        client_id = request.POST.get('client')
        next_page = request.POST.get('next')
        amount_value = request.POST.get('amount')
        month_number_value = request.POST.get('month_number')
        manual_receipt_number = request.POST.get('manual_receipt_number', '').strip()
        selected_client_id = client_id

        client = get_object_or_404(clients_for_request(request), id=client_id)

        try:
            amount = Decimal(amount_value or client.monthly_premium)
        except (InvalidOperation, TypeError):
            amount = Decimal('0.00')

        try:
            month_number = int(month_number_value or today.month)
        except (TypeError, ValueError):
            month_number = 0

        if amount <= Decimal('0.00'):
            messages.error(request, "Enter a payment amount greater than 0.")
        elif month_number < 1 or month_number > 12:
            messages.error(request, "Enter a valid payment month between 1 and 12.")
        else:
            PremiumPayment.objects.create(
                client=client,
                manual_receipt_number=manual_receipt_number,
                amount=amount,
                month_number=month_number
            )

            messages.success(request, f"Payment received for {client.name}.")

            if next_page == 'client_profile':
                return redirect('client_profile', client_id=client.id)

            return redirect('premium_payment_list')

    return render(request, 'premium_payment_create.html', {
        'clients': clients,
        'selected_client_id': selected_client_id,
        'next_page': next_page,
    })
def agent_commission_list(request):
    agent_id = request.GET.get('agent')
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    agents = agents_for_request(request).order_by('name')
    groups = groups_for_request(request).order_by('name')

    payments = payments_for_request(request).filter(
        client__agent__isnull=False
    ).select_related('client', 'client__agent', 'client__group').order_by(
        'client__agent__name',
        'client__name',
        'month_number',
        '-payment_date'
    )

    if agent_id:
        payments = payments.filter(client__agent_id=agent_id)

    if group_id:
        payments = payments.filter(client__group_id=group_id)

    if month:
        payments = payments.filter(payment_date__month=month)

    if year:
        payments = payments.filter(payment_date__year=year)

    commission_rows = []
    total_commission = Decimal('0.00')
    paid_commission = Decimal('0.00')
    unpaid_commission = Decimal('0.00')

    for payment in payments:
        commission_amount = payment.commission_amount()
        total_commission += commission_amount

        if payment.commission_paid:
            paid_commission += commission_amount
        else:
            unpaid_commission += commission_amount

        commission_rows.append({
            'payment': payment,
            'agent': payment.client.agent,
            'client': payment.client,
            'commission_percentage': payment.commission_percentage(),
            'commission_amount': commission_amount,
        })

    return render(request, 'agent_commission_list.html', {
        'commission_rows': commission_rows,
        'agents': agents,
        'groups': groups,
        'agent_id': agent_id,
        'group_id': group_id,
        'month': month,
        'year': year,
        'total_commission': total_commission,
        'paid_commission': paid_commission,
        'unpaid_commission': unpaid_commission,
        'export_query': request.GET.urlencode(),
    })


def agent_commission_export_csv(request):
    agent_id = request.GET.get('agent')
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')

    payments = payments_for_request(request).filter(
        client__agent__isnull=False
    ).select_related('client', 'client__agent').order_by(
        'client__agent__name',
        'client__name',
        'month_number',
        '-payment_date'
    )

    if agent_id:
        payments = payments.filter(client__agent_id=agent_id)

    if group_id:
        payments = payments.filter(client__group_id=group_id)

    if month:
        payments = payments.filter(payment_date__month=month)

    if year:
        payments = payments.filter(payment_date__year=year)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="agent-commission-report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Sales Agent',
        'Client Group',
        'Client',
        'PaymentID',
        'Premium Month',
        'Premium Year',
        'Premium Paid Amount',
        'Commission Percentage',
        'Commission Amount',
        'Paid / Unpaid',
    ])

    for payment in payments:
        writer.writerow([
            payment.client.agent.name,
            payment.client.group.name if payment.client.group else '',
            payment.client.name,
            f'PAY-{payment.id:06d}',
            payment.month_number,
            payment.payment_date.year,
            payment.amount,
            payment.commission_percentage(),
            payment.commission_amount(),
            'Paid' if payment.commission_paid else 'Unpaid',
        ])

    return response


def mark_commission_paid(request, payment_id):
    payment = get_object_or_404(payments_for_request(request), id=payment_id)

    if payment.commission_amount() > Decimal('0.00'):
        payment.commission_paid = True
        payment.save()

    return redirect('premium_payment_list')


def client_group_list(request):
    search = request.GET.get('search')
    group_type = request.GET.get('group_type')
    groups = groups_for_request(request).order_by('name')

    if search:
        groups = groups.filter(name__icontains=search)

    if group_type:
        groups = groups.filter(group_type=group_type)

    group_data = []
    for group in groups:
        clients = clients_for_request(request).filter(group=group)
        expected_monthly_premium = sum(
            (client.monthly_premium for client in clients),
            Decimal('0.00')
        )

        group_data.append({
            'group': group,
            'client_count': clients.count(),
            'expected_monthly_premium': expected_monthly_premium,
        })

    return render(request, 'client_group_list.html', {
        'group_data': group_data,
        'search': search,
        'group_type': group_type,
        'group_type_choices': ClientGroup.GROUP_TYPE_CHOICES,
    })


def client_group_create(request):
    if request.method == 'POST':
        ClientGroup.objects.create(
            name=request.POST.get('name'),
            group_type=request.POST.get('group_type'),
            contact_person=request.POST.get('contact_person'),
            phone=request.POST.get('phone'),
            notes=request.POST.get('notes'),
        )
        return redirect('client_group_list')

    return render(request, 'client_group_form.html', {
        'group_type_choices': ClientGroup.GROUP_TYPE_CHOICES
    })


def client_group_update(request, group_id):
    group = get_object_or_404(groups_for_request(request), id=group_id)

    if request.method == 'POST':
        group.name = request.POST.get('name')
        group.group_type = request.POST.get('group_type')
        group.contact_person = request.POST.get('contact_person')
        group.phone = request.POST.get('phone')
        group.notes = request.POST.get('notes')
        group.save()
        return redirect('client_group_detail', group_id=group.id)

    return render(request, 'client_group_form.html', {
        'group': group,
        'group_type_choices': ClientGroup.GROUP_TYPE_CHOICES
    })


def client_group_detail(request, group_id):
    group = get_object_or_404(groups_for_request(request), id=group_id)
    clients = clients_for_request(request).filter(group=group).select_related('agent', 'policy_type').order_by('name')

    client_data = []
    total_expected_monthly_premium = Decimal('0.00')

    for client in clients:
        total_expected_monthly_premium += client.monthly_premium
        client_data.append({
            'client': client,
            'status': client.policy_status(),
            'latest_payment': client.latest_payment(),
        })

    return render(request, 'client_group_detail.html', {
        'group': group,
        'client_data': client_data,
        'total_expected_monthly_premium': total_expected_monthly_premium,
    })


def client_group_deduction_schedule_export_csv(request, group_id):
    group = get_object_or_404(groups_for_request(request), id=group_id)
    clients = clients_for_request(request).filter(group=group).select_related('agent', 'policy_type').order_by('name')

    response = HttpResponse(content_type='text/csv')
    filename = f'client-group-{group.id}-deduction-schedule.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow([
        'Client Group',
        'Client',
        'ID Number',
        'Phone',
        'Policy Type',
        'Monthly Premium',
        'Policy Status',
        'Latest Payment Date',
        'Latest Payment Amount',
        'Sales Agent',
    ])

    for client in clients:
        latest_payment = client.latest_payment()
        writer.writerow([
            group.name,
            client.name,
            client.id_number,
            client.phone,
            client.policy_type.name if client.policy_type else '',
            client.monthly_premium,
            client.policy_status(),
            latest_payment.payment_date if latest_payment else '',
            latest_payment.amount if latest_payment else '',
            client.agent.name if client.agent else 'No Agent',
        ])

    return response


def client_group_bulk_payments(request, group_id):
    group = get_object_or_404(groups_for_request(request), id=group_id)
    today = date.today()

    try:
        month_number = int(request.POST.get('month_number') or request.GET.get('month_number') or today.month)
    except (TypeError, ValueError):
        month_number = today.month

    try:
        payment_year = int(request.POST.get('payment_year') or request.GET.get('payment_year') or today.year)
    except (TypeError, ValueError):
        payment_year = today.year

    if month_number < 1 or month_number > 12:
        month_number = today.month

    clients = clients_for_request(request).filter(group=group).select_related('agent').order_by('name')
    existing_payments = payments_for_request(request).filter(
        client__in=clients,
        month_number=month_number,
        payment_date__year=payment_year,
    )
    existing_by_client_id = {
        payment.client_id: payment
        for payment in existing_payments
    }

    expected_total = sum(
        (client.monthly_premium for client in clients),
        Decimal('0.00')
    )

    client_data = []
    default_selected_total = Decimal('0.00')

    for client in clients:
        existing_payment = existing_by_client_id.get(client.id)
        if not existing_payment:
            default_selected_total += client.monthly_premium

        client_data.append({
            'client': client,
            'existing_payment': existing_payment,
        })

    if request.method == 'POST':
        total_amount_received_value = request.POST.get('total_amount_received') or '0'
        reference_number = request.POST.get('reference_number') or ''
        notes = request.POST.get('notes') or ''

        try:
            total_amount_received = Decimal(total_amount_received_value)
        except (InvalidOperation, TypeError):
            total_amount_received = Decimal('0.00')

        selected_client_ids = {
            int(client_id)
            for client_id in request.POST.getlist('record_client')
            if client_id.isdigit()
        }
        created_count = 0
        skipped_clients = []
        recorded_total = Decimal('0.00')
        payment_day = min(today.day, monthrange(payment_year, month_number)[1])
        payment_date = date(payment_year, month_number, payment_day)
        batch = BulkPaymentBatch.objects.create(
            client_group=group,
            payment_date=payment_date,
            payment_month=month_number,
            payment_year=payment_year,
            total_amount_received=total_amount_received,
            reference_number=reference_number,
            notes=notes,
        )

        for client in clients:
            if client.id not in selected_client_ids:
                continue

            if client.id in existing_by_client_id:
                skipped_clients.append(client.name)
                continue

            amount_value = request.POST.get(f'amount_{client.id}') or client.monthly_premium

            try:
                amount = Decimal(amount_value)
            except (InvalidOperation, TypeError):
                amount = client.monthly_premium

            payment = PremiumPayment.objects.create(
                client=client,
                bulk_batch=batch,
                amount=amount,
                month_number=month_number,
            )
            payment.payment_date = payment_date
            payment.save(update_fields=['payment_date'])

            created_count += 1
            recorded_total += amount

        if created_count:
            messages.success(
                request,
                f'Recorded batch #{batch.id} with {created_count} premium payment(s). Allocated total: {recorded_total}.'
            )

        if skipped_clients:
            messages.warning(
                request,
                'Already had payments for this month/year and were skipped: '
                + ', '.join(skipped_clients)
            )

        if not created_count and not skipped_clients:
            messages.info(request, f'Created batch #{batch.id} with no linked client payments.')

        return redirect(
            'bulk_payment_batch_detail',
            batch_id=batch.id
        )

    return render(request, 'client_group_bulk_payments.html', {
        'group': group,
        'client_data': client_data,
        'month_number': month_number,
        'payment_year': payment_year,
        'expected_total': expected_total,
        'default_selected_total': default_selected_total,
    })


def bulk_payment_batch_list(request):
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    batches = batches_for_request(request).select_related('client_group').order_by('-payment_date', '-created_at')

    if group_id:
        batches = batches.filter(client_group_id=group_id)

    if month:
        batches = batches.filter(payment_month=month)

    if year:
        batches = batches.filter(payment_year=year)

    groups = groups_for_request(request).order_by('name')
    batch_data = []

    for batch in batches:
        amount_allocated = batch.amount_allocated()
        batch_data.append({
            'batch': batch,
            'amount_allocated': amount_allocated,
            'variance': batch.total_amount_received - amount_allocated,
        })

    return render(request, 'bulk_payment_batch_list.html', {
        'batch_data': batch_data,
        'groups': groups,
        'group_id': group_id,
        'month': month,
        'year': year,
        'export_query': request.GET.urlencode(),
    })


def bulk_payment_batch_export_csv(request):
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    batches = batches_for_request(request).select_related('client_group').order_by('-payment_date', '-created_at')

    if group_id:
        batches = batches.filter(client_group_id=group_id)

    if month:
        batches = batches.filter(payment_month=month)

    if year:
        batches = batches.filter(payment_year=year)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="bulk-payment-batches.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Group',
        'Payment Month',
        'Payment Year',
        'Amount Received',
        'Amount Allocated',
        'Variance',
        'Reference Number',
        'Date Received',
    ])

    for batch in batches:
        amount_allocated = batch.amount_allocated()
        writer.writerow([
            batch.client_group.name,
            batch.payment_month,
            batch.payment_year,
            batch.total_amount_received,
            amount_allocated,
            batch.total_amount_received - amount_allocated,
            batch.reference_number or '',
            batch.payment_date,
        ])

    return response


def bulk_payment_batch_detail(request, batch_id):
    batch = get_object_or_404(
        batches_for_request(request).select_related('client_group'),
        id=batch_id
    )
    payments = payments_for_request(request).filter(
        bulk_batch=batch
    ).select_related('client').order_by('client__name')
    total_allocated = sum(
        (payment.amount for payment in payments),
        Decimal('0.00')
    )

    return render(request, 'bulk_payment_batch_detail.html', {
        'batch': batch,
        'payments': payments,
        'total_allocated': total_allocated,
        'variance': batch.total_amount_received - total_allocated,
    })


def arrears_rows_for_request(request):
    search = request.GET.get('search')
    group_id = request.GET.get('group')
    agent_id = request.GET.get('agent')
    arrears_status = request.GET.get('status')
    outstanding_only = request.GET.get('outstanding_only') == '1'

    clients = clients_for_request(request).select_related('agent', 'group').prefetch_related('premiumpayment_set').order_by('name')

    if search:
        clients = clients.filter(
            Q(name__icontains=search) |
            Q(phone__icontains=search)
        )

    if group_id:
        clients = clients.filter(group_id=group_id)

    if agent_id:
        clients = clients.filter(agent_id=agent_id)

    rows = []
    for client in clients:
        arrears = client.arrears_info()
        policy_status = client.policy_status()

        if arrears_status and arrears['status'] != arrears_status:
            continue

        if outstanding_only and arrears['outstanding_balance'] <= Decimal('0.00'):
            continue

        rows.append({
            'client': client,
            'arrears': arrears,
            'policy_status': policy_status,
        })

    return rows


def arrears_summary(rows):
    return {
        'total_clients_checked': len(rows),
        'up_to_date_count': sum(1 for row in rows if row['arrears']['status'] == 'Up to date'),
        'in_arrears_count': sum(1 for row in rows if row['arrears']['status'] == 'In arrears'),
        'cancelled_count': sum(1 for row in rows if row['arrears']['status'] == 'Cancelled'),
        'total_outstanding_balance': sum(
            (row['arrears']['outstanding_balance'] for row in rows),
            Decimal('0.00')
        ),
    }


def selected_month_year(request):
    today = date.today()

    try:
        selected_month = int(request.GET.get('month') or today.month)
    except (TypeError, ValueError):
        selected_month = today.month

    try:
        selected_year = int(request.GET.get('year') or today.year)
    except (TypeError, ValueError):
        selected_year = today.year

    if selected_month < 1 or selected_month > 12:
        selected_month = today.month

    return selected_month, selected_year


def selected_report_period(request):
    today = date.today()
    selected_month = request.GET.get('month')
    selected_year = request.GET.get('year')
    date_from = parse_date(request.GET.get('date_from') or '')
    date_to = parse_date(request.GET.get('date_to') or '')

    try:
        month_number = int(selected_month or today.month)
    except (TypeError, ValueError):
        month_number = today.month

    try:
        year_number = int(selected_year or today.year)
    except (TypeError, ValueError):
        year_number = today.year

    if month_number < 1 or month_number > 12:
        month_number = today.month

    if not date_from:
        date_from = date(year_number, month_number, 1)

    if not date_to:
        date_to = date(year_number, month_number, monthrange(year_number, month_number)[1])

    return {
        'date_from': date_from,
        'date_to': date_to,
        'month': month_number,
        'year': year_number,
        'month_name': month_name[month_number],
    }


def monthly_defaulters_rows_for_request(request):
    selected_month, selected_year = selected_month_year(request)
    search = request.GET.get('search')
    group_id = request.GET.get('group')
    agent_id = request.GET.get('agent')
    include_cancelled = request.GET.get('include_cancelled') == '1'

    clients = clients_for_request(request).select_related('agent', 'group').prefetch_related('premiumpayment_set').order_by('name')

    if search:
        clients = clients.filter(
            Q(name__icontains=search) |
            Q(phone__icontains=search)
        )

    if group_id:
        clients = clients.filter(group_id=group_id)

    if agent_id:
        clients = clients.filter(agent_id=agent_id)

    paid_client_ids = set(
        payments_for_request(request).filter(
            month_number=selected_month,
            payment_date__year=selected_year,
        ).values_list('client_id', flat=True)
    )

    rows = []
    expected_payers_count = 0
    paid_count = 0
    unpaid_count = 0
    total_expected_from_defaulters = Decimal('0.00')
    selected_month_key = (selected_year, selected_month)

    for client in clients:
        payments = list(client.premiumpayment_set.all())
        latest_payment = sorted(payments, key=lambda payment: (payment.payment_date, payment.id))[-1] if payments else None
        start_date = client.policy_start_date or (latest_payment.payment_date if latest_payment else None)

        if start_date and (start_date.year, start_date.month) > selected_month_key:
            continue

        policy_status = client.policy_status()
        is_cancelled = client.is_cancelled()

        if is_cancelled and not include_cancelled:
            continue

        is_expected_payer = not is_cancelled
        is_paid = client.id in paid_client_ids

        if is_expected_payer:
            expected_payers_count += 1
            if is_paid:
                paid_count += 1
                continue

            unpaid_count += 1
            total_expected_from_defaulters += client.monthly_premium
        elif is_paid:
            continue

        arrears = client.arrears_info(date(selected_year, selected_month, 1))
        rows.append({
            'client': client,
            'latest_payment': latest_payment,
            'policy_status': policy_status,
            'arrears_status': arrears['status'],
            'amount_expected': Decimal('0.00') if is_cancelled else client.monthly_premium,
            'is_cancelled': is_cancelled,
        })

    summary = {
        'selected_month': selected_month,
        'selected_month_name': month_name[selected_month],
        'selected_year': selected_year,
        'expected_payers_count': expected_payers_count,
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'total_expected_from_defaulters': total_expected_from_defaulters,
    }

    return rows, summary


def dashboard(request):
    today = date.today()
    clients = clients_for_request(request).prefetch_related('premiumpayment_set').all()
    total_clients = clients_for_request(request).count()
    policy_statuses = {client.id: client.policy_status() for client in clients}
    active_clients = sum(1 for status in policy_statuses.values() if status in ["Active", "Active - Waiting Period"])
    lapsed_clients = sum(1 for status in policy_statuses.values() if status == "Lapsed")
    cancelled_clients = sum(1 for status in policy_statuses.values() if status == "Cancelled")
    client_arrears = [client.arrears_info(today) for client in clients]
    clients_in_arrears = sum(1 for arrears in client_arrears if arrears['status'] == "In arrears")
    clients_up_to_date = sum(1 for arrears in client_arrears if arrears['status'] == "Up to date")
    total_outstanding_premiums = sum(
        (arrears['outstanding_balance'] for arrears in client_arrears),
        Decimal('0.00')
    )
    this_month_paid_client_ids = set(
        payments_for_request(request).filter(
            month_number=today.month,
            payment_date__year=today.year,
        ).values_list('client_id', flat=True)
    )
    this_month_defaulters = 0

    for client in clients:
        if policy_statuses[client.id] == "Cancelled":
            continue

        latest_payment = client.latest_payment()
        start_date = client.policy_start_date or (latest_payment.payment_date if latest_payment else None)

        if start_date and (start_date.year, start_date.month) > (today.year, today.month):
            continue

        if client.id not in this_month_paid_client_ids:
            this_month_defaulters += 1

    monthly_payments = payments_for_request(request).filter(
        payment_date__month=today.month,
        payment_date__year=today.year
    ).select_related('client', 'client__agent')

    total_premium_payments_this_month = sum(
        (payment.amount for payment in monthly_payments),
        Decimal('0.00')
    )

    total_commissions_payable_this_month = sum(
        (payment.commission_amount() for payment in monthly_payments if not payment.commission_paid),
        Decimal('0.00')
    )

    funeral_cases = cases_for_request(request)
    funeral_cases_scheduled = sum(1 for case in funeral_cases if case.status == FuneralCase.STATUS_SCHEDULED)
    funeral_cases_served = sum(1 for case in funeral_cases if case.status == FuneralCase.STATUS_SERVED)

    recent_payments = payments_for_request(request).order_by('-payment_date')[:5]

    return render(request, 'dashboard.html', {
        'total_clients': total_clients,
        'active_clients': active_clients,
        'lapsed_clients': lapsed_clients,
        'cancelled_clients': cancelled_clients,
        'clients_in_arrears': clients_in_arrears,
        'clients_up_to_date': clients_up_to_date,
        'total_outstanding_premiums': total_outstanding_premiums,
        'this_month_defaulters': this_month_defaulters,
        'total_premium_payments_this_month': total_premium_payments_this_month,
        'total_commissions_payable_this_month': total_commissions_payable_this_month,
        'funeral_cases_scheduled': funeral_cases_scheduled,
        'funeral_cases_served': funeral_cases_served,
        'recent_payments': recent_payments,
    })


def monthly_defaulters_report(request):
    rows, summary = monthly_defaulters_rows_for_request(request)
    groups = groups_for_request(request).order_by('name')
    agents = agents_for_request(request).order_by('name')
    month_choices = [(month, month_name[month]) for month in range(1, 13)]

    return render(request, 'monthly_defaulters_report.html', {
        'rows': rows,
        'summary': summary,
        'groups': groups,
        'agents': agents,
        'month_choices': month_choices,
        'search': request.GET.get('search', ''),
        'group_id': request.GET.get('group', ''),
        'agent_id': request.GET.get('agent', ''),
        'include_cancelled': request.GET.get('include_cancelled') == '1',
        'export_query': request.GET.urlencode(),
    })


def monthly_defaulters_report_export_csv(request):
    rows, summary = monthly_defaulters_rows_for_request(request)
    response = csv_response('monthly-defaulters-report.csv')
    writer = csv.writer(response)
    writer.writerow([
        'Selected Month',
        f"{summary['selected_month_name']} {summary['selected_year']}",
    ])
    writer.writerow([])
    writer.writerow([
        'Client Name',
        'Phone',
        'Client Group',
        'Sales Agent',
        'Policy Start Date',
        'Monthly Premium',
        'Latest Payment Date',
        'Policy Status',
        'Arrears Status',
        'Amount Expected',
    ])

    for row in rows:
        client = row['client']
        latest_payment = row['latest_payment']
        writer.writerow([
            client.name,
            client.phone,
            client.group.name if client.group else '',
            client.agent.name if client.agent else 'No Agent',
            client.policy_start_date or '',
            client.monthly_premium,
            latest_payment.payment_date if latest_payment else '',
            row['policy_status'],
            row['arrears_status'],
            row['amount_expected'],
        ])

    return response


def payment_reminder_message(client, amount_due, summary):
    month_year = f"{summary['selected_month_name']} {summary['selected_year']}"
    return (
        f"Dear {client.name}, this is a reminder that your funeral policy premium "
        f"of {amount_due} for {month_year} is due. Please make payment to keep "
        f"your policy active."
    )


def payment_reminders_rows_for_request(request):
    rows, summary = monthly_defaulters_rows_for_request(request)
    reminder_rows = []

    for row in rows:
        if row['is_cancelled']:
            continue

        client = row['client']
        amount_due = row['amount_expected']
        reminder_rows.append({
            'client': client,
            'amount_due': amount_due,
            'policy_status': row['policy_status'],
            'message': payment_reminder_message(client, amount_due, summary),
        })

    return reminder_rows, summary


def payment_reminders_report(request):
    rows, summary = payment_reminders_rows_for_request(request)
    groups = groups_for_request(request).order_by('name')
    agents = agents_for_request(request).order_by('name')
    month_choices = [(month, month_name[month]) for month in range(1, 13)]

    return render(request, 'payment_reminders_report.html', {
        'rows': rows,
        'summary': summary,
        'groups': groups,
        'agents': agents,
        'month_choices': month_choices,
        'search': request.GET.get('search', ''),
        'group_id': request.GET.get('group', ''),
        'agent_id': request.GET.get('agent', ''),
        'export_query': request.GET.urlencode(),
    })


def payment_reminders_export_csv(request):
    rows, summary = payment_reminders_rows_for_request(request)
    response = csv_response('payment-reminders.csv')
    writer = csv.writer(response)
    writer.writerow([
        'Client Name',
        'Phone',
        'Client Group',
        'Sales Agent',
        'Monthly Premium',
        'Policy Status',
        'Amount Due',
        'Reminder Message',
    ])

    for row in rows:
        client = row['client']
        writer.writerow([
            client.name,
            client.phone,
            client.group.name if client.group else '',
            client.agent.name if client.agent else 'No Agent',
            client.monthly_premium,
            row['policy_status'],
            row['amount_due'],
            row['message'],
        ])

    return response


def arrears_report(request):
    rows = arrears_rows_for_request(request)
    groups = groups_for_request(request).order_by('name')
    agents = agents_for_request(request).order_by('name')

    return render(request, 'arrears_report.html', {
        'rows': rows,
        'summary': arrears_summary(rows),
        'groups': groups,
        'agents': agents,
        'search': request.GET.get('search', ''),
        'group_id': request.GET.get('group', ''),
        'agent_id': request.GET.get('agent', ''),
        'arrears_status': request.GET.get('status', ''),
        'outstanding_only': request.GET.get('outstanding_only') == '1',
        'status_choices': ['Up to date', 'In arrears', 'Cancelled'],
        'export_query': request.GET.urlencode(),
    })


def arrears_report_export_csv(request):
    rows = arrears_rows_for_request(request)
    response = csv_response('arrears-report.csv')
    writer = csv.writer(response)
    writer.writerow([
        'Client Name',
        'Phone',
        'Client Group',
        'Sales Agent',
        'Monthly Premium',
        'Policy Start Date',
        'Latest Payment',
        'Policy Status',
        'Expected Months',
        'Months Paid',
        'Months Missed',
        'Total Expected',
        'Total Paid',
        'Outstanding Balance',
        'Arrears Status',
    ])

    for row in rows:
        client = row['client']
        arrears = row['arrears']
        latest_payment = arrears['latest_payment']
        writer.writerow([
            client.name,
            client.phone,
            client.group.name if client.group else '',
            client.agent.name if client.agent else 'No Agent',
            client.monthly_premium,
            client.policy_start_date or '',
            latest_payment.payment_date if latest_payment else '',
            row['policy_status'],
            arrears['expected_months'],
            arrears['months_paid'],
            arrears['months_missed'],
            arrears['total_expected'],
            arrears['total_paid'],
            arrears['outstanding_balance'],
            arrears['status'],
        ])

    return response


def premium_payment_report(request):
    status = request.GET.get('status')
    agent_id = request.GET.get('agent')
    client_id = request.GET.get('client')
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    payment_method = request.GET.get('payment_method')

    payments = payments_for_request(request).select_related('client', 'client__agent', 'client__group').order_by('-payment_date')

    if status == 'unpaid':
        payments = payments.filter(commission_paid=False)
    elif status == 'paid':
        payments = payments.filter(commission_paid=True)

    if agent_id:
        payments = payments.filter(client__agent_id=agent_id)

    if client_id:
        payments = payments.filter(client_id=client_id)

    if group_id:
        payments = payments.filter(client__group_id=group_id)

    if month:
        payments = payments.filter(payment_date__month=month)

    if year:
        payments = payments.filter(payment_date__year=year)

    if payment_method == 'bulk':
        payments = payments.filter(bulk_batch__isnull=False)
    elif payment_method == 'individual':
        payments = payments.filter(bulk_batch__isnull=True)

    total_amount = sum((payment.amount for payment in payments), Decimal('0.00'))
    total_commission = sum((payment.commission_amount() for payment in payments), Decimal('0.00'))

    return render(request, 'premium_payment_report.html', {
        'payments': payments,
        'total_amount': total_amount,
        'total_commission': total_commission,
        'status': status,
        'agent_id': agent_id,
        'client_id': client_id,
        'group_id': group_id,
        'month': month,
        'year': year,
        'payment_method': payment_method,
        'export_query': request.GET.urlencode(),
    })


def premium_payment_report_export_csv(request):
    status = request.GET.get('status')
    agent_id = request.GET.get('agent')
    client_id = request.GET.get('client')
    group_id = request.GET.get('group')
    month = request.GET.get('month')
    year = request.GET.get('year')
    payment_method = request.GET.get('payment_method')

    payments = payments_for_request(request).select_related('client', 'client__agent', 'client__group').order_by('-payment_date')

    if status == 'unpaid':
        payments = payments.filter(commission_paid=False)
    elif status == 'paid':
        payments = payments.filter(commission_paid=True)

    if agent_id:
        payments = payments.filter(client__agent_id=agent_id)

    if client_id:
        payments = payments.filter(client_id=client_id)

    if group_id:
        payments = payments.filter(client__group_id=group_id)

    if month:
        payments = payments.filter(payment_date__month=month)

    if year:
        payments = payments.filter(payment_date__year=year)

    if payment_method == 'bulk':
        payments = payments.filter(bulk_batch__isnull=False)
    elif payment_method == 'individual':
        payments = payments.filter(bulk_batch__isnull=True)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="premium-payment-report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'PaymentID',
        'Client',
        'Agent',
        'Client Group',
        'Amount Paid',
        'Payment Method',
        'Month Number',
        'Payment Year',
        'Receipt Number',
        'Commission Percentage',
        'Commission Amount',
        'Commission Status',
        'Date Paid',
    ])

    for payment in payments:
        writer.writerow([
            f'PAY-{payment.id:06d}',
            payment.client.name,
            payment.client.agent.name if payment.client.agent else 'No Agent',
            payment.client.group.name if payment.client.group else '',
            payment.amount,
            'Bulk Stop Order' if payment.bulk_batch_id else 'Individual',
            payment.month_number,
            payment.payment_date.year,
            payment.manual_receipt_number or '',
            payment.commission_percentage(),
            payment.commission_amount(),
            'Paid' if payment.commission_paid else 'Unpaid',
            payment.payment_date,
        ])

    return response


def agent_monthly_commission_summary(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    agents = agents_for_request(request)
    summary_data = []

    for agent in agents:
        payments = payments_for_request(request).filter(client__agent=agent)

        if month:
            payments = payments.filter(payment_date__month=month)

        if year:
            payments = payments.filter(payment_date__year=year)

        total_premiums = sum((payment.amount for payment in payments), Decimal('0.00'))
        total_commission = sum((payment.commission_amount() for payment in payments), Decimal('0.00'))

        paid_commission = sum(
            (payment.commission_amount() for payment in payments if payment.commission_paid),
            Decimal('0.00')
        )

        unpaid_commission = sum(
            (payment.commission_amount() for payment in payments if not payment.commission_paid),
            Decimal('0.00')
        )

        summary_data.append({
            'agent': agent,
            'total_premiums': total_premiums,
            'total_commission': total_commission,
            'paid_commission': paid_commission,
            'unpaid_commission': unpaid_commission,
        })

    return render(request, 'agent_monthly_commission_summary.html', {
        'summary_data': summary_data,
        'month': month,
        'year': year,
    })

def funeralcase_report(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    cases = cases_for_request(request).select_related('client', 'policy_member').order_by('-service_date', '-id')

    if month:
        cases = cases.filter(service_date__month=month)

    if year:
        cases = cases.filter(service_date__year=year)

    case_data = []
    scheduled_count = 0
    served_count = 0

    for case in cases:
        status = case.status

        if status == FuneralCase.STATUS_SCHEDULED:
            scheduled_count += 1
        elif status == FuneralCase.STATUS_SERVED:
            served_count += 1

        case_data.append({
            'case': case,
            'status': status,
            'eligibility_info': case.eligibility_info(),
        })

    return render(request, 'funeralcase_report.html', {
        'case_data': case_data,
        'scheduled_count': scheduled_count,
        'served_count': served_count,
        'month': month,
        'year': year,
        'export_query': request.GET.urlencode(),
    })


def funeralcase_report_export_csv(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    cases = cases_for_request(request).select_related('client', 'policy_member').order_by('-service_date', '-id')

    if month:
        cases = cases.filter(service_date__month=month)

    if year:
        cases = cases.filter(service_date__year=year)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="funeral-cases-report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Client',
        'Person Served / Deceased',
        'Service Date',
        'Claim Status',
        'Policy Member',
        'Policy Status',
        'Eligibility',
        'Eligibility Message',
        'Notes',
    ])

    for case in cases:
        eligibility_info = case.eligibility_info()
        writer.writerow([
            case.client.name,
            case.deceased_name,
            case.service_date or '',
            case.status,
            case.policy_member.full_name if case.policy_member else '',
            case.client.policy_status(),
            'Eligible' if eligibility_info['eligible'] else 'Not eligible',
            eligibility_info['message'],
            case.notes or '',
        ])

    return response


def claim_cost_rows_for_request(request):
    start_date = parse_date(request.GET.get('start_date') or '')
    end_date = parse_date(request.GET.get('end_date') or '')
    status = request.GET.get('status')
    search = request.GET.get('search', '').strip()

    cases = cases_for_request(request).select_related(
        'client',
        'client__policy_type',
        'policy_member',
    ).order_by('-service_date', '-id')

    if start_date:
        cases = cases.filter(service_date__gte=start_date)

    if end_date:
        cases = cases.filter(service_date__lte=end_date)

    if status:
        cases = cases.filter(status=status)

    if search:
        cases = cases.filter(
            Q(client__name__icontains=search) |
            Q(deceased_name__icontains=search)
        )

    rows = []
    total_report_cost = Decimal('0.00')
    categories = [choice[0] for choice in FuneralCaseExpense.CATEGORY_CHOICES]

    for case in cases:
        expenses = list(
            expenses_for_request(request)
            .filter(funeral_case=case)
            .order_by('category', 'expense_date', 'id')
        )
        total_expenses = sum((expense.amount for expense in expenses), Decimal('0.00'))
        breakdown = {category: Decimal('0.00') for category in categories}

        for expense in expenses:
            breakdown[expense.category] += expense.amount

        total_report_cost += total_expenses
        rows.append({
            'case': case,
            'expenses': expenses,
            'total_expenses': total_expenses,
            'breakdown': breakdown,
        })

    summary = {
        'total_cases': len(rows),
        'total_report_cost': total_report_cost,
    }

    return rows, summary


def claim_cost_report(request):
    rows, summary = claim_cost_rows_for_request(request)

    return render(request, 'claim_cost_report.html', {
        'rows': rows,
        'summary': summary,
        'status_choices': FuneralCase.STATUS_CHOICES,
        'start_date': request.GET.get('start_date', ''),
        'end_date': request.GET.get('end_date', ''),
        'status': request.GET.get('status', ''),
        'search': request.GET.get('search', ''),
        'export_query': request.GET.urlencode(),
    })


def claim_cost_report_export_csv(request):
    rows, summary = claim_cost_rows_for_request(request)
    response = csv_response('claim-cost-report.csv')
    writer = csv.writer(response)
    writer.writerow([
        'Funeral Case',
        'Client',
        'Claim Status',
        'Service Date',
        'Total Expenses',
        'Expense Breakdown',
    ])

    for row in rows:
        case = row['case']
        breakdown = '; '.join(
            f"{category}: {amount}"
            for category, amount in row['breakdown'].items()
            if amount > Decimal('0.00')
        )
        writer.writerow([
            case.deceased_name,
            case.client.name,
            case.status,
            case.service_date or '',
            row['total_expenses'],
            breakdown,
        ])

    writer.writerow([])
    writer.writerow(['Total Cases', summary['total_cases']])
    writer.writerow(['Total Claim Cost', summary['total_report_cost']])
    return response


def management_summary_data(request):
    period = selected_report_period(request)
    date_from = period['date_from']
    date_to = period['date_to']

    premium_payments = payments_for_request(request).select_related('client', 'client__agent').filter(
        payment_date__gte=date_from,
        payment_date__lte=date_to,
    )
    claim_expenses = expenses_for_request(request).filter(
        expense_date__gte=date_from,
        expense_date__lte=date_to,
    )
    clients = list(clients_for_request(request).prefetch_related('premiumpayment_set'))
    funeral_cases = cases_for_request(request)

    total_premiums_collected = sum(
        (payment.amount for payment in premium_payments),
        Decimal('0.00'),
    )
    total_commissions_payable = sum(
        (payment.commission_amount() for payment in premium_payments),
        Decimal('0.00'),
    )
    total_commissions_paid = sum(
        (payment.commission_amount() for payment in premium_payments if payment.commission_paid),
        Decimal('0.00'),
    )
    total_unpaid_commissions = total_commissions_payable - total_commissions_paid
    total_claim_expenses = sum(
        (expense.amount for expense in claim_expenses),
        Decimal('0.00'),
    )
    net_position = total_premiums_collected - total_commissions_payable - total_claim_expenses

    policy_status_counts = {
        'active': 0,
        'lapsed': 0,
        'cancelled': 0,
    }
    clients_in_arrears = 0
    total_outstanding_premiums = Decimal('0.00')

    for client in clients:
        policy_status = client.policy_status()
        if policy_status in ["Active", "Active - Waiting Period"]:
            policy_status_counts['active'] += 1
        elif policy_status == "Lapsed":
            policy_status_counts['lapsed'] += 1
        elif policy_status == "Cancelled":
            policy_status_counts['cancelled'] += 1

        arrears = client.arrears_info(date_to)
        if arrears['status'] == "In arrears":
            clients_in_arrears += 1
        total_outstanding_premiums += arrears['outstanding_balance']

    claim_status_counts = {
        status: 0
        for status, _label in FuneralCase.STATUS_CHOICES
    }
    for case in funeral_cases:
        claim_status_counts[case.status] = claim_status_counts.get(case.status, 0) + 1

    return {
        'period': period,
        'total_premiums_collected': total_premiums_collected,
        'total_commissions_payable': total_commissions_payable,
        'total_commissions_paid': total_commissions_paid,
        'total_unpaid_commissions': total_unpaid_commissions,
        'total_claim_expenses': total_claim_expenses,
        'net_position': net_position,
        'total_outstanding_premiums': total_outstanding_premiums,
        'active_clients': policy_status_counts['active'],
        'lapsed_clients': policy_status_counts['lapsed'],
        'cancelled_clients': policy_status_counts['cancelled'],
        'clients_in_arrears': clients_in_arrears,
        'claim_status_counts': claim_status_counts,
    }


def management_summary_report(request):
    summary = management_summary_data(request)
    month_choices = [(month, month_name[month]) for month in range(1, 13)]

    return render(request, 'management_summary_report.html', {
        'summary': summary,
        'month_choices': month_choices,
        'date_from': request.GET.get('date_from', ''),
        'date_to': request.GET.get('date_to', ''),
        'month': str(summary['period']['month']),
        'year': str(summary['period']['year']),
        'export_query': request.GET.urlencode(),
    })


def management_summary_report_export_csv(request):
    summary = management_summary_data(request)
    response = csv_response('management-summary-report.csv')
    writer = csv.writer(response)
    writer.writerow(['Management Summary'])
    writer.writerow(['Date From', summary['period']['date_from']])
    writer.writerow(['Date To', summary['period']['date_to']])
    writer.writerow([])
    writer.writerow(['Metric', 'Value'])
    writer.writerow(['Total Premiums Collected', summary['total_premiums_collected']])
    writer.writerow(['Total Commissions Payable', summary['total_commissions_payable']])
    writer.writerow(['Total Commissions Paid', summary['total_commissions_paid']])
    writer.writerow(['Total Unpaid Commissions', summary['total_unpaid_commissions']])
    writer.writerow(['Total Funeral Claim Expenses', summary['total_claim_expenses']])
    writer.writerow(['Net Position', summary['net_position']])
    writer.writerow(['Total Outstanding Premiums', summary['total_outstanding_premiums']])
    writer.writerow(['Active Clients', summary['active_clients']])
    writer.writerow(['Lapsed Clients', summary['lapsed_clients']])
    writer.writerow(['Cancelled Clients', summary['cancelled_clients']])
    writer.writerow(['Clients In Arrears', summary['clients_in_arrears']])
    writer.writerow([])
    writer.writerow(['Claim Status', 'Count'])
    for status, count in summary['claim_status_counts'].items():
        writer.writerow([status, count])
    return response


def client_status_report(request):
    status = request.GET.get('status')
    clients = clients_for_request(request).select_related('agent')
    client_data = []
    active_count = 0
    lapsed_count = 0
    cancelled_count = 0

    for client in clients:
        client_status = client.policy_status()

        if client_status in ["Active", "Active - Waiting Period"]:
            active_count += 1
        elif client_status == "Lapsed":
            lapsed_count += 1
        elif client_status == "Cancelled":
            cancelled_count += 1

        if status and client_status != status:
            continue

        client_data.append({
            'client': client,
            'status': client_status,
        })

    return render(request, 'client_status_report.html', {
        'client_data': client_data,
        'status': status,
        'active_count': active_count,
        'lapsed_count': lapsed_count,
        'cancelled_count': cancelled_count,
    })


def policy_member_limit_info(client):
    used = PolicyMember.objects.filter(client=client).count()
    maximum = None

    if client.policy_type and client.policy_type.max_dependents:
        maximum = client.policy_type.max_dependents

    remaining = None
    limit_reached = False

    if maximum is not None:
        remaining = max(maximum - used, 0)
        limit_reached = used >= maximum

    return {
        'used': used,
        'maximum': maximum,
        'remaining': remaining,
        'limit_reached': limit_reached,
    }


def client_profile(request, client_id):
    client = get_object_or_404(clients_for_request(request), id=client_id)

    members = members_for_request(request).filter(client=client)
    payments = payments_for_request(request).filter(client=client).order_by('-payment_date')
    cases = cases_for_request(request).filter(client=client).select_related('policy_member').order_by('-service_date', '-id')
    policy_changes = client.policy_change_history.select_related(
        'old_policy_type',
        'new_policy_type',
        'changed_by'
    )
    latest_payment = client.latest_payment()
    total_paid = client.total_paid()
    arrears = client.arrears_info()
    eligibility_info = client.claim_eligibility_info()
    member_limit = policy_member_limit_info(client)
    today = date.today()

    member_data = []
    for member in members:
        age = None
        if member.date_of_birth:
            age = (
                today.year
                - member.date_of_birth.year
                - ((today.month, today.day) < (member.date_of_birth.month, member.date_of_birth.day))
            )

        member_data.append({
            'member': member,
            'age': age,
            'age_display': age if age is not None else 'Not set',
        })

    case_data = []
    for case in cases:
        case_data.append({
            'case': case,
            'status': case.status,
        })

    return render(request, 'client_profile.html', {
        'client': client,
        'member_data': member_data,
        'payments': payments,
        'case_data': case_data,
        'policy_changes': policy_changes,
        'latest_payment': latest_payment,
        'total_paid': total_paid,
        'arrears': arrears,
        'eligibility_info': eligibility_info,
        'member_limit': member_limit,
    })


def client_policy_document(request, client_id):
    client = get_object_or_404(
        clients_for_request(request).select_related('agent', 'group', 'policy_type'),
        id=client_id
    )
    members = members_for_request(request).filter(client=client).order_by('relationship', 'full_name')

    return render(request, 'client_policy_document.html', {
        'client': client,
        'members': members,
        'date_printed': date.today(),
    })


def add_policy_member(request, client_id):
    from datetime import date

    client = get_object_or_404(clients_for_request(request), id=client_id)
    member_limit = policy_member_limit_info(client)

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        relationship = request.POST.get('relationship')
        date_of_birth = request.POST.get('date_of_birth')

        error = None

        if member_limit['limit_reached']:
            error = f"This policy allows a maximum of {member_limit['maximum']} dependents."

        if not error and relationship == "Spouse":
            spouse_exists = members_for_request(request).filter(
                client=client,
                relationship="Spouse"
            ).exists()

            if spouse_exists:
                error = "This client already has a spouse."

        if not error and relationship == "Child" and date_of_birth:
            birth_date = date.fromisoformat(date_of_birth)
            age = (
                date.today().year
                - birth_date.year
                - ((date.today().month, date.today().day) < (birth_date.month, birth_date.day))
            )

            if age >= 23:
                error = "Children must be under 23 years old."

        if error:
            return render(request, 'add_policy_member.html', {
                'client': client,
                'member_limit': member_limit,
                'error': error
            })

        PolicyMember.objects.create(
            client=client,
            full_name=full_name,
            relationship=relationship,
            date_of_birth=date_of_birth
        )

        return redirect('client_profile', client_id=client.id)

    return render(request, 'add_policy_member.html', {
        'client': client,
        'member_limit': member_limit,
    })
def mark_member_served(request, member_id):
    member = get_object_or_404(members_for_request(request), id=member_id)
    client = member.client
    eligibility_info = client.member_claim_eligibility_info(member)

    if request.method == 'POST':
        date_of_death = request.POST.get('date_of_death')
        service_date = request.POST.get('service_date')
        service_location = request.POST.get('service_location')
        death_type = request.POST.get('death_type')

        if not eligibility_info["eligible"]:
            return render(request, 'mark_member_served.html', {
                'member': member,
                'eligibility_info': eligibility_info,
                'error': eligibility_info["message"]
            })

        member.served = True
        member.date_served = service_date
        member.save()

        FuneralCase.objects.create(
            client=client,
            policy_member=member,
            deceased_name=member.full_name,
            date_of_death=date_of_death,
            service_date=service_date,
            service_location=service_location,
            status=FuneralCase.STATUS_SERVED,
            approved_at=timezone.now(),
            served_at=timezone.now(),
            eligibility_checked_at=timezone.now(),
            eligibility_result=True,
            eligibility_message=eligibility_info["message"],
            notes=f"{member.relationship} served under policy. Death type: {death_type}"
        )

        return redirect('client_profile', client_id=client.id)

    return render(request, 'mark_member_served.html', {
        'member': member,
        'eligibility_info': eligibility_info,
    })

def cancel_policy(request, client_id):
    client = get_object_or_404(clients_for_request(request), id=client_id)
    client.manual_status = "Cancelled"
    client.save()
    return redirect('client_profile', client_id=client.id)
def reinstate_policy(request, client_id):
    client = get_object_or_404(clients_for_request(request), id=client_id)
    client.manual_status = "Reinstated"
    client.save()
    return redirect('client_profile', client_id=client.id)


for view_name in [
    'client_list',
    'demo_guide',
    'client_delete',
    'client_create',
    'funeralcase_list',
    'client_update',
    'funeralcase_create',
    'client_cases',
    'premium_payment_list',
    'premium_payment_receipt',
    'premium_payment_create',
    'agent_commission_list',
    'agent_commission_export_csv',
    'mark_commission_paid',
    'client_group_list',
    'client_group_create',
    'client_group_update',
    'client_group_detail',
    'client_group_deduction_schedule_export_csv',
    'client_group_bulk_payments',
    'bulk_payment_batch_list',
    'bulk_payment_batch_export_csv',
    'bulk_payment_batch_detail',
    'dashboard',
    'premium_payment_report',
    'premium_payment_report_export_csv',
    'agent_monthly_commission_summary',
    'funeralcase_report',
    'funeralcase_report_export_csv',
    'claim_cost_report',
    'claim_cost_report_export_csv',
    'management_summary_report',
    'management_summary_report_export_csv',
    'client_status_report',
    'client_profile',
    'client_policy_document',
    'add_policy_member',
    'mark_member_served',
    'cancel_policy',
    'reinstate_policy',
]:
    globals()[view_name] = login_required(globals()[view_name])
