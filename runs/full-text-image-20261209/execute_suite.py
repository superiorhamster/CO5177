"""Run the approved full suite sequentially; retain every stage's evidence."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BATCH = Path(__file__).resolve().parent
os.chdir(ROOT)
state = json.loads((BATCH / 'batch.json').read_text())
STAGES = [
    ('text-eda','text/sentimentanalysis_eda.ipynb','eda','/tmp/co5177-full-tokenizer'),
    ('image-eda','image/intel_image_classification_eda.ipynb','image-eda',None),
    ('text-full','text/sentimentanalysis.ipynb','text','/tmp/co5177-full-pretrained'),
    ('image-full','image/intel_image_classification_trained.ipynb','image',None),
]

def command(args):
    subprocess.run([sys.executable,'-B',*args],check=True)

try:
    state['status']='running'
    for folder,notebook,kind,pretrained in STAGES:
        state['current_stage']=folder;(BATCH/'batch.json').write_text(json.dumps(state,indent=2)+'\n')
        directory=BATCH/folder
        if folder=='text-eda':
            while True:
                record=json.loads((directory/'driver.json').read_text())
                if record['status'] in {'passed','failed'}:break
                time.sleep(20)
            assert record['status']=='passed',record.get('error')
        else:
            if kind=='text':
                while True:
                    manifest_path=Path(pretrained)/'pretrained_source.json'
                    manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
                    if any(item['file']=='pytorch_model.bin' for item in manifest.get('files',[])):break
                    time.sleep(20)
            directory.mkdir(exist_ok=True)
            args=['scripts/run_colab_smoke.py','ipynb/'+notebook,'--mode','full','--kind',kind,
                  '--session','co5177-full-'+folder,'--directory',str(directory),
                  '--config','/tmp/co5177-full-sessions.json']
            if pretrained:args+=['--pretrained-directory',pretrained]
            with (directory/'driver_console.log').open('w') as log:
                result=subprocess.run([sys.executable,'-B',*args],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
            result.check_returncode()
        command(['scripts/record_notebook_full.py','ipynb/'+notebook,str(directory),'--kind',kind,'--batch-id',state['run_id']])
        state.setdefault('passed',[]).append(folder)
        (BATCH/'batch.json').write_text(json.dumps(state,indent=2)+'\n')
        print('Full stage passed:',folder,flush=True)
    state['status']='executed'
except BaseException as error:
    state.update(status='failed',error=str(error))
    raise
finally:
    (BATCH/'batch.json').write_text(json.dumps(state,indent=2)+'\n')
