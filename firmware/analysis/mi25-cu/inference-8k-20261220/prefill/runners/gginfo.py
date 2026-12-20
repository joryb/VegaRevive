import struct,glob
def val(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))[0]
def string():return f.read(val('Q')).decode('utf-8','replace')
def prop(t):
 if t==8:return string()
 if t==9:
  et,n=val('I'),val('Q')
  for _ in range(n):prop(et)
  return None
 return val('B b H h I i f ? x x Q q d'.split()[t])
for file in sorted(glob.glob('Qwen*.gguf')):
 with open(file,'rb') as f:
  assert f.read(4)==b'GGUF'
  version,cnt,n=val('I'),val('Q'),val('Q')
  print(file,cnt)
  for _ in range(n):
   k=string();v=prop(val('I'))
   if k.startswith('qwen4') and v is not None:print(k,v)
  a=[]
  for _ in range(cnt):
   name=string()
   dims=[val('Q') for i in range(val('I'))]
   t=val('I');offset=val('Q')
   a.append((offset,name,dims,t))
  a.sort()
  print(sorted([(round((j[0]-i[0])/2**20),i[1]) for i,j in zip(a,a[1:])],reverse=True)[:4])
