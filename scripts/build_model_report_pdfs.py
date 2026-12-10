"""Build report PDFs; publish only the exact files reviewed after building."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'output'
BUILD_RECORD = OUTPUT / 'reports/model-report-build.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_files(directory):
    return [{'file': path.relative_to(directory).as_posix(), 'sha256': digest(path)}
            for path in sorted(directory.rglob('*'))
            if path.is_file() and path.suffix in {'.tex', '.png', '.csv', '.json', '.ttf', '.txt', '.md'}
            and path != directory / 'evidence/provenance.json']


def page_count(path):
    info = subprocess.check_output(['pdfinfo', str(path)], text=True)
    return int(next(line.split(':', 1)[1].strip() for line in info.splitlines() if line.startswith('Pages:')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reports', nargs='+', choices=('text', 'image', 'tabular'),
                        default=['text', 'image'], help='Reports to build or publish; use the same list in both steps.')
    parser.add_argument('--publish-reviewed', action='store_true',
                        help='Publish previously built PDFs after inspecting every rendered page; does not rebuild.')
    args = parser.parse_args()
    (OUTPUT / 'pdf').mkdir(parents=True, exist_ok=True)
    BUILD_RECORD.parent.mkdir(parents=True, exist_ok=True)
    if not args.publish_reviewed:
        records = {}
        for kind in args.reports:
            directory = ROOT / 'report' / kind
            sources = source_files(directory)
            with tempfile.TemporaryDirectory(prefix=f'co5177-{kind}-pdf-') as temporary:
                result = subprocess.run(['tectonic', '--keep-logs', '--outdir', temporary, 'main.tex'],
                                        cwd=directory, capture_output=True, text=True)
                log = OUTPUT / 'reports' / f'{kind}-build-log.txt'
                log.write_text(result.stdout + result.stderr)
                print(result.stdout + result.stderr, flush=True)
                result.check_returncode()
                assert sources == source_files(directory), 'Source changed during compilation'
                destination = OUTPUT / 'pdf' / f'SlightSeek-{kind.title()}-report.pdf'
                shutil.copy2(Path(temporary) / 'main.pdf', destination)
            provenance = json.loads((directory / 'evidence/provenance.json').read_text())
            records[kind] = {'run_id': provenance['run_id'], 'source_files': sources,
                             'sha256': digest(destination), 'pages': page_count(destination)}
        BUILD_RECORD.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
        print('Built PDFs. Render and inspect all pages, then use --publish-reviewed.')
        return

    records = json.loads(BUILD_RECORD.read_text())
    assert set(records) == set(args.reports), 'Use the same --reports list as the reviewed build'
    # Validate every selected project before replacing any website PDF.
    for kind, record in records.items():
        directory = ROOT / 'report' / kind
        provenance = json.loads((directory / 'evidence/provenance.json').read_text())
        candidate = OUTPUT / 'pdf' / f'SlightSeek-{kind.title()}-report.pdf'
        assert record['run_id'] == provenance['run_id']
        assert record['source_files'] == source_files(directory), 'Rebuild and review after editing sources'
        assert record['sha256'] == digest(candidate), 'Built PDF changed after review'
    for kind, record in records.items():
        directory = ROOT / 'report' / kind
        name = f'SlightSeek-{kind.title()}-report.pdf'
        destination = ROOT / 'pages/reports' / name
        shutil.copy2(OUTPUT / 'pdf' / name, destination)
        provenance_path = directory / 'evidence/provenance.json'
        provenance = json.loads(provenance_path.read_text())
        provenance['pdf'] = {**record, 'file': destination.relative_to(ROOT).as_posix(),
                             'reviewed_utc': datetime.now(timezone.utc).isoformat()}
        provenance_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + '\n')
        archive_path = OUTPUT / 'reports' / f'SlightSeek-{kind.title()}-overleaf.zip'
        files = source_files(directory) + [{'file': 'evidence/provenance.json'}]
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as archive:
            for item in files:
                archive.write(directory / item['file'], item['file'])
        print(f'Published reviewed {kind}: {record["pages"]} pages; {archive_path.name}')


if __name__ == '__main__':
    main()
