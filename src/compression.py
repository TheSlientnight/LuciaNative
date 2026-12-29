"""Build fixed-length zlib ranges using the MIT-licensed ViceRPF file format."""
from build_offline import *
import makepatch as mp
def extend_final(z,room,value):
    """Allow exact 1–4 byte growth of a single, final RFC 1951 block.
    Replace its final marker with an empty final block, preserving data and Adler32."""
    body=z[2:-4]
    if not body or not body[0]&1 or not 1<=room-len(z)<=8:return None
    payload=bytearray(body)
    payload[0]&=254
    # The end-of-block code is followed by 0..7 alignment bits.
    for pad in range(8):
        if pad and payload[-1]>>(8-pad):continue
        cur=len(payload)*8-pad
        extra=room-6-len(payload)
        for blocks in range(0,8):
            for stored in (False,True):
                if not blocks and not stored:continue
                end=cur+blocks*10
                n=(end+3+7)//8+4 if stored else (end+7)//8
                if n!=len(payload)+extra:continue
                acc=payload+bytearray(extra)
                def emit(v,at):
                    for j in range(3):
                        if (v>>j)&1:acc[(at+j)//8]|=1<<((at+j)%8)
                for k in range(blocks):
                    emit(2+int(k==blocks-1 and not stored),cur+10*k)
                if stored:
                    emit(1,end)
                    acc[-4:]=b'\0\0\xff\xff'
                got=z[:2]+bytes(acc)+z[-4:]
                try:
                    if exact_decompress(got)==value:return got
                except (AssertionError,zlib.error):
                    continue
    return None

def fit_exact(stream, room, raw):
    """For tiny gaps, shift a multi-block DEFLATE stream by empty fixed blocks.

    The fixed-code end-of-block symbol is seven zero bits. Each non-final
    empty block therefore costs ten bits, some of which may replace padding.
    A stored block can depend on byte alignment. Accept only an exact inflate,
    including the original Adler-32 and no unused input or trailing bytes.
    """
    whole = mp.fill(stream,room)
    if whole is not None:
        return whole
    gap = room-len(stream)
    if not 1<=gap<=8 or len(stream)<8:
        return None
    payload = int.from_bytes(stream[2:-4],'little')
    head = 0
    for n in range(1,8):
        head |= 2 << (10*(n-1))
        if not 8*(gap-1)<10*n<=8*gap+7:
            continue
        shifted = (payload << (10*n)) | head
        if shifted.bit_length()>8*(room-6):
            continue
        candidate = stream[:2]+shifted.to_bytes(room-6,'little')+stream[-4:]
        try:
            test = zlib.decompressobj()
            out = test.decompress(candidate,len(raw)+1)
            if out==raw and test.eof and not test.unused_data and not test.unconsumed_tail:
                return candidate
        except zlib.error:
            pass
    return extend_final(stream,room,raw)

def fits(new,room):
    import zopfli.zlib as zz
    tries=[zlib.compress(new,9)]
    if len(new)>65536:passes=[(8,15),(30,30),(75,30)]
    else:passes=[(8,15),(32,15),(80,5),(100,1),(180,30)]
    def attempts():
        yield tries[0]
        for it,blocks in passes:
            yield zz.compress(new,numiterations=it,blocksplittingmax=blocks)
    smallest=1<<40
    for z in attempts():
        smallest=min(smallest,len(z))
        whole=fit_exact(z,room,new)
        if whole is not None:
            return whole
    if smallest-room<=8 or len(new)==16240:
        for count in (4,12,24,100):
            z=zz.compress(new,blocksplitting=False,numiterations=count)
            whole=fit_exact(z,room,new)
            if whole is not None:return whole
        for z in mp.zlib_streams(new):
            smallest=min(smallest,len(z))
            whole=fit_exact(z,room,new)
            if whole is not None:return whole
        for it in (1,3,7):
            for n in (15,2,3,6,1):
                z=zz.compress(new,numiterations=it,blocksplittingmax=n)
                smallest=min(smallest,len(z))
                whole=fit_exact(z,room,new)
                if whole is not None:return whole
    print('SIZE excess',smallest-room,'for',room,flush=True)
    return None

def exact_decompress(stream):
    z=zlib.decompressobj()
    out=z.decompress(stream)
    assert z.eof and not z.unused_data and not z.unconsumed_tail
    return out



