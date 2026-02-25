import pytest
from django.urls import reverse
from django.utils import timezone

from apps.invoices.models import Invoice


@pytest.mark.django_db
def test_invoice_defaults_to_unpaid(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    assert invoice.is_paid is False
    assert invoice.paid_at is None


@pytest.mark.django_db
def test_invoice_mark_as_paid_sets_fields(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    assert invoice.is_paid is False
    assert invoice.paid_at is None

    invoice.mark_as_paid()

    assert invoice.is_paid is True
    assert invoice.paid_at is not None
    assert isinstance(invoice.paid_at, timezone.datetime)


@pytest.mark.django_db
def test_invoice_mark_as_paid_with_custom_date(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    from datetime import datetime
    custom_date = timezone.make_aware(datetime(2024, 1, 15, 10, 30, 0))
    invoice.mark_as_paid(paid_at=custom_date)

    assert invoice.is_paid is True
    assert invoice.paid_at == custom_date


@pytest.mark.django_db
def test_invoice_mark_as_paid_is_idempotent(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    invoice.mark_as_paid()
    first_paid_at = invoice.paid_at

    invoice.mark_as_paid()

    assert invoice.is_paid is True
    assert invoice.paid_at == first_paid_at


@pytest.mark.django_db
def test_invoice_mark_as_unpaid_clears_fields(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    invoice.mark_as_paid()
    assert invoice.is_paid is True
    assert invoice.paid_at is not None

    invoice.mark_as_unpaid()

    assert invoice.is_paid is False
    assert invoice.paid_at is None


@pytest.mark.django_db
def test_invoice_mark_as_unpaid_is_idempotent(
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    invoice.mark_as_unpaid()

    assert invoice.is_paid is False
    assert invoice.paid_at is None


@pytest.mark.django_db
def test_api_mark_invoice_as_paid(
    api_client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    api_client.force_authenticate(user=user)
    url = reverse("invoice-mark-as-paid", kwargs={"pk": invoice.id})
    response = api_client.post(url, HTTP_X_ORG_ID=str(org.id))

    assert response.status_code == 200
    assert response.data["is_paid"] is True
    assert response.data["paid_at"] is not None

    invoice.refresh_from_db()
    assert invoice.is_paid is True
    assert invoice.paid_at is not None


@pytest.mark.django_db
def test_api_mark_invoice_as_unpaid(
    api_client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )
    invoice.mark_as_paid()

    api_client.force_authenticate(user=user)
    url = reverse("invoice-mark-as-unpaid", kwargs={"pk": invoice.id})
    response = api_client.post(url, HTTP_X_ORG_ID=str(org.id))

    assert response.status_code == 200
    assert response.data["is_paid"] is False
    assert response.data["paid_at"] is None

    invoice.refresh_from_db()
    assert invoice.is_paid is False
    assert invoice.paid_at is None


@pytest.mark.django_db
def test_api_mark_as_paid_requires_authentication(
    api_client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    url = reverse("invoice-mark-as-paid", kwargs={"pk": invoice.id})
    response = api_client.post(url, HTTP_X_ORG_ID=str(org.id))

    assert response.status_code == 401


@pytest.mark.django_db
def test_api_mark_as_paid_requires_ownership(
    api_client,
    user_factory,
    organization_factory,
    company_factory,
):
    user1 = user_factory()
    user2 = user_factory()
    org = organization_factory(user=user1)
    company = company_factory(organization=org, owner=user1)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user1,
    )

    api_client.force_authenticate(user=user2)
    url = reverse("invoice-mark-as-paid", kwargs={"pk": invoice.id})
    response = api_client.post(url, HTTP_X_ORG_ID=str(org.id))

    assert response.status_code == 403


@pytest.mark.django_db
def test_web_mark_invoice_as_paid(
    client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    client.force_login(user)
    session = client.session
    session["active_org_id"] = str(org.id)
    session.save()

    url = reverse("web:invoices_mark_paid", kwargs={"invoice_id": invoice.id})
    response = client.post(url)

    assert response.status_code == 302

    invoice.refresh_from_db()
    assert invoice.is_paid is True
    assert invoice.paid_at is not None


@pytest.mark.django_db
def test_web_mark_invoice_as_unpaid(
    client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )
    invoice.mark_as_paid()

    client.force_login(user)
    session = client.session
    session["active_org_id"] = str(org.id)
    session.save()

    url = reverse("web:invoices_mark_unpaid", kwargs={"invoice_id": invoice.id})
    response = client.post(url)

    assert response.status_code == 302

    invoice.refresh_from_db()
    assert invoice.is_paid is False
    assert invoice.paid_at is None


@pytest.mark.django_db
def test_web_mark_as_paid_requires_login(
    client,
    user_factory,
    organization_factory,
    company_factory,
):
    user = user_factory()
    org = organization_factory(user=user)
    company = company_factory(organization=org, owner=user)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user,
    )

    url = reverse("web:invoices_mark_paid", kwargs={"invoice_id": invoice.id})
    response = client.post(url)

    assert response.status_code == 302
    assert "/login" in response.url


@pytest.mark.django_db
def test_web_mark_as_paid_requires_ownership(
    client,
    user_factory,
    organization_factory,
    company_factory,
):
    user1 = user_factory()
    user2 = user_factory()
    org = organization_factory(user=user1)
    company = company_factory(organization=org, owner=user1)

    invoice = Invoice.objects.create(
        organization=org,
        company=company,
        recipient_name="Test Client",
        recipient_address="Street 1",
        recipient_zip="1234",
        recipient_city="City",
        created_by=user1,
    )

    client.force_login(user2)
    session = client.session
    session["active_org_id"] = str(org.id)
    session.save()

    url = reverse("web:invoices_mark_paid", kwargs={"invoice_id": invoice.id})
    response = client.post(url)

    assert response.status_code == 302


