"""Stage, inspect and explicitly approve rolling enrollment submissions."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enrollment_updates import BASE, REGISTRY, YEAR, digest, extract, file_hash, reviewed_records, semantic_key, latest_records


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, suffix='.tmp', delete=False, encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        temp = Path(stream.name)
    temp.replace(path)


def stage(source, school_id, registry=REGISTRY):
    source = Path(source).resolve(); registry = Path(registry)
    row = extract(source, school_id)
    schools = json.loads((Path(__file__).resolve().parents[1]/'summary.json').read_text(encoding='utf-8'))['schools']
    if row['school_id'] not in {s['DESE LEA'] for s in schools}:
        raise ValueError('Unknown sponsored-school identifier')
    entries = reviewed_records(registry) if registry.exists() else []
    if any(e['extraction']['source_sha256'] == row['source_sha256'] or semantic_key(e['extraction']) == semantic_key(row) for e in entries):
        raise ValueError('Duplicate of an existing submission; nothing added')
    relative = Path('originals') / row['source_sha256'] / source.name
    target = registry.parent / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and file_hash(target) != row['source_sha256']:
        raise ValueError('Immutable source location already contains different bytes')
    if not target.exists():
        shutil.copy2(source, target)
    draft = registry.parent / 'staging' / (row['source_sha256'] + '.json')
    if draft.exists():
        raise ValueError('This source is already staged; review its existing draft')
    write_json(draft, {'id': row['school_id'] + '-' + row['reporting_period'] + '-' + row['source_sha256'][:12],
                       'source_path': relative.as_posix(), 'extraction': row,
                       'review': {'status': 'needs_review', 'reviewer_role': None,
                                  'reviewed_on': None, 'extraction_sha256': digest(row)}})
    return draft


def approve(draft, reviewer_role, reviewed_on, supersedes=None, registry=REGISTRY):
    draft = Path(draft); registry = Path(registry)
    entry = json.loads(draft.read_text(encoding='utf-8'))
    row = entry['extraction']
    source = (registry.parent / entry['source_path']).resolve()
    if not source.is_relative_to(registry.parent.resolve()):
        raise ValueError('Invalid staged source path')
    if extract(source, row['school_id']) != row or digest(row) != entry['review']['extraction_sha256']:
        raise ValueError('Draft changed after extraction; re-stage and inspect the source')
    entries = reviewed_records(registry) if registry.exists() else []
    if any(e['extraction']['source_sha256'] == row['source_sha256'] or semantic_key(e['extraction']) == semantic_key(row) for e in entries):
        raise ValueError('Duplicate submission')
    if any(e['id'] == entry['id'] for e in entries):
        raise ValueError('Duplicate submission identifier')
    from datetime import date
    date.fromisoformat(reviewed_on)
    if not reviewer_role.strip():
        raise ValueError('Reviewer role is required')
    same_period = [e for e in entries if e['extraction']['school_id'] == row['school_id'] and e['extraction']['reporting_period'] == row['reporting_period']]
    if same_period and not supersedes:
        raise ValueError('Changed same-period counts require --supersedes; older records are retained')
    entry['review'] = {'status': 'approved', 'reviewer_role': reviewer_role,
                       'reviewed_on': reviewed_on, 'extraction_sha256': digest(row)}
    if supersedes:
        entry['supersedes'] = supersedes
    latest_records(entries + [entry])
    write_json(registry, {'schema_version': 1, 'academic_year': YEAR, 'submissions': entries + [entry]})
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    s = commands.add_parser('stage', help='Extract and stage a local copy; does not publish')
    s.add_argument('source'); s.add_argument('--school', required=True)
    a = commands.add_parser('approve', help='Append an explicitly reviewed extraction')
    a.add_argument('draft'); a.add_argument('--reviewer-role', required=True)
    a.add_argument('--reviewed-on', required=True); a.add_argument('--supersedes')
    commands.add_parser('verify', help='Re-extract every approved original and check its review digest')
    args = parser.parse_args()
    if args.command == 'stage':
        print('Review draft:', stage(args.source, args.school))
    elif args.command == 'approve':
        entry = approve(args.draft, args.reviewer_role, args.reviewed_on, args.supersedes)
        print('Approved submission:', entry['id'])
    else:
        rows = reviewed_records(); latest = latest_records(rows)
        print(f'Checked {len(rows)} reviewed submissions; {len(latest)} schools; latest K-12 total {sum(e["extraction"]["k12"] for e in latest.values()):,}')


if __name__ == '__main__':
    main()
