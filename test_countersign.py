import pytest

from countersign import Counter, MockTranslator, OrderState


def test_full_counter_flow():
    counter = Counter(MockTranslator())
    card = counter.new_order_from_clip(b"clip")
    assert card.state is OrderState.DRAFT and card.number == 1
    card.correct("One coffee, with sugar, please.")
    assert card.corrections == ["One coffee, no sugar, please."]
    card.confirm()
    card.mark_ready()
    assert card.to_dict()["alert"] is True
    card.complete()
    assert counter.board()["orders"] == []


def test_illegal_transitions_blocked():
    card = Counter(MockTranslator()).new_order_from_clip(b"clip")
    with pytest.raises(ValueError):
        card.mark_ready()  # not confirmed yet
    card.confirm()
    with pytest.raises(ValueError):
        card.correct("too late")


def test_staff_reply_and_board():
    counter = Counter(MockTranslator())
    reply = counter.staff_reply("ready")
    assert reply["pictogram"] == "✅"
    assert counter.board()["last_staff_message"]["id"] == "ready"
    with pytest.raises(ValueError):
        counter.staff_reply("nope")
