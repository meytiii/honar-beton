import pytest

from apps.catalog.tests.helpers import client_for, make_customer, make_staff


@pytest.fixture
def customer():
    return make_customer("09190000001")


@pytest.fixture
def other_customer():
    return make_customer("09190000002")


@pytest.fixture
def sales_manager():
    return make_staff("SalesManager", "09190000003")


@pytest.fixture
def order_operator():
    return make_staff("OrderOperator", "09190000004")


@pytest.fixture
def content_manager():
    return make_staff("ContentManager", "09190000005")


@pytest.fixture
def super_admin():
    return make_staff("SuperAdmin", "09190000006")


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
def manager_client(content_manager):
    return client_for(content_manager)


@pytest.fixture
def operator_client(order_operator):
    return client_for(order_operator)
