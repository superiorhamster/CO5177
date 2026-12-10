from pathlib import Path
import time
print('Maintaining kernel connection during model transfer.', flush=True)
while not Path('/content/co5177-pretrained-ready').exists():
    time.sleep(5)
