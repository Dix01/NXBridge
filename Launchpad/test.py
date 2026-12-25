from install import *
import struct
with tempfile.TemporaryDirectory() as t:
    root=P(t)
    for flat in [True,False]:
        src=root/str(flat)
        ex=src if flat else src/'exefs'
        ex.mkdir(parents=True)
        rom=src if flat else src/'romfs'
        (rom/'Data').mkdir(parents=True)
        (rom/'Data/file').write_text('ok')
        data=bytearray(160);data[:4]=b'META';data[128:132]=b'ACI0'
        struct.pack_into('<II',data,112,128,32)
        struct.pack_into('<Q',data,144,0x01008DD013200000)
        (ex/'main.npdm').write_bytes(data)
        (ex/'main').write_bytes(b'NSO0'+bytes(60)+bytes.fromhex('11c33c7c2dbd3c5491841f67495c7ee8'))
        tmp=root/('prepared'+str(flat))
        prepare(src,tmp)
        assert (tmp/'updates/196608/romfs/Data/file').read_text()=='ok'
        run(sys.executable,'scripts/pack_dump.py',tmp,'--work-dir',root/'packed')
print('ok')
