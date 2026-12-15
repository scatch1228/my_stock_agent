from stockagent.brokers.kiwoom.parse import to_float, to_int


def test_signed_strings():
    assert to_int("+70000") == 70000
    assert to_int("-1200") == -1200
    assert to_int("-70000", absolute=True) == 70000
    assert to_float("-1.25") == -1.25
    assert to_float("+0.50") == 0.5


def test_commas_and_blanks():
    assert to_int("1,234,567") == 1234567
    assert to_int("") is None
    assert to_int(None) is None
    assert to_float("N/A") is None
