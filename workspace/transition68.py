"""Local 2.5.1.12 left codec transition only. No reset or automatic retry."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import asyncio,fcntl,os,stat,logging,subprocess,sys,re
from pathlib import Path
from hashlib import sha256
import left_codec as lc
from left_codec import require, NUS, Stop
D = WORK
TRIAL='0ee09209dfdce641001f0b15a1b604a3d3937674737353715c3d638d5e8a4122'
HEADER='a5dee493e66afbe917c03acdc477e100f0c183a02e9d9e3d1b7e2b336ac9ea21'
PAYLOAD='ff0eba59dc0f61edac36f20c0b983e4f5304d11938f7d2e5c3c8f527fef61174'
PREV=Path(str(LAB_IMAGE))

def check(header,payload):
    require(sha256(header).hexdigest()==HEADER and sha256(payload).hexdigest()==PAYLOAD,'transition digest')

def prepare():
    stock=(lc.ROOT/'firmware/2.5.1.12.bin').read_bytes(); old=PREV.read_bytes()
    g,_,prior=lc.prepare(stock,old,Path(str(FLASHER)).read_bytes())
    old=(D/'gw66_se25.bin').read_bytes()
    require(sha256(old).hexdigest()=='e81d4b8dab183ded0a5bc13fbe09828c6048d590fce54736e8d0f8a5438e6417','previous package digest')
    prior=lc.evenota.extract(old,lc.KEY)
    require(sha256(prior).hexdigest()=='804643682aa4cc09c813a2f60aa0ab2b9914e9ecdf00dd09ef2ff585aa66143a','previous payload digest')
    b=(D/'gw67_ca20.bin').read_bytes();require(sha256(b).hexdigest()==TRIAL,'candidate digest')
    [seg]=[s for s in lc.evenota.validate(b) if s.name==lc.KEY]
    h=b[seg.offset:seg.payload_offset];p=seg.payload(b);check(h,p)
    require(lc.evenota.replace_component(b,lc.KEY,prior)==old and g.CHUNK==232,'previous image mismatch')
    return g,h,p

def version(info,after=False):
    want=b'0.0.3.3' if after else b'0.0.3.2'
    data=bytes(info).replace(b'\0',b'')
    versions=re.findall(rb'(?i)\b(Software|Codec)\b[^0-9\r\n]{0,24}(\d+(?:\.\d+){3})(?![.\w])',data)
    require(sorted((k.lower(),v) for k,v in versions)==[(b'codec',want),(b'software',b'2.5.1.12')],'unexpected post version')
    return want.decode('ascii')

def left_address():
    lines=subprocess.check_output(['bluetoothctl','devices','Bonded'],text=True,timeout=5,stderr=subprocess.DEVNULL).splitlines()
    ids=[line.split()[1] for line in lines if line.startswith('Device ') and '_L_' in line and '_R_' not in line]
    require(len(ids)==1 and re.fullmatch(r'(?:[A-F0-9]{2}:){5}[A-F0-9]{2}',ids[0]),'no unique bonded left')
    require(sha256(ids[0].encode()).digest()==(D/'left67.pin').read_bytes()==(D/'left66.pin').read_bytes()==(D/'left25.pin').read_bytes()==(D/'left23.pin').read_bytes()==(D/'left15.pin').read_bytes()==(D/'left8.pin').read_bytes(),'not previously installed target')
    return ids[0]

async def run(left,prepared,action):
    from bleak import BleakClient,BleakScanner
    require(action in ('before','after','send'),'action')
    found=await BleakScanner.find_device_by_filter(lambda d,a:d.address==left and '_L_' in (a.local_name or d.name or ''),timeout=25)
    require(found is not None,'left not advertising');path=found.details['path']
    def guard(connected):
        def prop(key):
            return subprocess.check_output(['busctl','--system','get-property','org.bluez',path,'org.bluez.Device1',key],text=True,timeout=2,stderr=subprocess.DEVNULL).strip()
        lc.check_target(found,found.details['props'].get('Name'),left,'left',connected,prop)
    async with lc.connection(BleakClient,found,guard) as (session,writes):
        g,header,payload=prepared; client=session.client
        for svc,rx,tx in (NUS,g.CTRL,g.DATA):
            for uuid,mode in ((rx,'write-without-response'),(tx,'notify')):
                char=client.services.get_characteristic(uuid)
                require(char and char.service_uuid==svc and char.obj[0].startswith(path+'/') and mode in char.properties,'GATT mismatch')
                if uuid==rx:writes[uuid]=char.obj[0]
        info=bytearray();await client.start_notify(NUS[2],lambda _,data:info.extend(data));await asyncio.sleep(1.5)
        require(not info,'unexpected NUS data');session.clean();await session.write(NUS[1],b'AT^INFO');await asyncio.sleep(5)
        session.clean();await client.stop_notify(NUS[2]);current=version(info,action=='after');session.clean()
        print('bonded left: software 2.5.1.12, codec',current,flush=True)
        capacity=lc.data_capacity(writes[g.DATA[1]]);print('DATA command capacity:',capacity,flush=True)
        require(capacity>=8+g.CHUNK,'DATA command size too small')
        if action=='send':
            guard(True);check(header,payload);session.clean()
            require(current=='0.0.3.2' and sha256(left.encode()).digest()==(D/'left68.pin').read_bytes(),'preflight required')
            with (D/'attempt68').open('xb') as f:f.write(b'started')
            await session.transfer(g,header,payload)
            with (D/'end68').open('xb') as f:f.write(b'END 8')
    if action=='before':
        pin=D/'left68.pin';digest=sha256(left.encode()).digest()
        if not pin.exists():
            with pin.open('xb') as f:f.write(digest)
        require(pin.read_bytes()==digest,'different target')

def main():
    os.umask(0o077);logging.disable(logging.CRITICAL)
    require(sys.argv[1:] in (['before'],['after'],['send','--accept-permanent-loss-once',TRIAL]),'arguments')
    action=sys.argv[1]
    with os.fdopen(os.open(lc.LOCK,os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR|os.O_NONBLOCK,0o600),'r+') as lock:
        st=os.fstat(lock.fileno());require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid(),'lock file')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prepared=prepare();left=left_address()
        if action!='before':require((D/'left68.pin').read_bytes()==sha256(left.encode()).digest(),'not preflight target')
        if action in ('before','send'):require(not any((D/k).exists() for k in ('attempt68','end68','reset68.once')),'already attempted')
        if action=='after':require((D/'attempt68').read_bytes()==b'started' and (D/'end68').read_bytes()==b'END 8' and (D/'reset68.once').read_bytes()==b'consumed','missing activation history')
        asyncio.run(asyncio.wait_for(run(left,prepared,action),150))
if __name__=='__main__':
    try:main()
    except Exception as e:print('STOP:',str(e) if isinstance(e,Stop) else type(e).__name__,flush=True);sys.exit(1)
