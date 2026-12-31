from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(CODE/'transition8.py').read_text()
s=s[:s.index("TRIAL=")]+'''TRIAL='09a914d223baf5fa5731d29d31070f51b4db9d87c798eb25be5fd276317e3f96'
HEADER='531b5d026ff536656a608b6144071fe7c2d52c516844a2e730f7c0540a743a12'
PAYLOAD='fd0822790e971070ec5433aa7f31efe2e51d9e9a4e96a8af745e16b0d8633d0e'
'''+s[s.index('PREV='):]
s=s.replace("b=(D/'guard8.bin').read_bytes();require", """old=(D/'guard8.bin').read_bytes()
    require(sha256(old).hexdigest()=='9d9973a5516d2b56d6fda479dbe976037f952a91e43b27a2509070d08e934b39','previous package digest')
    prior=lc.evenota.extract(old,lc.KEY)
    require(sha256(prior).hexdigest()=='63aa713ca82d90798a3a486b22bb3efc11c47ea3192f6dde8a064faf361941c2','previous payload digest')
    b=(D/'joint9_noise.bin').read_bytes();require""")
s=s[:s.index('    if not after:')]+'''    want=b'0.0.2.9' if after else b'0.0.2.8'
'''+s[s.index('    data=bytes(info)'):]
s=s.replace("(b'codec',b'0.0.2.8')","(b'codec',want)").replace("return '0.0.2.8'","return want.decode('ascii')").replace("current=='0.0.2.7'","current=='0.0.2.8'")
s=s.replace('    return ids[0]',"    require(sha256(ids[0].encode()).digest()==(D/'left8.pin').read_bytes(),'not previously installed target')\n    return ids[0]")
r=(CODE/'restart8.py').read_text().replace('from transition8 import','from transition9 import')
for path,text in [('transition9.py',s),('restart9.py',r)]:
 for key in ['attempt','end','left','reset']:text=text.replace("'"+key+"8", "'"+key+"9")
 text=text.replace("ids[0].encode()).digest()==(D/'left9.pin'","ids[0].encode()).digest()==(D/'left8.pin'")
 compile(text,path,'exec')
 with (D/path).open('x') as f:f.write(text)
