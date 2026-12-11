"""Public presentation only; original DESE records and calculations stay intact."""
import re
from display_names import display_names

NETWORK_ORDER = ('048914', '115911', '048922', '048905', '048925', '115926')
OFFICE = 'Office of School and Community Partnerships'


def school_order(record):
    lea = record.get('DESE LEA', record.get('lea', record.get('school_id')))
    return NETWORK_ORDER.index(lea) if lea in NETWORK_ORDER else len(NETWORK_ORDER)


def grade_display(value):
    if isinstance(value, list):
        return [grade_display(v) for v in value]
    return re.sub(r'(?<![A-Za-z0-9])0+(\d+)', lambda m: str(int(m[0])), str(value)).replace('-', '–')


def public_display(value):
    if isinstance(value, list):
        rows = [public_display(v) for v in value]
        if rows and all(isinstance(v, dict) and any(k in v for k in ('DESE LEA', 'lea', 'school_id')) for v in rows):
            rows.sort(key=school_order)  # stable: retain grade/year order within each network
        return rows
    if isinstance(value, dict):
        result = {k: grade_display(v) if k.lower() == 'grades' and (isinstance(v,str) or isinstance(v,list) and all(isinstance(x,str) for x in v)) else public_display(v) for k, v in value.items()}
        if all(k in result for k in ('street', 'city', 'zip')):
            zipcode = str(result['zip']).strip()
            if re.fullmatch(r'\d{9}', zipcode):
                zipcode = zipcode[:5] + '-' + zipcode[5:]
            if not re.fullmatch(r'\d{5}(?:-\d{4})?', zipcode):
                raise ValueError('Unverified ZIP format in public directory')
            result['display_address'] = f"{result['street']}, {result['city']}, MO {zipcode}"
        return result
    return display_names(value)
