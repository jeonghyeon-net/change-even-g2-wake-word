from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import asyncio, logging, sys, os, stat, fcntl, subprocess
from bleak import BleakClient, BleakScanner
from transition66 import D, lc, require, NUS, sha256, prepare, left_address, TRIAL, version

async def restart(left):
    found=await BleakScanner.find_device_by_filter(lambda d,a:d.address==left and '_L_' in (a.local_name or d.name or ''),timeout=25)
    require(found is not None,'left not advertising')
    path=found.details['path']
    def guard(connected):
        def prop(key):
            return subprocess.check_output(['busctl','--system','get-property','org.bluez',path,'org.bluez.Device1',key],text=True,timeout=2,stderr=subprocess.DEVNULL).strip()
        lc.check_target(found,found.details['props'].get('Name'),left,'left',connected,prop)
    observed=False
    try:
        async with lc.connection(BleakClient,found,guard) as (session,writes):
            client=session.client
            for uuid,mode in zip(NUS[1:],('write-without-response','notify')):
                char=client.services.get_characteristic(uuid)
                require(char and char.service_uuid==NUS[0] and char.obj[0].startswith(path+'/') and mode in char.properties,'GATT mismatch')
                if uuid==NUS[1]:writes[uuid]=char.obj[0]
            info=bytearray()
            await client.start_notify(NUS[2],lambda _,data:info.extend(data))
            await asyncio.sleep(1.5)
            require(not info,'unexpected NUS data')
            await session.write(NUS[1],b'AT^INFO')
            await asyncio.sleep(5)
            session.clean()
            await client.stop_notify(NUS[2])
            print('left pre-restart 2.5.1.12, codec',version(info),flush=True)
            guard(True);session.clean()
            with (D/'reset66.once').open('xb') as f:f.write(b'consumed')
            await session.write(NUS[1],b'AT^RESET')
            print('left restart accepted by BlueZ',flush=True)
            note=await asyncio.wait_for(session.notes.get(),12)
            require(note is None and session.lost,'disconnect not confirmed')
            observed=True
    except lc.Stop as e:
        if not observed or str(e)!='disconnected':raise
    require(observed,'restart not observed')
    guard(False)
    print('left disconnect after restart confirmed')

if __name__=='__main__':
    os.umask(0o077);logging.disable(logging.CRITICAL)
    try:
        require(sys.argv[1:]==['--restart-left-once',TRIAL],'arguments')
        with os.fdopen(os.open(lc.LOCK,os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR|os.O_NONBLOCK,0o600),'r+') as lock:
            st=os.fstat(lock.fileno());require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid(),'lock file')
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            require((D/'attempt66').read_bytes()==b'started' and (D/'end66').read_bytes()==b'END 8' and not (D/'reset66.once').exists(),'missing END or consumed')
            prepare();left=left_address()
            require(sha256(left.encode()).digest()==(D/'left66.pin').read_bytes(),'not preflight target')
            asyncio.run(asyncio.wait_for(restart(left),85))
    except Exception as e:
        print('STOP:',str(e) if isinstance(e,lc.Stop) else type(e).__name__,flush=True);sys.exit(1)
