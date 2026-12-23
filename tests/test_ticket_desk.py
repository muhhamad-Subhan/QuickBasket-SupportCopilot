"""Offline checks for ticket storage and staff updates."""

from copilot.store import Store
from copilot.tickets import TicketDesk, approve_refund_ticket, reject_refund_ticket, ticket_message


def test_T1_ticket_and_refund_survive_restart(tmp_path):
    db = tmp_path / 'desk.db'
    desk = TicketDesk(db)
    ticket = desk.create('C-101', 'asked_for_human', 'Please help')
    store = Store(today='2026-12-21', db_path=db)
    assert store.issue_refund('QB-1001', 'F-102', 'damaged')['ok']
    desk.close()
    reopened = TicketDesk(db)
    try:
        assert reopened.get(ticket['ticket_id'])['summary'] == 'Please help'
        assert not Store(today='2026-12-21', db_path=db).check_refund('QB-1001', 'F-102', 'damaged')['eligible']
    finally:
        reopened.close()


def test_T3_status_and_T7_reuse():
    desk = TicketDesk()
    try:
        first = desk.create('C-101', 'asked_for_human', 'Help', order_id='QB-1001')
        again = desk.create('C-101', 'not_found', 'More help', order_id='QB-1001')
        assert again['existing'] and again['ticket_id'] == first['ticket_id']
        ticket_id = first['ticket_id']
        assert desk.set_status(ticket_id, 'in_progress')['ok']
        assert desk.reply(ticket_id, 'We are helping')['ok']
        assert desk.get(ticket_id)['status'] == 'waiting_on_customer'
        assert desk.set_status(ticket_id, 'resolved')['ok']
        assert desk.set_status(ticket_id, 'closed')['ok']
        assert not desk.set_status(ticket_id, 'open')['ok']
    finally:
        desk.close()


def test_T8_review_approval_rechecks_refund(tmp_path):
    db = tmp_path / 'desk.db'
    desk = TicketDesk(db)
    store = Store(today='2026-12-21', db_path=db)
    try:
        ticket = desk.create('C-103', 'refund_review', 'Kettle refund', order_id='QB-1003',
                             refund={'sku': 'E-401', 'amount': 6500, 'refund_reason': 'damaged'})
        assert store.issue_refund('QB-1003', 'E-401', 'damaged')['ok']
        assert not approve_refund_ticket(desk, store, ticket['ticket_id'])['ok']
        assert reject_refund_ticket(desk, ticket['ticket_id'], 'Already refunded')['ok']
    finally:
        desk.close()


def test_T2_summary_limit_and_T10_customer_view():
    desk = TicketDesk()
    try:
        assert not desk.create('C-101', 'not_found', 'x' * 201)['ok']
        assert desk.create('C-101', 'not_found', 'x' * 200)['ok']
        row = desk.for_customer('C-101')[0]
        assert set(row) == {'ticket_id', 'status', 'summary', 'order_id', 'staff_reply'}
    finally:
        desk.close()


def test_T11_staff_cli_lists_and_replies(tmp_path, monkeypatch, capsys):
    from copilot.cli import staff_main

    path = tmp_path / 'desk.db'
    monkeypatch.setenv('DB_PATH', str(path))
    desk = TicketDesk(path)
    ticket_id = desk.create('C-101', 'asked_for_human', 'Help')['ticket_id']
    desk.close()
    staff_main(['reply', ticket_id, 'We are helping'])
    capsys.readouterr()
    staff_main(['ticket', ticket_id])
    assert 'waiting_on_customer' in capsys.readouterr().out


def test_T9_ticket_confirmation():
    message = ticket_message({'ticket_id': 'T-0001', 'status': 'open'})
    assert 'T-0001' in message and 'open' in message and '24 hours' in message


def test_T12_refund_review_events_and_approval(tmp_path):
    import json

    db, log = tmp_path / 'desk.db', tmp_path / 'events.jsonl'
    desk = TicketDesk(db, log_path=log)
    store = Store(today='2026-12-21', db_path=db)
    try:
        ticket = desk.create('C-103', 'refund_review', 'Kettle refund', order_id='QB-1003',
                             refund={'sku': 'E-401', 'amount': 6500, 'refund_reason': 'damaged'})
        result = approve_refund_ticket(desk, store, ticket['ticket_id'])
        assert result['ok'] and result['amount'] == 6500
        assert desk.get(ticket['ticket_id'])['status'] == 'resolved'
        events = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]
        assert [e['event'] for e in events] == ['ticket_created', 'refund_ticket', 'refund_paid', 'ticket_updated']
        assert not approve_refund_ticket(desk, store, ticket['ticket_id'])['ok']
    finally:
        desk.close()


def test_T11_open_tickets_priority_and_rejection(tmp_path):
    desk = TicketDesk(tmp_path / 'desk.db', log_path=tmp_path / 'events.jsonl')
    try:
        normal = desk.create('C-101', 'not_found', 'Help')
        high = desk.create('C-103', 'refund_review', 'Review', order_id='QB-1003',
                           refund={'sku': 'E-401', 'amount': 6500, 'refund_reason': 'damaged'})
        assert [t['ticket_id'] for t in desk.open_tickets()] == [high['ticket_id'], normal['ticket_id']]
        assert reject_refund_ticket(desk, high['ticket_id'], 'Not approved')['ok']
        assert desk.get(high['ticket_id'])['staff_reply'] == 'Not approved'
        assert [t['ticket_id'] for t in desk.open_tickets()] == [normal['ticket_id']]
    finally:
        desk.close()


def test_X3_store_ticket_and_refund_reopen(tmp_path):
    db = tmp_path / 'store.db'
    first = Store(today='2026-12-21', db_path=db)
    assert first.create_ticket('Delivery update', 'order_status', 'normal', 'QB-1001')['ok']
    assert first.issue_refund('QB-1001', 'F-102', 'damaged')['ok']
    second = Store(today='2026-12-21', db_path=db)
    assert second.list_tickets()[0]['summary'] == 'Delivery update'
    assert len(second.list_refunds()) == 1
    assert not second.issue_refund('QB-1001', 'F-102', 'damaged')['ok']
