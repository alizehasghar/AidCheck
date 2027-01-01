from payment_checks import identify


def test_iban():
    assert identify("PK36 SCBL 0000 0011 2345 6702")[2]
    assert not identify("PK37SCBL0000001123456702")[2]


def test_wallet():
    assert identify("+92 300-1234567") == ("wallet", "03001234567", True)


def test_btc():
    assert identify("1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN2")[2]
    assert not identify("1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN3")[2]