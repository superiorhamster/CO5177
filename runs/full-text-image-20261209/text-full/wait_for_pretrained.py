from pathlib import Path
import time
print('Waiting for model files.',flush=True)
while not Path('/content/co5177-pretrained-ready').exists(): time.sleep(5)
