"""Offline SMU9 AVFS table layouts; never reads GPU memory or edits firmware."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import stat
import struct
from .parser.layouts import LINUX

SOURCE=LINUX+'pm/powerplay/inc/smu9_driver_if.h'
ABI=0xE


def layouts():
    avfs=[]
    for name in ('AvfsGbCksOn','AcBtcGbCksOn','AvfsGbCksOff','AcBtcGbCksOff'):
        avfs.extend((f'{name}[{i}]','f32',None) for i in range(8))
    avfs.append(('DcBtcGb','f32',None))
    debug=[]
    for name,kind in (('avgPsmCount','u16'),('minPsmCount','u16'),('avgPsmVoltage','f32'),('minPsmVoltage','f32')):
        debug.extend((f'{name}[{i}]',kind,None) for i in range(30))
    fuse=[('AvfsEn','u8',None),('AvfsVersion','u8',None),('_padding','raw2',None)]
    for name,shift in (('VFT0',24),('VFT1',16),('VFT2',16),('AvfsGb0',16),('AcBtcGb',24)):
        fuse.extend([(name+'_m1','i32',f'Q8.{shift}'),(name+'_m2','i32','Q12.12'),(name+'_b','i32','Q32')])
    fuse.extend((name,'u32',None) for name in ('AvfsTempCold','AvfsTempMid','AvfsTempHot'))
    fuse.extend([('InversionVoltage','u32','mV with2 fractional bits'),('P2V_m1','i32','Q8.24'),('P2V_m2','i32','Q12.12'),
                 ('P2V_b','i32','Q32'),('P2VCharzFreq','u32','10kHz'),('EnabledAvfsModules','u32',None)])
    return {'AvfsTable_t':avfs+[('_padding','raw28',None)],'AvfsDebugTable_t':debug+[('_padding','raw28',None)],
            'AvfsFuseOverride_t':fuse+[('_padding2','raw28',None)]}


def decode(raw,kind,*,driver_if=ABI,base_offset=0,provenance='UNKNOWN'):
    if type(driver_if) is not int or driver_if!=ABI:raise ValueError('SMU9 driver interface0xE required')
    if type(base_offset) is not int or base_offset<0 or base_offset>2**63-1:raise ValueError('nonnegative bounded file base offset required')
    spec=layouts().get(kind)
    if spec is None or not isinstance(raw,bytes):raise ValueError('supported table kind and immutable bytes required')
    widths={'u8':1,'u16':2,'u32':4,'i32':4,'f32':4,'raw2':2,'raw28':28}
    expected=sum(widths[t] for _,t,_ in spec)
    if base_offset>2**63-expected:raise ValueError('complete table exceeds bounded file offset range')
    if len(raw)!=expected:raise ValueError('table length differs from the exact revision-specific ABI')
    fields=[];unknown=[];offset=0
    for name,encoding,annotation in spec:
        width=widths[encoding];data=raw[offset:offset+width]
        record={'name':name,'offset':base_offset+offset,'table_relative_offset':offset,'size':width,
                'data_type':encoding,'endianness':'little','original_bytes':data.hex(),'structure_revision':'SMU9_DRIVER_IF_VERSION0xE; PPTABLE_V10_SMU_VERSION1',
                'owner':kind,'source_reference':SOURCE,'driver_consumer':LINUX+'pm/powerplay/smumgr/vega10_smumgr.c',
                'confidence':'SOURCE_SUPPORTED','hardware_validation_required':True,'origin_provenance':provenance}
        if encoding.startswith('raw'):
            unknown.append({**record,'confidence':'UNKNOWN','reason':'padding or SMU-internal data; preserve byte-for-byte'})
        else:
            bits=int.from_bytes(data,'little',signed=encoding=='i32')
            value=struct.unpack('<f',data)[0] if encoding=='f32' else bits
            record.update(original_value=value if encoding!='f32' or math.isfinite(value) else None,
                          raw_integer_bits=int.from_bytes(data,'little'),source_encoding_annotation=annotation,
                          interpreted_value=None,units='UNKNOWN')
            if encoding=='f32':
                record['units']='UNKNOWN';record['interpreted_value']=value if math.isfinite(value) else None
                if not math.isfinite(value):record.update(confidence='UNKNOWN',special_float='NaN' if math.isnan(value) else 'Infinity')
            elif annotation and annotation.startswith('Q') and '.' in annotation:
                shift=int(annotation.split('.')[1]);record.update(interpreted_value=bits/(1<<shift),units='source-annotated fixed-point coefficient')
            elif name=='InversionVoltage':record.update(interpreted_value=bits/4,units='mV; not a safe operating target')
            elif annotation=='10kHz':record.update(interpreted_value=bits/100,units='MHz')
            # Q32 is retained as a source comment without inventing its scaling.
            fields.append(record)
        offset+=width
    return {'schema':1,'status':'PASS','scope':'OFFLINE_SMC_TABLE_LAYOUT','structure':kind,'driver_if':ABI,
            'serialization_scope':'pinned packed SMU9 structure on the intended Linux amd64 little-endian host ABI',
            'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'fields':fields,'unknown_spans':unknown,
            'table_origin':provenance,'rom_location':'NOT_ESTABLISHED; these are SMU transfer-table formats, not assumed VBIOS subtable offsets',
            'hardware_execution':'NOT_RUN','physical_write_authority':False,'editing':'DISABLED',
            'limitations':['Source-verified layout is not a captured hardware table or operating envelope',
                          'AVFS coefficients are not direct user voltage controls','No SMU feature activation or firmware acceptance inferred']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=tuple(layouts()));p.add_argument('file',type=Path)
    p.add_argument('--driver-if',type=lambda x:int(x,0),default=ABI);p.add_argument('--base-offset',type=lambda x:int(x,0),default=0)
    a=p.parse_args()
    try:
        if a.file.is_symlink():raise ValueError('offline table symlink rejected')
        # Bound the actual read as well as the initial metadata; a file can grow
        # or be replaced between stat and open. Never follow a final symlink.
        fd=os.open(a.file,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>4096:raise ValueError('bounded regular offline table file required')
            raw=stream.read(4097);after=os.fstat(stream.fileno())
            if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('offline table changed while reading')
        print(json.dumps(decode(raw,a.kind,driver_if=a.driver_if,base_offset=a.base_offset),indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError) as e:p.exit(2,f'AVFS offline decode: {e}\n')


if __name__=='__main__':main()
