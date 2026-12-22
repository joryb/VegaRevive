import json,urllib.request as u,urllib.error
p={}
def add(k,t,**i):
 p[k]=dict(class_type=t,inputs=i)
 return [k,0]
files=[x.split('/')[-1] for x in json.load(open('h3-files.json'))['files']]
model,enc,vid,aud,lora=files
v=add('1','VAELoader',vae_name=vid)
a=add('2','VAELoader',vae_name=aud)
c=add('3','CLIPLoader',clip_name=enc,type='minimax',device='cpu')
im=add('4','LoadImage',image='reference.png')
cond=add('5','MiniMaxH3ImageToVideo',clip=c,vae=v,first_frame=im,width=224,height=128,length=22,prompt='Locked camera. The subject glances up and back down. Quiet room tone.')
m=add('6','UNETLoader',unet_name=model,weight_dtype='default')
m=add('7','LoraLoaderModelOnly',model=m,lora_name=lora,strength_model=1.)
g=add('8','BasicGuider',model=m,conditioning=cond)
sig=add('9','BasicScheduler',model=m,scheduler='simple',steps=8,denoise=1.)
z=add('10','SamplerCustomAdvanced',noise=add('11','RandomNoise',noise_seed=101),guider=g,sampler=add('12','KSamplerSelect',sampler_name='res_multistep'),sigmas=sig,latent_image=['5',1])
movie=add('13','CreateVideo',images=add('14','VAEDecode',samples=z,vae=v),audio=add('15','VAEDecodeAudio',samples=z,vae=a),fps=24.)
add('16','SaveVideo',video=movie,filename_prefix='video/Episode01/preview',format='mp4',codec='h264')
json.dump(p,open('episode-tools/preview.json','w'),indent=2)
try:print(u.urlopen(u.Request('http://127.0.0.1:8190/prompt',data=json.dumps(dict(prompt=p)).encode(),headers={'Content-Type':'application/json'})).read())
except urllib.error.HTTPError as e:print(e.read()[:800])
