from datetime import date

from django.db.utils import OperationalError, ProgrammingError

from .models import CompanyProfile


DEFAULT_COMPANY_NAME = "Funeral Management System"


def company_profile(request):
    try:
        profile = CompanyProfile.objects.order_by("id").first()
    except (ProgrammingError, OperationalError):
        profile = None

    logo_url = ""

    if profile and profile.logo:
        try:
            logo_url = profile.logo.url
        except ValueError:
            logo_url = ""

    return {
        "company_profile": profile,
        "company_name": profile.company_name if profile and profile.company_name else DEFAULT_COMPANY_NAME,
        "company_logo_url": logo_url,
        "company_print_date": date.today(),
    }
