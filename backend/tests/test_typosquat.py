import pytest

from checks.typosquat import typosquat_check


@pytest.mark.parametrize("host", [
    "edh1.org", "edhi.com", "edhi-donation.com", "edhiflood.pk",
    "edhi.org.donate-now.com", "a1khidmat.org", "alkhidmatrelief.com",
])
def test_fake_domains_flagged(host):
    assert typosquat_check(host)["points"] == 20


@pytest.mark.parametrize("host", ["edhi.org", "www.alkhidmat.org", "example.com", "google.com"])
def test_real_domains_not_flagged(host):
    assert typosquat_check(host)["points"] == 0
