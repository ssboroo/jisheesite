"""Create reproducible, web-optimized images while preserving original renders."""
from pathlib import Path
import json
from PIL import Image,ImageOps
root=Path('dist/assets/renders')
files=sorted(root.glob('*.jpg'))
assert len(files)>=308, f'Expected 308 source images, found {len(files)}'
names=[]
before=after=0
for p in files:
    with Image.open(p) as source:
        source.load()
        im=ImageOps.exif_transpose(source).convert('RGB')
        if min(im.size)<300: raise ValueError('Invalid render dimensions: '+p.name)
        # Keep the high-resolution cover. Other camera views are loaded on demand.
        if p.stem not in ('hero','night'): im.thumbnail((1600,1200),Image.Resampling.LANCZOS)
        target=p.with_suffix('.webp')
        im.save(target,'WEBP',quality=88 if p.stem in ('hero','night') else 84,method=6)
        with Image.open(target) as check:
            check.load()
            assert check.size==im.size
        before+=p.stat().st_size
        after+=target.stat().st_size
        names.append(p.stem)
(root/'media-index.js').write_text('/* Verified optimized image index. */\nwindow.KhanMediaIndex='+json.dumps(names,separators=(',',':'))+';\n')
(root/'media-stats.json').write_text(json.dumps({'images':len(names),'originalBytes':before,'webpBytes':after,'compressionPercent':round((1-after/before)*100,1),'roomFrames':76,'materials':4},indent=2)+'\n')
print('Images:',len(names),'JPEG bytes:',before,'WebP bytes:',after)
