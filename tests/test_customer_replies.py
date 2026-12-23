"""Offline tests for customer help reply formatting."""

from copilot.customer_replies import answer_help_question, chat_response, visible_text
from tests.fakes import FakeChatModel


class HelpResults:
    def __init__(self, result):
        self.result = result

    def search(self, question):
        return self.result


def test_A5_payment_answer_includes_source():
    search = HelpResults({'found': True, 'results': [
        {'source': 'Payment methods › Cards', 'text': 'Riders accept cards.'}
    ]})
    reply = answer_help_question('Can I pay with card?', search, FakeChatModel(['Yes, riders accept cards.']))
    assert reply == {'reply': 'Yes, riders accept cards.', 'sources': ['Payment methods › Cards'], 'ticket': None}


def test_A5c_no_result_offers_ticket():
    search = HelpResults({'found': False, 'results': [], 'error': None})
    reply = answer_help_question('A question', search, FakeChatModel([]))
    assert 'ticket' in reply['reply']
    assert reply['sources'] == [] and reply['ticket'] is None


def test_A11_unavailable_help_offers_ticket():
    search = HelpResults({'found': False, 'results': [], 'error': 'Unavailable'})
    reply = answer_help_question('What is the refund policy?', search, FakeChatModel([]))
    assert 'Sorry' in reply['reply'] and 'ticket' in reply['reply']


def test_A9_response_and_text_blocks():
    assert visible_text([{'text': 'Hello'}, {'content': ' there'}]) == 'Hello there'
    assert chat_response('Hello', ticket={'ticket_id': 'T-0001', 'status': 'open'})['ticket']['status'] == 'open'


def test_A5d_roman_urdu_question_requests_roman_urdu_answer():
    search = HelpResults({'found': True, 'results': [
        {'source': 'Refund policy › Refund timing', 'text': 'Refunds take 3 to 5 working days.'}
    ]})
    model = FakeChatModel(['Refund 3 se 5 working days mein milta hai.'])
    reply = answer_help_question('Refund kitne din mein milta hai?', search, model)

    assert reply['reply'] == 'Refund 3 se 5 working days mein milta hai.'
    assert reply['sources'] == ['Refund policy › Refund timing']
    assert 'Roman Urdu' in model.received_messages[0][0].content
    assert 'Refund kitne din mein milta hai?' in model.received_messages[0][1].content
