"""Source-traceable sponsorship requests and staff-reported engagement.

Public output is an explicit allowlist. Original workbook business fields and
worksheet/row provenance stay in the existing local event evidence file.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'data/community_engagement/2026_engagement.csv'
TYPES = {'student_event', 'estimated_event', 'general_attendees', 'program_enrollment', 'planned'}


def scholarship_summary(path=ROOT/'data/scholarships/leadership_summary.json'):
    """Keep supplied commitments/support separate from requests and payments."""
    raw = json.loads(Path(path).read_text(encoding='utf-8'))['records']
    fields = ('id', 'title', 'funding_type', 'amount', 'amount_approximate',
              'beneficiary_count', 'beneficiary_count_approximate', 'beneficiary_type',
              'reporting_period', 'support_status', 'verification_notes', 'disbursed_amount')
    assert len({r['id'] for r in raw}) == len(raw)
    for row in raw:
        assert row['source'] and row['public_source']
        assert isinstance(row['amount'], (int, float)) and row['amount'] > 0
        assert isinstance(row['amount_approximate'], bool)
        assert isinstance(row['beneficiary_count'], int) and row['beneficiary_count'] > 0
        assert isinstance(row['beneficiary_count_approximate'], bool)
        assert row['reporting_period'] and row['support_status'] and row['verification_notes']
        assert row['disbursed_amount'] is None, 'Disbursement evidence requires separate review'
    return [{**{k: row[k] for k in fields}, 'source': row['public_source']} for row in raw]


def engagement(path=SOURCE):
    with Path(path).open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    ids = set()
    for row in rows:
        assert row['id'] not in ids
        ids.add(row['id'])
        for key in ('participants_min', 'participants_max'):
            row[key] = int(row[key]) if row[key] else None
        for key in ('start_date', 'end_date', 'organization', 'location', 'missing_reason'):
            row[key] = row[key] or None
        low, high = row['participants_min'], row['participants_max']
        assert (low is None) == (high is None)
        assert low is None or 0 <= low <= high
        assert row['participation_type'] in TYPES
        assert row['status'] in {'Reported', 'Planned'}
        assert (row['status'] == 'Planned') == (row['participation_type'] == 'planned')
        assert row['count_verification'] == 'Staff reported; not independently verified'
        for key in ('start_date', 'end_date'):
            if row[key]:
                from datetime import date
                date.fromisoformat(row[key])
        assert not row['end_date'] or row['end_date'] >= row['start_date']
    eligible = [r for r in rows if r['participation_type'] == 'student_event' and r['status'] == 'Reported' and r['participants_min'] is not None and r['participants_min'] == r['participants_max']]
    summary = {
        'activities': len(rows),
        'numeric_activities': sum(r['participants_min'] is not None for r in rows),
        'reported_numeric_activities': sum(r['status'] == 'Reported' and r['participants_min'] is not None for r in rows),
        'eligible_activities': len(eligible),
        'participation_instances': sum(r['participants_min'] for r in eligible),
        'planned_activities': sum(r['status'] == 'Planned' for r in rows),
        'ongoing_programs': sum(r['participation_type'] == 'program_enrollment' for r in rows),
        'unique_students': None,
        'categories': dict(Counter(r['category'] for r in rows)),
        'source': 'OSCP staff-reported 2026 activity notes',
    }
    return {'rows': rows, 'summary': summary}


def sponsorships(events):
    rows = []
    for i, event in enumerate(events, 1):
        source = event['record']
        decision = str(source.get('Decision Status') or '').strip()
        normalized = decision.casefold()
        # Neither a request amount nor an approval amount establishes payment.
        status = {'approved': 'Approved', 'funded': 'Funded', 'paid': 'Funded', 'denied': 'Denied', 'rejected': 'Denied', 'requested': 'Requested'}.get(normalized, 'Unknown')
        amount = source.get('Amount Requested')
        approved = source.get('Amount Approved/ Provided')
        assert amount is None or isinstance(amount, (int, float))
        assert approved is None or isinstance(approved, (int, float))
        # Sheet membership is provenance, not a fiscal-year assignment.
        sheet_years = sorted({o['sheet'] for o in event['origins'] if re.fullmatch(r'FY\d{2}', o['sheet'])})
        rows.append({'id': f'S-{i:03}', 'organization': source.get('Organization Name'),
                     'activity': source.get('Event Name'), 'date': source.get('Event Date'),
                     'fiscal_year': source.get('Fiscal Year'), 'worksheet_years': sheet_years,
                     'requested_amount': amount, 'approved_amount': approved,
                     'status': status, 'source_count': len(event['origins']),
                     'source': 'OSCP sponsorship workbook',
                     'source_rows': [{'worksheet': o['sheet'] if re.fullmatch(r'FY\d{2}', o['sheet']) else 'General sheet', 'row': o['row']} for o in event['origins']]})
    return {'rows': rows, 'summary': {
        'unique_entries': len(rows), 'source_rows': sum(r['source_count'] for r in rows),
        'duplicate_rows': sum(r['source_count'] - 1 for r in rows),
        'requests_with_amount': sum(r['requested_amount'] is not None for r in rows),
        'requested_amount': sum(r['requested_amount'] for r in rows if r['requested_amount'] is not None),
        'approved_entries': sum(r['status'] == 'Approved' for r in rows) or None,
        'approved_amount': sum(r['approved_amount'] for r in rows if r['approved_amount'] is not None) if any(r['approved_amount'] is not None for r in rows) else None,
        'organizations': len({r['organization'] for r in rows if r['organization']}),
        'dated_entries': sum(r['date'] is not None for r in rows),
        'fiscal_year_entries': sum(r['fiscal_year'] is not None for r in rows),
    }}


def package_support(events, root=ROOT):
    packet = {'sponsorships': sponsorships(events), 'engagement': engagement(),
              'scholarships': scholarship_summary()}
    evidence_dir = Path(root)/'docs/internal'
    evidence_dir.mkdir(parents=True,exist_ok=True)
    (evidence_dir/'community-support-evidence.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8')
    from public_package import PRIVATE, public_evidence_free
    packet = public_evidence_free(packet)
    interpretation = {
        'tuition-scholarships': 'Committed tuition support; confirmed payments are not available.',
        'iscore-support': 'Annual program costs; a specific fiscal year and confirmed payments are not available.',
        'community-sponsorship-summary': 'Approximate annual support; individual request records are separate and have not been reconciled to this estimate.'}
    for row in packet['engagement']['rows']:
        if isinstance(row.get('notes'), str):
            row['notes'] = row['notes'].rstrip('.')
        if row.get('id') == 'E-011':
            row['notes'] = 'Students in the program as of September; April event attendance is not confirmed; date is the note reference date.'
        if row.get('id') == 'E-021':
            row['notes'] = 'Expected students; three SLU student facilitators are excluded. Attendance is unconfirmed.'
        for key, value in row.items():
            if isinstance(value, str) and 'Specific location not provided' in value:
                row[key] = value.replace('Specific location not provided', 'specific location not provided')
    for row in packet['sponsorships']['rows']:
        row['source'] = 'OSCP sponsorship records'
    for row in packet['scholarships']:
        row['title'] = {'tuition-scholarships': 'SLU SOE Tuition Scholarships', 'iscore-support': 'Outreach Program Scholarships'}.get(row['id'], row['title'])
        row['funding_type'] = row['title']
        if row['id'] == 'iscore-support':
            row['support_status'] = 'iSCORE: reported student support and annual program costs'
        row['interpretation'] = interpretation[row['id']]
        row['source'] = 'OSCP program summary'
    encoded = json.dumps(packet, ensure_ascii=False, separators=(',', ':'))
    assert not PRIVATE.search(encoded), 'Private text in support packet'
    for base in (Path(root), Path(root)/'dist'):
        (base/'support-data.json').write_text(encoded, encoding='utf-8')
    return packet
