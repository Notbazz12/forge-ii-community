# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile,subprocess,sys,hashlib
from pathlib import Path
from PIL import Image, ImageDraw

def execute(*args,fail=None):
    p=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('photo.py')),*args],
                     capture_output=True,text=True)
    if fail:
        assert p.returncode and fail in p.stderr,p.stderr
    else:
        assert not p.returncode,p.stderr
    return p.stdout.strip().split()[-1] if p.stdout.strip() else None

with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    im=Image.new('RGB',(480,300),'white')
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((20,55,200,245),20,'teal')
    image=d/'input.jpg'
    im.save(image)
    before=hashlib.sha256(image.read_bytes()).digest()
    review=d/'good'
    code=execute('prepare',image,review)
    assert hashlib.sha256(image.read_bytes()).digest()==before
    cmd=['generate',review,'utility_pouch',d/'unused','--confirm']
    execute(*cmd,'wrong',fail='code mismatch')
    (review/'cutout.png').write_bytes(b'invalid')
    execute(*cmd,code,fail='Review changed')
    assert not (d/'unused').exists()
    draw.rectangle((260,55,450,245),'purple')
    im.save(image)
    execute('prepare',image,d/'bad',fail='Multiple objects')
    assert not (d/'bad').exists()
    execute('prepare',image,d/'crop','--crop','0','0','230','300')
    execute('prepare',image,d/'invalid','--crop','0','0','800','500',fail='Invalid crop')
    execute('prepare',image,d/'wrongmask','--mask',image,fail='Mask must match')
    print('Photo review checks passed')
