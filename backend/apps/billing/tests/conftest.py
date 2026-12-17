import pytest

from apps.billing.gateways import MockZarinpalGateway
from apps.catalog.tests.helpers import client_for, make_category, make_customer, make_staff


@pytest.fixture
def customer():
    user = make_customer("09170000001")
    user.full_name = "مشتری آزمایشی"
    user.save(update_fields=["full_name"])
    return user


@pytest.fixture
def other_customer():
    user = make_customer("09170000002")
    user.full_name = "مشتری دیگر"
    user.save(update_fields=["full_name"])
    return user


@pytest.fixture
def sales_manager():
    return make_staff("SalesManager", "09170000003")


@pytest.fixture
def order_operator():
    return make_staff("OrderOperator", "09170000004")


@pytest.fixture
def content_manager():
    return make_staff("ContentManager", "09170000005")


@pytest.fixture
def super_admin():
    return make_staff("SuperAdmin", "09170000006")


@pytest.fixture
def customer_client(customer):
    return client_for(customer)


@pytest.fixture
def other_client(other_customer):
    return client_for(other_customer)


@pytest.fixture
def admin_client(sales_manager):
    return client_for(sales_manager)


@pytest.fixture
def category():
    return make_category("دسته مالی", "billing-category")


@pytest.fixture(autouse=True)
def reset_mock_gateway():
    MockZarinpalGateway.reset()
    yield
    MockZarinpalGateway.reset()


class CapturingMessageProvider:
    def __init__(self):
        self.messages = []

    def send_otp(self, phone_number, code):
        pass

    def send_message(self, phone_number, message):
        self.messages.append((phone_number, message))


@pytest.fixture
def sms_provider(monkeypatch):
    provider = CapturingMessageProvider()
    monkeypatch.setattr("apps.accounts.sms.get_sms_provider", lambda: provider)
    return provider
