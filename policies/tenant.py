from .models import CompanyProfile


def selected_superuser_company(request):
    return CompanyProfile.objects.order_by("id").first()


def get_current_company(request):
    return CompanyProfile.objects.order_by("id").first()


def get_current_company_membership(request):
    return None


def can_manage_company_users(request):
    return False


def scoped_queryset(request, model):
    return model.objects.all()


def assign_company(instance, company):
    if company is not None and hasattr(instance, "company_id") and not instance.company_id:
        instance.company = company
    return instance
