"""Offline web page checks for Feature 7."""

from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.accounts import CustomerAccounts
from copilot.customer_agent import load_customers
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk


def make_client(tmp_path, accounts=None, responses=None, store=None, desk=None):
    app = create_app(
        model=FakeChatModel(responses or []),
        store=store or Store(today='2026-12-21', db_path=tmp_path / 'store.db'),
        desk=desk or FakeTicketDesk(),
        search=FakeHelpSearch(),
        customers=load_customers(),
        accounts=accounts or CustomerAccounts(tmp_path / 'accounts.db'),
        log_path=tmp_path / 'web.jsonl',
    )
    return TestClient(app)


def test_W1_login_page_and_failure_message_are_present(tmp_path):
    response = make_client(tmp_path).get('/')
    assert response.status_code == 200
    assert 'customer_id' in response.text and 'last4' in response.text
    script = make_client(tmp_path).get('/static/app.js').text
    assert 'login-error' in response.text
    assert "error.textContent = problem.message" in script


def test_W2_to_W7_chat_controls_and_backend_endpoints_are_present(tmp_path):
    client = make_client(tmp_path)
    page = client.get('/').text
    script = client.get('/static/app.js').text
    assert client.get('/static/style.css').status_code == 200
    for label in ('Send', 'Talk to a person', 'My tickets', 'New chat', 'Log out'):
        assert label in page
    for route in ('/api/login', '/api/chat/stream', '/api/tickets', '/api/logout'):
        assert route in script
    assert 'disabled' in script and 'typing' in script.casefold()


def test_stream_delivers_reply_and_enter_or_talk_controls_are_wired(tmp_path):
    client = make_client(tmp_path, responses=['A short answer.'])
    token = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()['token']
    response = client.post('/api/chat/stream', headers={'Authorization': f'Bearer {token}'}, json={
        'chat_id': 'stream-test', 'message': 'hello',
    })
    assert response.status_code == 200
    assert '"type": "delta"' in response.text
    assert '"type": "done"' in response.text
    assert 'A short answer.' in response.text
    script = client.get('/static/app.js').text
    assert "event.key === 'Enter' && !event.shiftKey" in script
    assert 'activeStream.abort()' in script and 'await activeSend' in script


def test_stream_never_exposes_product_tool_json(tmp_path):
    client = make_client(tmp_path, responses=[
        {'tool': 'find_products', 'args': {'query': 'egg'}},
        'Eggs are in stock.',
    ])
    token = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()['token']
    response = client.post('/api/chat/stream', headers={'Authorization': f'Bearer {token}'}, json={
        'chat_id': 'product-search', 'message': 'Do you have eggs?',
    })
    assert response.status_code == 200
    assert 'Eggs are in stock.' in response.text
    assert '"sku"' not in response.text and 'F-106' not in response.text


def test_W3_W4_W5_reply_hides_sources_and_keeps_public_ticket_fields(tmp_path):
    script = make_client(tmp_path).get('/static/app.js').text
    assert 'sources' not in script and 'ticket_id' in script and 'staff_reply' in script
    assert 'internal_note' not in script


def test_W8_page_calls_backend_and_has_phone_layout_without_secrets(tmp_path):
    client = make_client(tmp_path)
    page = client.get('/').text
    script = client.get('/static/app.js').text
    css = client.get('/static/style.css').text
    assert 'http://' not in page and 'https://' not in page
    assert 'fetch(' in script and 'http://' not in script and 'https://' not in script
    assert 'GOOGLE_API_KEY' not in page + script
    assert '@media' in css and 'max-width: 600px' in css


def test_signup_creates_persistent_account_that_can_log_in(tmp_path):
    db_path = tmp_path / 'accounts.db'
    client = make_client(tmp_path, CustomerAccounts(db_path))
    created = client.post('/api/signup', json={
        'name': 'Test Shopper', 'phone': '0300-555-9876', 'area': 'Gulshan-e-Iqbal'
    })
    assert created.status_code == 201
    customer = created.json()
    assert customer == {'customer_id': 'C-126', 'name': 'Test Shopper'}
    logged_in = client.post('/api/login', json={'customer_id': customer['customer_id'], 'last4': '9876'})
    assert logged_in.status_code == 200
    assert logged_in.json()['name'] == customer['name']

    restarted = make_client(tmp_path, CustomerAccounts(db_path))
    returned = restarted.post('/api/login', json={'customer_id': customer['customer_id'], 'last4': '9876'})
    assert returned.status_code == 200


def test_signup_rejects_duplicate_phone_and_invalid_fields(tmp_path):
    client = make_client(tmp_path)
    payload = {'name': 'Test Shopper', 'phone': '03005559876', 'area': 'Gulshan'}
    assert client.post('/api/signup', json=payload).status_code == 201
    assert client.post('/api/signup', json=payload).status_code == 409
    assert client.post('/api/signup', json={**payload, 'phone': '123'}).status_code == 422


def test_signup_form_and_switch_controls_exist(tmp_path):
    page = make_client(tmp_path).get('/').text
    script = make_client(tmp_path).get('/static/app.js').text
    assert 'Sign up' in page and 'Full name' in page and 'Phone number' in page and 'Area' in page
    assert '/api/signup' in script and 'Back to log in' in page


def test_shop_places_and_lists_only_customer_orders_while_basket_is_editable(tmp_path):
    client = make_client(tmp_path)
    first_login = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()
    first_headers = {'Authorization': f"Bearer {first_login['token']}"}
    products = client.get('/api/shop/products', headers=first_headers).json()['products']
    assert any(product['sku'] == 'G-201' and product['in_stock'] for product in products)

    placed = client.post('/api/shop/orders', headers=first_headers, json={
        'items': [{'sku': 'G-201', 'qty': 1}],
    })
    assert placed.status_code == 201
    order_id = placed.json()['order']['order_id']
    assert placed.json()['order']['status'] == 'placed'
    assert client.patch(f'/api/shop/orders/{order_id}', headers=first_headers, json={
        'items': [{'sku': 'G-201', 'qty': 2}],
    }).status_code == 404
    script = client.get('/static/app.js').text
    assert 'cart.delete(sku)' in script and "remove.textContent = 'Remove'" in script
    assert "quantity.type = 'number'" in script and 'Save changes' not in script

    second_login = client.post('/api/login', json={'customer_id': 'C-102', 'last4': '5678'}).json()
    second_headers = {'Authorization': f"Bearer {second_login['token']}"}
    assert all(order['order_id'] != order_id
               for order in client.get('/api/shop/orders', headers=second_headers).json()['orders'])
    assert client.patch(f'/api/shop/orders/{order_id}', headers=second_headers, json={
        'items': [{'sku': 'G-201', 'qty': 3}],
    }).status_code == 404
    assert "out_for_delivery: 'On the way'" in script


def test_shop_cancellation_creates_staff_request_without_changing_order_status(tmp_path):
    desk = FakeTicketDesk()
    client = make_client(tmp_path, desk=desk)
    token = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()['token']
    headers = {'Authorization': f'Bearer {token}'}
    order = client.post('/api/shop/orders', headers=headers, json={
        'items': [{'sku': 'G-201', 'qty': 1}],
    }).json()['order']
    result = client.post(f"/api/shop/orders/{order['order_id']}/cancel", headers=headers)
    assert result.status_code == 200
    assert result.json()['order_status'] == 'placed'
    assert desk.tickets[result.json()['ticket_id']]['reason'] == 'asked_for_human'
    script = client.get('/static/app.js').text
    assert "cancel.textContent = 'Sending request…'" in script
    assert 'notice.textContent = `Request sent.' in script


def test_streamed_explicit_refund_uses_the_store_result(tmp_path):
    client = make_client(tmp_path)
    token = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()['token']
    response = client.post('/api/chat/stream', headers={'Authorization': f'Bearer {token}'}, json={
        'chat_id': 'refund-check',
        'message': 'Can I get a refund for the damaged F-102 in QB-1001?',
    })
    assert response.status_code == 200
    assert 'approved for Rs 520' in response.text
    assert 'RF-0001' in response.text


def test_stream_failure_shows_a_connection_error_event(tmp_path):
    client = make_client(tmp_path)
    token = client.post('/api/login', json={'customer_id': 'C-101', 'last4': '4567'}).json()['token']
    response = client.post('/api/chat/stream', headers={'Authorization': f'Bearer {token}'}, json={
        'chat_id': 'failure-check', 'message': 'hello',
    })
    assert '"type": "error"' in response.text
    assert 'Check your connection and try again.' in response.text
