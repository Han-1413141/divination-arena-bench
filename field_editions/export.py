"""Build a deterministic offline distribution from the files of the checked-out Git commit."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile
ROOT=Path(__file__).resolve().parents[1]
SCOPE=['field_editions','bench.py','order_check.py','pilot.py','LICENSE.md','CITATION.cff']
def produce(output):
    raw=subprocess.check_output(['git','-C',str(ROOT),'archive','--format=tar','HEAD','--',*SCOPE])
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        files={entry.name:tar.extractfile(entry).read() for entry in tar if entry.isfile()}
    if not files or not all(n in files for n in SCOPE[1:]):
        raise ValueError('Incomplete Git tree')
    index={k:hashlib.sha256(v).hexdigest() for k,v in sorted(files.items())}
    files['FILE_SHA256.json']=(json.dumps(index,indent=2,ensure_ascii=False)+'\n').encode()
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(files):
            entry=zipfile.ZipInfo(name,date_time=(2026,12,11,0,0,0));entry.create_system=3;entry.external_attr=0o100644<<16
            archive.writestr(entry,files[name])
    return {'file':output.name,'bytes':output.stat().st_size,'files':len(files),'sha256':hashlib.sha256(output.read_bytes()).hexdigest()}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    print(json.dumps(produce(parser.parse_args().out),indent=2))
