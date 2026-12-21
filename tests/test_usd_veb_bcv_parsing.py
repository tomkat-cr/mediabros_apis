"""
BCV rate parsing, without network access.

bcv.org.ve publishes rates >= 1000 with "." as the thousands separator
(e.g. "1.011,44722928"). Older bcv-exchange-rates versions crashed on it.
"""

from unittest.mock import Mock, patch

from chalicelib.api_currency_exchange import usdveb


def _bcv_html(dolar, euro):
    def section(currency_id, value, symbol):
        return (f'<div id="{currency_id}"><div><div>'
                f'<strong> {value} </strong><span> {symbol}</span>'
                '</div></div></div>')
    return (
        '<html><body>'
        + section("dolar", dolar, "USD")
        + section("euro", euro, "EUR")
        + section("yuan", "141,35066020", "CNY")
        + section("lira", "18,42665535", "TRY")
        + section("rublo", "11,39307807", "RUB")
        + '<span class="date-display-single">'
        + 'Lunes, 21 Diciembre  2026</span>'
        + '</body></html>'
    )


def _mock_bcv_get(html):
    response = Mock()
    response.text = html
    return patch("bcv_exchange_rates.bcv.requests.get",
                 return_value=response)


def test_usdveb_with_thousands_separator():
    with _mock_bcv_get(_bcv_html("1.011,44722928", "1.180,50000000")):
        message = usdveb(False)
    assert message == (
        "BCV official exchange rate: 1011.45 Bs/USD.\n"
        "Effective Date: Lunes, 21 Diciembre  2026"
    )


def test_usdveb_below_one_thousand():
    with _mock_bcv_get(_bcv_html("947,40280000", "1.011,44722928")):
        message = usdveb(False)
    assert message.startswith("BCV official exchange rate: 947.40 Bs/USD.")


def test_usdveb_debug_keeps_exact_digits():
    with _mock_bcv_get(_bcv_html("947,40280000", "1.011,44722928")):
        message = usdveb(True)
    assert "'value': '947.40280000'" in message
    assert "'value': '1011.44722928'" in message
