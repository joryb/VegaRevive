"""Parse retained official Catalog HTML without fetching or executing its scripts."""
from hashlib import sha256
from html.parser import HTMLParser
import re

FIELDS={'driverhwIDs','ScopedViewHandler_driverModel','ScopedViewHandler_version','ScopedViewHandler_versionDate',
        'ScopedViewHandler_driverProvider','ScopedViewHandler_manufacturer','archDiv','productsDiv'}
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}


class DetailFields(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.capture=None;self.depth=0;self.values={};self.parts=[]
    def handle_starttag(self,tag,attrs):
        identity=dict(attrs).get('id')
        if self.capture is not None:
            if tag not in VOID:self.depth+=1
            return
        if identity in FIELDS:
            if identity in self.values:raise ValueError('duplicate Catalog metadata field')
            self.capture=identity;self.depth=1;self.parts=[]
    def handle_endtag(self,tag):
        if self.capture is None or tag in VOID:return
        self.depth-=1
        if self.depth==0:
            self.values[self.capture]=' '.join(' '.join(self.parts).split());self.capture=None
    def handle_data(self,data):
        if self.capture is not None:self.parts.append(data)


def detail(raw):
    if not isinstance(raw,bytes) or len(raw)>1024**2:raise ValueError('bounded Catalog detail HTML bytes required')
    parser=DetailFields();parser.feed(raw.decode('utf-8-sig',errors='replace'));parser.close()
    if parser.capture is not None or not {'driverhwIDs','ScopedViewHandler_version'}<=parser.values.keys():
        raise ValueError('incomplete or unsupported official Catalog detail layout')
    ids=sorted(set(re.findall(r'PCI\\[A-Z0-9_&]+',parser.values['driverhwIDs'].upper())))
    return {'schema':1,'scope':'OFFICIAL_CATALOG_METADATA_ONLY','response_sha256':sha256(raw).hexdigest(),
            'fields':{k:v for k,v in parser.values.items() if k!='driverhwIDs'},'listed_hardware_ids':ids,
            'native_6860_listed':any(re.search(r'(?:^|&)DEV_6860(?:&|$)',v) for v in ids),
            'catalog_signature_verification':'NOT_RUN','package_sha256':None,'package_inf_inspection':'NOT_RUN',
            'wddm_version':'UNKNOWN; Catalog Driver Model names products, not the WDDM version',
            'driver_initialization':'NOT_RUN','physical_gpu_execution':'NOT_RUN',
            'limitations':['Listed Catalog hardware IDs are publisher metadata, not inspection of the downloadable CAB/INF/catalog.',
                          'A version-number match or product label does not establish native6860 eligibility.']}
