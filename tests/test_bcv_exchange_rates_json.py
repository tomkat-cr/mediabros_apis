"""
/bcv_exchange_rates endpoint: the raw BCV rates as JSON, without network.

Machine clients need the exact digits published by the BCV, which the
plain-text /usdveb endpoint rounds to 2 decimals.
"""

from unittest.mock import Mock, patch

import pytest


def _section(currency_id, value, symbol):
    return (f'<div id="{currency_id}"><div><div>'
            f'<strong> {value} </strong><span> {symbol}</span>'
            '</div></div></div>')


def _bcv_html(dolar="947,40280000", euro="1.011,44722928"):
    return (
        '<html><body>'
        + _section("dolar", dolar, "USD")
        + _section("euro", euro, "EUR")
        + _section("yuan", "141,35066020", "CNY")
        + _section("lira", "18,42665535", "TRY")
        + _section("rublo", "11,39307807", "RUB")
        + '<span class="date-display-single">'
        + 'Lunes, 21 Diciembre  2026</span>'
        + '</body></html>'
    )


@pytest.fixture(autouse=True)
def _no_remote_bcv_url(monkeypatch):
    monkeypatch.delenv("VEB_EXCHANGE_URL", raising=False)


def _mock_bcv_get(html=None, side_effect=None):
    response = Mock()
    response.text = html
    return patch("bcv_exchange_rates.bcv.requests.get",
                 return_value=response, side_effect=side_effect)


def test_bcv_exchange_rates_returns_exact_json(client):
    with _mock_bcv_get(_bcv_html()):
        response = client.get('/bcv_exchange_rates')
    assert response.status_code == 200
    assert 'application/json' in response.headers['content-type']
    body = response.json_body
    assert body['error'] is False
    assert body['data']['dolar'] == {
        'symbol': 'USD', 'value': '947.40280000',
        'error': False, 'error_message': None,
    }
    assert body['data']['euro']['value'] == '1011.44722928'
    assert body['data']['effective_date_ymd'] == '2026-12-21'
    assert 'run_timestamp' in body['data']


def test_bcv_exchange_rates_unparseable_dolar_is_502(client):
    with _mock_bcv_get(_bcv_html(dolar="1.011.44722928")):
        response = client.get('/bcv_exchange_rates')
    assert response.status_code == 502
    body = response.json_body
    assert body['error'] is True
    assert body['data']['dolar']['error'] is True
    assert body['data']['dolar']['value'] is None


def test_bcv_exchange_rates_upstream_down_is_502(client):
    with _mock_bcv_get(side_effect=Exception("connection refused")):
        response = client.get('/bcv_exchange_rates')
    assert response.status_code == 502
    body = response.json_body
    assert body['error'] is True
    assert 'Traceback' not in response.text


def test_bcv_exchange_rates_unexpected_exception_hides_details(client):
    with patch("app.veb_bcv_api", side_effect=RuntimeError("boom /var/task")):
        response = client.get('/bcv_exchange_rates')
    assert response.status_code == 502
    assert response.json_body == {
        'error': True,
        'error_message': ['BCV exchange rates are not available'],
        'data': None,
    }
