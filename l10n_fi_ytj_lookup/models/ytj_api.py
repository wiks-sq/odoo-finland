"""Client for the open YTJ API of the Finnish Patent and Registration Office (PRH).

No key and no cost. The licence asks users of the data to name the source, which the views do.
"""
import logging
import re

import requests

_logger = logging.getLogger(__name__)

API_URL = 'https://avoindata.prh.fi/opendata-ytj-api/v3/companies'
WEIGHTS = (7, 9, 10, 5, 8, 4, 2)
LANGUAGE_CODES = {'fi': '1', 'sv': '2', 'en': '3'}
SITUATIONS = {'KONK': 'bankrupt', 'SELTILA': 'liquidation', 'SANE': 'reorganisation'}
# Register numbers and entry types used by the API
PREPAYMENT, VAT = '5', '6'
VAT_TYPES = {'80', '82', '83', '84'}


class YtjError(Exception):
    """The register could not be reached or gave an answer we cannot read."""


def parse_business_id(text):
    """Return a valid business ID as '1234567-8', or None. Accepts '1234567-8', '12345678' and 'FI12345678'."""
    match = re.fullmatch(r'(?:FI)?(\d{6,7})-?(\d)', re.sub(r'\s', '', text or '').upper())
    if not match:
        return None
    number, check = match[1].zfill(7), int(match[2])
    remainder = sum(int(digit) * weight for digit, weight in zip(number, WEIGHTS)) % 11
    if remainder == 1 or check != (11 - remainder if remainder else 0):
        return None
    return f'{number}-{check}'


def _text(values, key, language):
    """Pick the value in the wanted language, else Finnish, else the first one."""
    by_language = {value.get('languageCode'): value.get(key) for value in values or []}
    return by_language.get(LANGUAGE_CODES.get(language)) or by_language.get('1') or next(iter(by_language.values()), '') or ''


def _tidy(text):
    """Old register entries are in capitals: 'RANTATIE 12' becomes 'Rantatie 12'."""
    return text.title() if text.isupper() else text


def _address(address, language):
    if address.get('freeAddressLine'):
        street = ' '.join(address['freeAddressLine'].split())
    elif address.get('postOfficeBox'):
        street = f"PL {address['postOfficeBox']}"
    else:
        flat = f"{address.get('apartmentNumber') or ''}{address.get('apartmentIdSuffix') or ''}"
        street = ' '.join(filter(None, (_tidy(address.get('street') or ''), address.get('buildingNumber'), address.get('entrance'), flat)))
    city = _text(address.get('postOffices'), 'city', language)
    return {
        'street': street,
        'street2': f"c/o {address['co']}" if address.get('co') else '',
        'zip': address.get('postCode') or '',
        'city': _tidy(city),
    }


def parse_company(company, language='fi'):
    business_id = company['businessId']['value']
    names = [name for name in company.get('names') or [] if name.get('type') == '1' and not name.get('endDate')]
    if not names:
        names = [name for name in company.get('names') or [] if name.get('type') == '1'] or company.get('names') or [{}]
    addresses = {address.get('type'): address for address in company.get('addresses') or []}
    entries = [entry for entry in company.get('registeredEntries') or [] if not entry.get('endDate')]
    website = ((company.get('website') or {}).get('url') or '').strip()
    situations = {SITUATIONS.get(item.get('type')) for item in company.get('companySituations') or [] if not item.get('endDate')}
    if company.get('endDate') or company.get('tradeRegisterStatus') == '4':
        state = 'ceased'
    else:
        state = next((name for name in ('bankrupt', 'liquidation', 'reorganisation') if name in situations), 'active')
    return {
        'business_id': business_id,
        'name': names[0].get('name') or '',
        'vat_registered': any(entry.get('register') == VAT and entry.get('type') in VAT_TYPES for entry in entries),
        'prepayment_registered': any(entry.get('register') == PREPAYMENT and entry.get('type') == '55' for entry in entries),
        'state': state,
        'website': website if not website or '://' in website else f'https://{website}',
        'industry': _text((company.get('mainBusinessLine') or {}).get('descriptions'), 'description', language),
        **_address(addresses.get(1) or addresses.get(2) or {}, language),
    }


def search(text, language='fi', timeout=8):
    """Search by business ID or by name. Returns (companies, total number of matches)."""
    text = (text or '').strip()
    business_id = parse_business_id(text)
    params = {'businessId': business_id} if business_id else {'name': text}
    try:
        response = requests.get(API_URL, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return [parse_company(company, language) for company in data['companies']], data['totalResults']
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as error:
        _logger.warning("YTJ search failed: %s", error)
        raise YtjError(str(error)) from error
