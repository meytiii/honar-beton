import pytest

from apps.catalog.tests.helpers import client_for, make_category, make_customer, make_staff


@pytest.fixture
def customer():
    return make_customer("09150000001")


@pytest.fixture
def other_customer():
    return make_customer("09150000002")


@pytest.fixture
def sales_manager():
    return make_staff("SalesManager", "09150000003")


@pytest.fixture
def order_operator():
    return make_staff("OrderOperator", "09150000004")


@pytest.fixture
def content_manager():
    return make_staff("ContentManager", "09150000005")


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
    return make_category("دسته تست", "order-category")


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
