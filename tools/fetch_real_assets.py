"""Fetch checksum-pinned CC0 architectural assets. Run only during build."""
from pathlib import Path
import urllib.request, hashlib, json, time, sys
root=Path(sys.argv[1] if len(sys.argv)>1 else "tools/real-assets")
root.mkdir(parents=True,exist_ok=True)
assets=[
("building.glb","https://www.innerscene.com/api/library/12-storey-apartment-building-3d-massing-variant-g-11-d56daefb/download","sha256","0659b6b90a30a18ef7433bf25fbf2a6ae203ecfd0670ec8efa9520f9c094d311"),
("sunset.hdr","https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/grasslands_sunset_2k.hdr","md5","e90aa885c6237866893a696e650f9cba"),
("pavement-color.jpg","https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/pavement_01/pavement_01_diff_2k.jpg","md5","3a298e8c8a82f19bd75b9e12e1a6f7ff"),
("pavement-normal.jpg","https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/pavement_01/pavement_01_nor_gl_2k.jpg","md5","aa756660d052598a4404c5c88fd8181c"),
("pavement-rough.jpg","https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/pavement_01/pavement_01_rough_2k.jpg","md5","10aff99b72d360035d2b0fc78277a5bf")]
for name,url,algo,digest in assets:
    p=root/name
    if p.is_file() and hashlib.new(algo,p.read_bytes()).hexdigest()==digest: continue
    for i in range(3):
        try:
            request=urllib.request.Request(url,headers={"User-Agent":"KHAN-Residence-CC0-asset-build/1.0"})
            with urllib.request.urlopen(request,timeout=90) as r: data=r.read(40_000_001)
            if len(data)>40_000_000 or hashlib.new(algo,data).hexdigest()!=digest:
                raise ValueError("Unexpected asset checksum: "+name)
            if name.endswith(".glb") and data[:4]!=b"glTF": raise ValueError("Not a GLB")
            p.write_bytes(data);print(name,len(data),"verified",flush=True);break
        except Exception as e:
            print(name,str(e),flush=True)
            if i==2: raise
            time.sleep(2**i)
(root/"sources.json").write_text(json.dumps({"license":"CC0-1.0","building":"Innerscene original generic 12-storey model","assets":[{"filename":n,"source":u,"hashType":a,"hash":h} for n,u,a,h in assets]},indent=2)+"\n")
