"""Explicit MiniMax H3 memory estimates, workflow parameters and backend blockers."""
from copy import deepcopy
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
STATUS=('VERIFIED','IMPLEMENTED_UNVERIFIED','PARTIAL','BLOCKED','UNSUPPORTED','NOT_RUN')
CHECKPOINTS={'int8':'diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors',
             'bf16':'diffusion_models/minimax_h3_fl2va_pruned_bf16.safetensors',
             'w6a8':'diffusion_models/minimax_h3_fl2va_pruned_w6a8.safetensors'}


def lock():return json.loads((HERE/'upstream-lock.json').read_text())


def configuration(spec):
    if not isinstance(spec,dict):raise ValueError('structured model configuration required')
    required={'width','height','frames','steps','seed','prompt','gpus','host_ram_bytes','host_live_weight_bytes',
              'device_reserve_bytes','activation_workspace_bytes','max_live_device_weight_bytes','attention_query_chunk','checkpoint','cpu_offload'}
    if set(spec)!=required:raise ValueError('explicit complete configuration required; unknown fields rejected')
    for key,low,high in [('width',32,1344),('height',32,1344),('frames',5,362),('steps',1,50),('seed',0,2**63-1),('attention_query_chunk',1,4096)]:
        if type(spec[key]) is not int or not low<=spec[key]<=high:raise ValueError('invalid '+key)
    if spec['width']%32 or spec['height']%32:raise ValueError('spatial dimensions must be multiples of32')
    if not isinstance(spec['prompt'],str) or not 1<=len(spec['prompt'])<=4096:raise ValueError('bounded prompt required')
    if type(spec['cpu_offload']) is not bool or spec['checkpoint'] not in CHECKPOINTS:raise ValueError('explicit offload and known checkpoint encoding required')
    for key in ('host_ram_bytes','host_live_weight_bytes','device_reserve_bytes','activation_workspace_bytes','max_live_device_weight_bytes'):
        if type(spec[key]) is not int or not 0<spec[key]<=2**42:raise ValueError('positive bounded '+key+' required')
    cards=spec['gpus']
    if not isinstance(cards,list) or not 1<=len(cards)<=8:raise ValueError('one to eight explicit device budgets required')
    seen=set()
    for card in cards:
        if not isinstance(card,dict) or set(card)!={'bdf','free_bytes','link_width','numa_node'}:raise ValueError('explicit card identity, free capacity and topology required')
        bdf=card['bdf']
        if not isinstance(bdf,str) or not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]',bdf) or bdf in seen:raise ValueError('distinct canonical device identities required')
        seen.add(bdf)
        if type(card['free_bytes']) is not int or card['free_bytes']<=0 or card['link_width'] not in (1,2,4,8,16):raise ValueError('valid measured free VRAM and negotiated link width required')
        if type(card['numa_node']) is not int or card['numa_node'] < -1:raise ValueError('explicit NUMA locality or-1 required')
    return spec


def plan(spec):
    configuration(spec);source=lock()['model'];files={row['path']:row for row in source['files']}
    requested=spec['frames'];frames=requested+(5-requested%17)%17
    latent_t=2 if frames<=5 else ((frames-5)//17)*5+2
    audio_t=round(frames/24*40)
    tokens=latent_t*(spec['height']//32)*(spec['width']//32)+audio_t
    # Source defaults: hidden5376,56 attention heads,head dimension128; exact
    # checkpoint shapes and measured workspace remain necessary for admission.
    resident_activations=tokens*(5376*4+3*56*128*4)
    attention_scores=56*min(tokens,spec['attention_query_chunk'])*tokens*4
    files_used=[CHECKPOINTS[spec['checkpoint']], 'text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors',
                'vae/minimax_h3_video_vae_fp16.safetensors','vae/minimax_h3_audio_vae_fp32.safetensors']
    total_weights=sum(files[name]['bytes'] for name in files_used)
    # Layer partition is an estimate only; no model-parallel backend is admitted.
    dit_bytes=files[files_used[0]]['bytes'];n=len(spec['gpus'])
    per_card_weight=(dit_bytes+n-1)//n
    rows=[]
    for card in spec['gpus']:
        live_dit=min(per_card_weight,spec['max_live_device_weight_bytes']) if spec['cpu_offload'] else per_card_weight
        text_weight=files[files_used[1]]['bytes']
        live_text=min(text_weight,spec['max_live_device_weight_bytes']) if spec['cpu_offload'] else text_weight
        # Sequential components still require their own independently fitting
        # allocation. Host offload is weight residency, not implicit CPU compute.
        component_peak=max(live_dit+resident_activations+attention_scores,live_text+resident_activations,
                           files[files_used[2]]['bytes'],files[files_used[3]]['bytes'])
        required=component_peak+spec['device_reserve_bytes']+spec['activation_workspace_bytes']
        rows.append({**card,'estimated_required_bytes':required,'estimate_fits':required<=card['free_bytes'],
                     'estimated_dit_shard_bytes':per_card_weight,'estimated_component_peak_bytes':component_peak,'assumption':'equal layer partition and explicitly bounded device weight residency; streaming/sharding backend is NOT_IMPLEMENTED'})
    host_required=spec['host_live_weight_bytes']+2*max(files[name]['bytes'] for name in files_used)+8*1024**3
    if not spec['cpu_offload']:host_required=max(host_required,total_weights+8*1024**3)
    fit=all(row['estimate_fits'] for row in rows) and host_required<=spec['host_ram_bytes']
    return {'schema':1,'status':'BLOCKED','memory_estimate':'ESTIMATE_FITS' if fit else 'ESTIMATE_EXCEEDS',
            'scope':'offline memory estimate; capacities are caller-supplied and unverified','model':source['repository'],'model_commit':source['commit'],'estimated':True,'requested_frames':requested,
            'effective_frames':frames,'fps':24,'video_latent_frames':latent_t,'audio_latent_steps':audio_t,
            'estimated_tokens':tokens,'estimated_attention_scores_bytes':attention_scores,
            'estimated_host_required_bytes':host_required,'host_ram_bytes':spec['host_ram_bytes'],
            'checkpoint_download_bytes':total_weights,'model_files':[files[n] for n in files_used],
            'devices':rows,'unified_vram':False,'native_audio':'upstream joint AV path; NOT_RUN on gfx900',
            'blockers':['No physical gfx900 PyTorch/ConvRot/attention/audio-VAE qualification exists.',
                        'Layer-sharding and bounded weight-streaming execution backends are not implemented.',
                        'Mixed BF16 conditioning and quantized kernel layouts require audited FP32/FP16 alternatives.',
                        'Model license eligibility requires independent operator review.'],
            'execution':'NOT_RUN','hardware_certification':'NOT_RUN'}


def workflow(spec):
    configuration(spec)
    graph=json.loads((HERE/'workflows/minimax_h3_native.api.json').read_text())
    graph['104']['inputs'].update(width=spec['width'],height=spec['height'],length=spec['frames'],prompt=spec['prompt'])
    graph['15']['inputs']['noise_seed']=spec['seed'];graph['9']['inputs']['steps']=spec['steps']
    graph['6']['inputs']['unet_name']=Path(CHECKPOINTS[spec['checkpoint']]).name
    # This avoids claiming NVFP4 arithmetic support on Vega; INT8 ConvRot itself
    # remains unqualified. No acceleration or cache plugin is inserted.
    graph['13']['inputs']['clip_name']='qwen3vl_32b_minimax_h3_int8_convrot.safetensors'
    return {'workflow':graph,'status':'IMPLEMENTED_UNVERIFIED','changes':['geometry/prompt/seed/steps/checkpoint parameters','explicit INT8 text checkpoint instead of NVFP4'],
            'upstream_source':[{'repository':r['repository'],'commit':r['commit']} for r in lock()['repositories']],'execution':'NOT_RUN','hardware_certification':'NOT_RUN'}
