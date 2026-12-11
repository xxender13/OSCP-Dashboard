"""Reviewed, append-only enrollment submissions. Never replaces DESE baselines."""
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'data/enrollment_submissions/2026-27'
REGISTRY = BASE / 'reviewed.json'
YEAR = '2026-27'
VERSION = 1
CATEGORIES = ['Asian', 'Black or African American', 'American Indian or Alaska Native',
              'Pacific Islander', 'White', 'Hispanic/Latino', 'Two or More Race Categories', 'Unspecified']


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(',', ':')).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def norm(value):
    return re.sub(r'\s+', '', str(value or '')).upper()


def integer(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or int(value) != value:
        raise ValueError(f'Expected a published nonnegative integer, got {value!r}')
    return int(value)


def grade_key(value):
    value = norm(value)
    if value.startswith('PK'):
        return value
    if value == 'K':
        return value
    if value.isdigit() and 1 <= int(value) <= 12:
        return str(int(value))
    return None


def read_genesis(path, school_id):
    import openpyxl
    with Path(path).open('rb') as stream:
        book = openpyxl.load_workbook(stream, data_only=True, read_only=True)
        try:
            sheet = book['District']
            identity = str(sheet['B6'].value)
            match = re.search(r'Year:\s*(\d{4})-(\d{4})\s+District:\s*(\d{3})-(\d{3})', identity)
            if not match or match[3] + match[4] != school_id:
                raise ValueError('Printed Excel school identifier does not match the supplied school')
            year = f'{match[1]}-{match[2][-2:]}'
            if not any('September Membership' in str(c.value) for row in sheet for c in row):
                raise ValueError('Unsupported membership report type')
            if norm(sheet['G10'].value) != 'FULLTIME' or norm(sheet['Q10'].value) != 'TOTAL':
                raise ValueError('Membership columns changed; review the source adapter')
            rows = []
            printed_total = None
            district_total_cell = None
            for row in sheet:
                label = row[3].value
                if norm(label) == 'TOTALS':
                    printed_total = integer(row[6].value)
                    district_total_cell = row[6].coordinate
                    if integer(row[16].value) != printed_total:
                        raise ValueError('Full-time and total membership differ; source definition needs review')
                grade = grade_key(label)
                if grade:
                    full = integer(row[6].value)
                    if integer(row[16].value) != full:
                        raise ValueError('Part-time/other membership cannot be silently treated as full-time enrollment')
                    rows.append({'grade': grade, 'count': full, 'demographics': None,
                                 'provenance': {'worksheet': sheet.title, 'count_cell': f'G{row[6].row}',
                                                'total_cell': f'Q{row[16].row}'}})
            if len({r['grade'] for r in rows}) != len(rows):
                raise ValueError('Multiple building sections require an explicit aggregation adapter')
            # A second worksheet repeats the same students; cross-check, never add it.
            schools = [s for s in book if s.title.startswith('School ')]
            if len(schools) != 1:
                raise ValueError('Review school-sheet coverage before aggregating this format')
            mirror = {grade_key(row[0].value): integer(row[5].value) for row in schools[0]
                      if grade_key(row[0].value)}
            if mirror != {r['grade']: r['count'] for r in rows}:
                raise ValueError('School and school-wide grade counts disagree')
            weighted = book['Weighted Avg Membership Calc']
            pk_aid = k12_claim = None
            aid_cell = claim_cell = None
            for row in weighted:
                for cell_index, cell in enumerate(row):
                    label = str(cell.value or '')
                    numbers = [c for c in row[cell_index + 1:] if isinstance(c.value, (int, float))]
                    if 'Total PK September Membership Claimed for State Aid' in label:
                        pk_aid = integer(numbers[0].value); aid_cell = numbers[0].coordinate
                    if 'Total K-12 September Membership' in label:
                        k12_claim = integer(numbers[0].value); claim_cell = numbers[0].coordinate
            if pk_aid is None or k12_claim is None or printed_total is None:
                raise ValueError('Required membership control totals not found')
            record = {'school_id': school_id, 'academic_year': year, 'report_kind': 'september_membership',
                      'report_date': None, 'reporting_period': f'{match[1]}-09', 'period_precision': 'month',
                      'definition': 'September membership: full-time grade-level counts. Preschool is separate from K–12; state-aid preschool is a different measure.',
                      'school_mapping': 'Printed DESE identifier', 'grades': rows, 'reported_all_grades': printed_total,
                      'state_aid_preschool': pk_aid, 'reported_k12_control': k12_claim,
                      'controls_provenance': {'worksheet': weighted.title, 'state_aid_pk_cell': aid_cell,
                                              'k12_cell': claim_cell, 'district_total_cell': district_total_cell},
                      'demographic_totals': None}
            return finish(record)
        finally:
            book.close()


def pdf_count(text):
    # The first value is the printed total. M/F counts validate it, not replace it.
    text = str(text or '')
    head = text.split('M')[0].replace(',', '').strip()
    if not re.fullmatch(r'\d+', head):
        raise ValueError(f'Unreadable PDF total: {text!r}')
    total = int(head)
    sex = re.search(r'M\s*(\d+)\s*/\s*F\s*(\d+)', text)
    if not sex or int(sex[1]) + int(sex[2]) != total:
        raise ValueError('PDF printed total disagrees with its published M/F counts')
    return total


def read_powerschool(path, school_id):
    import pymupdf
    with pymupdf.open(path) as document:
        text = '\n'.join(p.get_text() for p in document)
        year = re.search(r'(\d{2})-(\d{2}) Year', text)
        dated = re.search(r'as of\s+(\d{1,2}/\d{1,2}/\d{4})', text)
        if not year or not dated or 'All Active Enrollments' not in text:
            raise ValueError('Unsupported PowerSchool period or enrollment population')
        date_value = datetime.strptime(dated[1], '%m/%d/%Y').date().isoformat()
        academic_year = f'20{year[1]}-{year[2]}'
        rows, totals, headers = [], None, None
        for page_index, page in enumerate(document):
            for table in page.find_tables().tables:
                extracted = table.extract()
                if not extracted or len(extracted[0]) != 10 or norm(extracted[0][0]) != 'GRADELEVEL':
                    continue
                labels = [norm(x) for x in extracted[0]]
                expected = ['TOTALINGRADE', '(A)ASIAN', '(B)BLACKORAFRICANAMERICAN',
                            '(I)AMERICANINDIANORALASKANATIVE', '(P)PACIFICISLANDER', '(W)WHITE',
                            'HISPANIC/LATINO', 'TWOORMORERACECATEGORIES', 'UNSPECIFIED']
                if labels[1:] != expected:
                    raise ValueError('PDF demographic columns changed; review the adapter')
                headers = extracted[0]
                for row_index, row in enumerate(extracted[1:], 1):
                    counts = [pdf_count(x) for x in row[1:]]
                    if sum(counts[1:]) != counts[0]:
                        raise ValueError('PDF demographic categories do not sum to the printed grade total')
                    if norm(row[0]) == 'TOTAL':
                        if totals is not None:
                            raise ValueError('Ambiguous PDF grand total')
                        totals = counts
                    else:
                        grade = grade_key(row[0])
                        if not grade:
                            raise ValueError(f'Unrecognized PDF grade {row[0]!r}')
                        rows.append({'grade': grade, 'count': counts[0],
                                     'demographics': dict(zip(CATEGORIES, counts[1:])),
                                     'provenance': {'page': page_index + 1, 'table_row': row_index,
                                                    'table_bbox': [round(v, 3) for v in table.bbox]}})
        if not totals or not rows:
            raise ValueError('No complete grade table and grand total found')
        for i, category in enumerate(CATEGORIES, 1):
            if sum(r['demographics'][category] for r in rows) != totals[i]:
                raise ValueError('PDF category total does not match the sum across grades')
        record = {'school_id': school_id, 'academic_year': academic_year, 'report_kind': 'powerschool_active',
                  'report_date': date_value, 'reporting_period': date_value, 'period_precision': 'day',
                  'definition': 'PowerSchool All Active Enrollments, Federal Ethnicity and Race view. Preschool is separate from K–12.',
                  'school_mapping': 'Supplied school attribution; this PDF prints no school name or DESE identifier',
                  'grades': rows, 'reported_all_grades': totals[0], 'state_aid_preschool': None,
                  'reported_k12_control': None, 'demographic_totals': dict(zip(CATEGORIES, totals[1:])),
                  'controls_provenance': {'page': 1, 'row': 'Total', 'headers': headers}}
        return finish(record)


def finish(record):
    if record['academic_year'] != YEAR:
        raise ValueError('Source academic year does not match the enrollment collection')
    period = record['reporting_period']
    if not re.fullmatch(r'\d{4}-\d{2}(-\d{2})?', period):
        raise ValueError('Invalid reporting period')
    if record['period_precision'] not in ('month', 'day') or len(period) != (7 if record['period_precision'] == 'month' else 10):
        raise ValueError('Reporting-period precision does not match the source')
    parsed = date.fromisoformat(period if len(period) == 10 else period + '-01')
    if not date(2026, 7, 1) <= parsed <= date(2027, 6, 30):
        raise ValueError('Reporting period outside academic year 2026-27')
    if record['period_precision'] == 'day' and record['report_date'] != period:
        raise ValueError('Reporting date and period disagree')
    if record['period_precision'] == 'month' and record['report_date'] is not None:
        raise ValueError('A monthly report must not invent an exact reporting date')
    grades = record['grades']
    if len({r['grade'] for r in grades}) != len(grades):
        raise ValueError('Duplicate grades')
    for row in grades:
        if grade_key(row['grade']) != row['grade']:
            raise ValueError('Invalid normalized grade')
        integer(row['count'])
        if row['demographics'] is not None:
            if set(row['demographics']) != set(CATEGORIES):
                raise ValueError('Incomplete demographic categories')
            if sum(integer(x) for x in row['demographics'].values()) != row['count']:
                raise ValueError('Grade demographics do not sum to enrollment')
    for key, value in [('k12', sum(r['count'] for r in grades if not r['grade'].startswith('PK'))), ('preschool', sum(r['count'] for r in grades if r['grade'].startswith('PK')))]:
        if key in record and record[key] != value:
            raise ValueError('Stored enrollment disagrees with grade totals')
        record[key] = value
    if record['k12'] + record['preschool'] != record['reported_all_grades']:
        raise ValueError('Grade totals disagree with printed report total')
    if record['reported_k12_control'] is not None and record['k12'] != record['reported_k12_control']:
        raise ValueError('K–12 grades disagree with the separate membership control')
    if record['demographic_totals'] is not None:
        if any(sum(r['demographics'][c] for r in grades) != record['demographic_totals'][c] for c in CATEGORIES):
            raise ValueError('Demographic controls disagree')
    record['parser_version'] = VERSION
    return record


def extract(path, school_id):
    path = Path(path)
    school_id = str(school_id).zfill(6)
    if not re.fullmatch(r'\d{6}', school_id):
        raise ValueError('A six-digit DESE identifier is required')
    if path.suffix.lower() == '.xlsx':
        row = read_genesis(path, school_id)
    elif path.suffix.lower() == '.pdf':
        row = read_powerschool(path, school_id)
    else:
        raise ValueError('Only the reviewed Excel membership and PowerSchool PDF formats are supported')
    row.update(source_file=path.name, source_sha256=file_hash(path))
    return row


def semantic_key(row):
    return digest({k: row[k] for k in ('school_id', 'academic_year', 'report_kind', 'reporting_period',
                                      'period_precision', 'k12', 'preschool', 'state_aid_preschool')} |
                  {'grades': [{k: r[k] for k in ('grade', 'count', 'demographics')} for r in row['grades']]})


def reviewed_records(registry=REGISTRY, verify_sources=True):
    registry = Path(registry)
    manifest = json.loads(registry.read_text(encoding='utf-8'))
    if manifest.get('academic_year', YEAR) != YEAR or manifest.get('schema_version', 1) != 1:
        raise ValueError('Unsupported enrollment registry period or schema')
    result, seen_hash, seen_semantic, seen_ids = [], set(), set(), set()
    for entry in manifest['submissions']:
        row = entry['extraction']
        if entry['review']['status'] != 'approved':
            continue
        if not entry['review']['reviewer_role'] or not entry['review']['reviewed_on']:
            raise ValueError('Explicit review metadata is required')
        date.fromisoformat(entry['review']['reviewed_on'])
        if digest(row) != entry['review']['extraction_sha256']:
            raise ValueError('Extraction changed after review')
        finish(dict(row))
        if row['source_sha256'] in seen_hash or semantic_key(row) in seen_semantic or entry['id'] in seen_ids:
            raise ValueError('Duplicate submission; do not count repeated reports')
        seen_hash.add(row['source_sha256']); seen_semantic.add(semantic_key(row)); seen_ids.add(entry['id'])
        if verify_sources:
            path = (registry.parent / entry['source_path']).resolve()
            if not path.is_relative_to(registry.parent.resolve()):
                raise ValueError('Source path escapes the local collection')
            if file_hash(path) != row['source_sha256']:
                raise ValueError('Original submitted file changed after review')
            actual = extract(path, row['school_id'])
            # Hashed storage folders preserve the original basename.
            if actual != row:
                raise ValueError('Re-extracted source does not match approved snapshot')
        result.append(entry)
    return result


def latest_records(entries):
    superseded = {e['supersedes'] for e in entries if e.get('supersedes')}
    by_id = {e['id']: e for e in entries}
    for e in entries:
        if e.get('supersedes'):
            old = by_id.get(e['supersedes'])
            if not old or old['extraction']['school_id'] != e['extraction']['school_id'] or old['extraction']['reporting_period'] != e['extraction']['reporting_period']:
                raise ValueError('A revision must identify an existing same-school, same-period submission')
    for entry in entries:
        chain, current = set(), entry
        while current.get('supersedes'):
            if current['id'] in chain:
                raise ValueError('Cyclic revision references')
            chain.add(current['id']); current = by_id[current['supersedes']]
    latest = {}
    for e in entries:
        if e['id'] in superseded:
            continue
        row = e['extraction']; school_id = row['school_id']
        current = latest.get(school_id)
        if current:
            prior = current['extraction']
            if row['reporting_period'][:7] == prior['reporting_period'][:7] and (row['period_precision'] != prior['period_precision'] or row['reporting_period'] == prior['reporting_period']):
                raise ValueError('Ambiguous latest submission; explicit same-period revision review required')
        if not current or row['reporting_period'] > current['extraction']['reporting_period']:
            latest[school_id] = e
    return latest


def public_packet(schools, baseline, entries):
    ids = {s['DESE LEA'] for s in schools}
    if any(e['extraction']['school_id'] not in ids for e in entries):
        raise ValueError('Submission does not match one of the six sponsored schools')
    latest = latest_records(entries)
    def published(record):
        return {k:record[k] for k in ('school_id','academic_year','report_date','reporting_period','period_precision','k12','preschool')} | {
            'source':'School-submitted enrollment report',
            'population': 'Active K-12 enrollments' if record['report_kind']=='powerschool_active' else 'Full-time grade-level September membership',
            'grades':[{k:g[k] for k in ('grade','count','demographics')} for g in record['grades']]}
    rows = []
    for school in schools:
        school_id = school['DESE LEA']; entry = latest.get(school_id)
        grades = entry['extraction']['grades'] if entry else []
        k12_grades = [r for r in grades if not r['grade'].startswith('PK')]
        demographics = {c: sum(r['demographics'][c] for r in k12_grades) for c in CATEGORIES} if k12_grades and all(r['demographics'] is not None for r in k12_grades) else None
        rows.append({'school_id': school_id, 'school': school['School'], 'status': 'Submitted' if entry else 'Awaiting updated enrollment',
                     'submission': published(entry['extraction']) if entry else None, 'demographics_k12': demographics})
    return {'academic_year': YEAR, 'baseline': {'academic_year': '2025-26 preliminary', 'k12': baseline},
            'reporting_schools': len(latest), 'total_schools': len(schools),
            'partial_k12': sum(e['extraction']['k12'] for e in latest.values()) if latest else None,
            'schools': rows, 'history': [published(e['extraction']) for e in entries],
            'comparison_available': False,
            'coverage_note': 'Figures cover participating schools only, not all six schools. Reporting dates and enrollment definitions vary.'}


def package_updates(payload, root=ROOT):
    entries = reviewed_records()
    evidence_dir = Path(root)/'docs/internal'
    evidence_dir.mkdir(parents=True,exist_ok=True)
    (evidence_dir/'enrollment-submissions-evidence.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    packet = public_packet(payload['schools'], payload['kpi_metrics']['students']['value'], entries)
    from status_audit import annotate, validate_nulls
    annotate(packet)
    validate_nulls(packet)
    from public_package import PRIVATE
    from public_display import public_display
    packet = public_display(packet)
    encoded = json.dumps(packet, ensure_ascii=False, separators=(',', ':'))
    if PRIVATE.search(encoded):
        raise ValueError('Private text in enrollment packet')
    for base in (Path(root), Path(root)/'dist'):
        (base/'enrollment-updates.json').write_text(encoded, encoding='utf-8')
    return packet
