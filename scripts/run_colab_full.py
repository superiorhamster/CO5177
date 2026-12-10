"""Full Colab execution with real kernel counts and verified chunked collection."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

REMOTE = r'''
import hashlib, json, os, runpy, shutil, subprocess, sys, time, traceback, zipfile
from pathlib import Path
import nbformat
from nbclient import NotebookClient
os.environ['NOTEBOOK_SMOKE'] = '0'
pretrained_archive = Path('/content/co5177-pretrained.zip')
parts = sorted(Path('/content').glob('co5177-pretrained.zip.part-*'))
if parts:
    with pretrained_archive.open('wb') as target:
        for part in parts:
            with part.open('rb') as stream: shutil.copyfileobj(stream, target)
            part.unlink()
pretrained_source = None
if pretrained_archive.is_file():
    pretrained = Path('/content/co5177-phobert')
    with zipfile.ZipFile(pretrained_archive) as archive:
        assert all(Path(item.filename).name == item.filename for item in archive.infolist())
        archive.extractall(pretrained)
    pretrained_source = json.loads((pretrained / 'pretrained_source.json').read_text())
    for item in pretrained_source['files']:
        path = pretrained / item['file']
        if path.is_file():
            with path.open('rb') as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == item['sha256']
    os.environ['PHOBERT_MODEL_PATH'] = str(pretrained)
nb = nbformat.reads(payload, as_version=4)
for cell in nb.cells:
    if cell.cell_type == 'code':
        cell.outputs = []
        cell.execution_count = None
output = Path('/content/full-output.ipynb')
events = Path('/content/full-events.jsonl')
progress = Path('/content/full-progress.json')
def on_cell_start(cell, cell_index, **kwargs):
    if cell.cell_type != 'code': return
    event = {'cell_index': cell_index, 'cell_id': cell.id}
    with events.open('a') as stream: stream.write(json.dumps(event) + '\n')
    progress.write_text(json.dumps({'cell_index': cell_index, 'task': cell.metadata.get('task'), 'status': 'executing'}))
    print('Executing notebook cell', cell_index, cell.metadata.get('task', ''), flush=True)
def on_cell_executed(cell, cell_index, **kwargs):
    nbformat.write(nb, output)
    progress.write_text(json.dumps({'cell_index': cell_index, 'status': 'completed'}))
class LoggedClient(NotebookClient):
    def process_message(self, msg, cell, cell_index):
        if msg.get('msg_type', msg.get('header', {}).get('msg_type')) == 'stream':
            value = msg['content'].get('text', '')
            if value.strip() and '\r' not in value and '%|' not in value:
                print(value.rstrip(), flush=True)
        return super().process_message(msg, cell, cell_index)
client = LoggedClient(nb, timeout=None, kernel_name='python3', allow_errors=False,
                      resources={'metadata': {'path': '/content'}},
                      on_cell_start=on_cell_start, on_cell_executed=on_cell_executed)
gpu = subprocess.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip() if shutil.which('nvidia-smi') else None
state = {'status': 'running', 'kind': kind, 'mode': 'full', 'training_mode': 'full',
         'fresh_kernel': True, 'gpu': gpu, 'pretrained_source': pretrained_source}
try:
    client.execute()
    counts = [cell.execution_count for cell in nb.cells if cell.cell_type == 'code']
    assert counts == list(range(1, len(counts) + 1)), counts
    state.update(status='passed', code_cells=len(counts), execution_counts=counts)
except BaseException as error:
    state.update(status='failed', error=str(error))
    traceback.print_exc()
finally:
    nbformat.write(nb, output)
verification_path = Path('/content/full-verification.json')
files = [(output, output_name), (events, 'events.jsonl'), (verification_path, 'execution_verification.json')]
try:
    if state['status'] == 'passed':
        if kind in {'eda', 'image-eda'}:
            artifact_root = Path('/content/intel_eda_results' if kind == 'image-eda' else '/content/vlsp_eda_results')
            artifact_zip = Path('/content/full-artifacts.zip')
            with zipfile.ZipFile(artifact_zip, 'w', zipfile.ZIP_DEFLATED) as archive:
                for path in artifact_root.rglob('*'):
                    if path.is_file() and path.suffix in {'.csv', '.json', '.png'}:
                        archive.write(path, path.relative_to('/content'))
        else:
            Path('/content/collect_full.py').write_text(collector_source)
            os.environ.update(ARCHIVE_KIND=kind, ARCHIVE_MODE='full')
            runpy.run_path('/content/collect_full.py')
            artifact_zip = Path(f'/content/oxford-{kind}-full.zip')
            files.append((Path(f'/content/oxford-{kind}-selected-checkpoints.zip'), 'selected-checkpoints.zip'))
        files.append((artifact_zip, 'artifacts.zip'))
except BaseException as error:
    state.update(status='failed', collection_error=str(error))
    traceback.print_exc()
verification_path.write_text(json.dumps(state, ensure_ascii=False, indent=2))
transfer = Path('/content/full-transfer');transfer.mkdir(exist_ok=True)
manifest = {'status': state['status'], 'files': []}
for source, destination in files:
    if not source.is_file(): continue
    entry = {'name': destination, 'bytes': source.stat().st_size, 'parts': []}
    with source.open('rb') as stream: entry['sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
    with source.open('rb') as stream:
        index = 0
        while block := stream.read(8 * 1024 * 1024):
            part = transfer / f'{destination}.part-{index:04d}'
            part.write_bytes(block)
            entry['parts'].append({'path': str(part), 'sha256': hashlib.sha256(block).hexdigest(), 'bytes': len(block)})
            index += 1
    manifest['files'].append(entry)
Path('/content/full-ready.json').write_text(json.dumps(manifest, indent=2))
print('Ready for collection:', state['status'], flush=True)
# Retain the live kernel connection until every artifact has reached the host.
while not Path('/content/full-collected').exists(): time.sleep(5)
print('Collection acknowledged; runtime can be released.', flush=True)
'''


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run_full(args):
    args.directory.mkdir(parents=True, exist_ok=True)
    source = args.directory / args.notebook.name
    if args.collect_existing:
        assert source.is_file()
    else:
        source.write_bytes(args.notebook.read_bytes())
    base = ['colab', '--config', str(args.config)]
    state = {'status': 'starting', 'mode': 'full', 'kind': args.kind, 'session': args.session,
             'started_utc': datetime.now(timezone.utc).isoformat(), 'source_sha256': digest(source)}
    created = False
    remote_process = preparation = None

    def command(arguments, **kwargs):
        return subprocess.run(base + arguments, check=True, stdin=subprocess.DEVNULL, **kwargs)

    def download(remote, local):
        for attempt in range(3):
            try:
                command(['download', '-s', args.session, remote, str(local)], timeout=180,
                        stdout=subprocess.DEVNULL)
                return
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if attempt == 2: raise
                time.sleep(2)

    def save_state():
        (args.directory / 'driver.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')

    try:
        if args.collect_existing:
            created = True
            state['recovered_collection'] = True
        else:
            command(['new', '-s', args.session] + ([] if args.kind in {'eda', 'image-eda'} else ['--gpu', 'T4']))
            created = True
            if args.pretrained_directory:
                waiting = args.directory / 'wait_for_pretrained.py'
                waiting.write_text("from pathlib import Path\nimport time\nprint('Waiting for model files.',flush=True)\nwhile not Path('/content/co5177-pretrained-ready').exists(): time.sleep(5)\n")
                with (args.directory / 'preparation.log').open('w') as log:
                    preparation = subprocess.Popen(base + ['exec', '-s', args.session, '--timeout', '0', '-f', str(waiting.resolve())],
                                                   stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
                with tempfile.TemporaryDirectory(prefix='co5177-full-pretrained-') as temporary:
                    bundle = Path(temporary) / 'pretrained.zip'
                    with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_STORED) as archive:
                        for path in args.pretrained_directory.iterdir():
                            if path.is_file() and (args.kind not in {'eda', 'image-eda'} or path.suffix not in {'.bin', '.safetensors'}):
                                archive.write(path, path.name)
                    parts = []
                    with bundle.open('rb') as stream:
                        while block := stream.read(16 * 1024 * 1024):
                            part = Path(temporary) / f'pretrained.part-{len(parts):04d}';part.write_bytes(block);parts.append(part)
                    def upload(part):
                        for attempt in range(3):
                            try:
                                command(['upload', '-s', args.session, str(part), '/content/co5177-pretrained.zip.' + part.name.split('.', 1)[1]], timeout=240)
                                return
                            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                                if attempt == 2: raise
                                time.sleep(2)
                    with ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(upload, parts))
                    ready = Path(temporary) / 'ready';ready.write_text('ready\n')
                    command(['upload', '-s', args.session, str(ready), '/content/co5177-pretrained-ready'], timeout=60)
                preparation.wait(timeout=90)
                assert preparation.returncode == 0
            collector = Path(__file__).with_name('collect_notebook_results.py').read_text()
            script = args.directory / 'execute_remote.py'
            script.write_text(f'payload = {source.read_text()!r}\nkind = {args.kind!r}\ncollector_source = {collector!r}\noutput_name = {source.stem + "_output.ipynb"!r}\n' + REMOTE)
            with (args.directory / 'execution.log').open('w') as log:
                remote_process = subprocess.Popen(base + ['exec', '-s', args.session, '--timeout', '0', '-f', str(script.resolve())],
                                                  stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        state['status'] = 'executing';save_state()
        ready = args.directory / 'transfer_manifest.json'
        while True:
            try:
                command(['download', '-s', args.session, '/content/full-ready.json', str(ready)],
                        timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if remote_process is not None and remote_process.poll() is not None:
                    raise RuntimeError('Remote execution stopped before publishing its collection manifest')
                time.sleep(20)
        manifest = json.loads(ready.read_text());state['status'] = 'collecting';save_state()
        for entry in manifest['files']:
            destination = args.directory / entry['name']
            assert destination.parent == args.directory and Path(entry['name']).name == entry['name']
            temporary = destination.with_suffix(destination.suffix + '.partial')
            def fetch(item):
                index, part = item
                chunk = args.directory / f'.download-part-{index:04d}'
                download(part['path'], chunk)
                assert chunk.stat().st_size == part['bytes'] and digest(chunk) == part['sha256']
                return chunk
            with temporary.open('wb') as target, ThreadPoolExecutor(max_workers=4) as pool:
                for chunk in pool.map(fetch, enumerate(entry['parts'])):
                    with chunk.open('rb') as stream:
                        shutil.copyfileobj(stream, target)
                    chunk.unlink()
            assert temporary.stat().st_size == entry['bytes'] and digest(temporary) == entry['sha256']
            temporary.replace(destination)
            print('Collected and verified:', entry['name'], entry['bytes'], flush=True)
        acknowledgment = args.directory / '.collection-ack';acknowledgment.write_text('collected\n')
        command(['upload', '-s', args.session, str(acknowledgment), '/content/full-collected'], timeout=60)
        acknowledgment.unlink()
        if remote_process is not None: remote_process.wait(timeout=90)
        assert manifest['status'] == 'passed', 'Notebook or artifact collection failed; partial evidence has been preserved'
        state['status'] = 'passed'
    except BaseException as error:
        state.update(status='failed', error=str(error));raise
    finally:
        if created:
            try:
                command(['stop', '-s', args.session], timeout=90);state['vm_released'] = True
            except BaseException as error:
                state.update(vm_released=False, cleanup_error=str(error))
        for process in (remote_process, preparation):
            if process is not None and process.poll() is None: process.terminate()
        state['completed_utc'] = datetime.now(timezone.utc).isoformat();save_state()
        print(json.dumps(state, ensure_ascii=False), flush=True)
