from pathlib import Path
import time, subprocess, os, sys, json, signal
def sample():
    row={}
    for bus,cap in [('03',110),('06',260)]:
        p=Path('/sys/bus/pci/devices/0000:'+bus+':00.0')
        h=next((p/'hwmon').glob('hwmon*'))
        values=[int((h/k).read_text()) for k in ('temp1_input','temp2_input','temp3_input','power1_input','power1_cap')]
        row[bus]=values
    print(json.dumps([time.time(), row]),file=log,flush=True)
    for bus,cap in [('03',110),('06',260)]:
        a,b,c,w,m=row[bus]
        if not (1000<=min(a,b,c) and max(a,b,c)<70000 and 0<=w<=m==cap*1000000):
            raise RuntimeError(row)
with open(sys.argv[1]+'.jsonl','x') as log:
    sample()
    end=time.monotonic()+12
    p=subprocess.Popen(sys.argv[2:],start_new_session=True)
    try:
        while p.poll() is None:
            sample()
            if time.monotonic()>end: raise TimeoutError()
            time.sleep(.025)
        sample()
        sys.exit(p.returncode)
    finally:
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGKILL)
            p.wait()
