"""Unified attended commissioning report and existing Stock-runner entry points.

Reports are observations, never a hardware-control authorization document.
"""
import argparse
import json
from pathlib import Path
import sys

from . import stock
from .qualify import host_identity
from .topology import discover as topology, relations
from compute.runtime import discover as runtimes

STAGES = [
 ('system',(),None,'Read DMI, CPU, OS, kernel and available memory.'),
 ('board',('system',),'board','Independently identify serial, manufacturing ID and observed PCB for each card.'),
 ('cooling_power',('board',),'power_cooling','Attend the system and inspect PSU, connectors and dedicated forced airflow.'),
 ('original_backup',('cooling_power',),'backup','Verify three distinct matching SPI reads and preserve the original archive.'),
 ('pcie_bar',('original_backup',),'pci','Bind observed PCI identity, BAR resources, root and NUMA topology.'),
 ('stock_driver',('pcie_bar',),'driver','Verify native Stock identity, AMDGPU, KFD and render permissions.'),
 ('vram_pattern',('stock_driver',),'vram','Run six checked patterns on an explicitly allocated 64MiB buffer under thermal supervision.'),
 ('native_hip',('vram_pattern',),'hip','Execute native gfx900 kernels and compare every recorded output.'),
 ('vulkan',('native_hip',),'vulkan','Execute the device-bound Vulkan numerical probe.'),
 ('opencl',('vulkan',),'opencl','Execute the explicitly selected OpenCL GPU numerical probe.'),
 ('blas',('opencl',),'blas','Compare rocBLAS and hipBLAS against deterministic CPU reference outputs.'),
 ('torch',('blas',),'torch','Run native PyTorch correctness with explicit PCI binding and no CPU fallback.'),
 ('sustained',('torch',),'thermal_30m','Complete progressive10s,60s,30m thermal/correctness stages.'),
 ('transfers',('sustained',),'transfers','Run the named HIP transfer job with hash-bound binary and exact device identity.'),
 ('single_inference',('sustained',),'inference','Run a supervised, device-bound small LLM and compare deterministic tokens.'),
 ('multi_device',('transfers',),None,'Independently qualify every card before concurrent workloads or RCCL.'),
 ('multi_distribution',('multi_device',),None,'Execute qualified multi-device transfers/collectives; model sharding is separately qualified.'),
 ('recovery_review',('sustained',),None,'Review fault/cleanup logs and physical recovery evidence; no reset or firmware write is automatic.'),
]


def stages_for(state, *, live=True, scope='operator_report'):
    rows=[];passed=set()
    for name,deps,source,procedure in STAGES:
        observation=state.get('passed',{}).get(source,{}) if source else {}
        raw='PASS' if name=='system' or (source in state.get('passed',{}) and set(observation)=={'file','sha256'}) else observation.get('status','NOT_TESTED')
        status=raw if raw in ('PASS','FAIL','BLOCKED','NOT_TESTED','UNSUPPORTED') else 'NOT_TESTED'
        if (source and source not in ('board','power_cooling','backup') and not live):status='BLOCKED'
        if any(dep not in passed for dep in deps):status='BLOCKED'
        if status=='PASS':passed.add(name)
        rows.append({'id':'VR-P7C-'+name,'stage':name,'prerequisites':list(deps),'status':status,
                     'source_stage':source,'source_scope':observation.get('scope'), 'procedure':procedure,
                     'success_criteria':'Named prerequisite evidence and exact device-bound source checks must pass.',
                     'failure_criteria':'Incorrect output, stale identity, missing monitoring, driver fault or failed cleanup.',
                     'recovery':'Stop owned load; preserve logs and originals; correct the cause and rerun affected prerequisites.',
                     'timeout_seconds':1830 if name=='sustained' else 180,
                     'evidence_required':'Original bound source attempts, output, environment versions and thermal/fault logs.',
                     'scope':scope})
    return {'board':state.get('board'),'serial':state.get('serial'),'stages':rows,
            'stock_baseline_complete':stock.plan(state)['stock_baseline_complete'],
            'live_stock_baseline_complete':live and stock.plan(state)['stock_baseline_complete'],
            'allocated_vram_test':'90–95% of available memory, subject to reserve; full HBM coverage requires physical validation',
            'physical_certification':'NOT_RUN'}


def report(board_paths=()):
    cards=[]
    for path in board_paths:
        state=stock.load(path)
        try:stock.selected_device(state);live=True;error=None
        except (ValueError,RuntimeError,OSError) as exc:live=False;error=str(exc)
        row=stages_for(state,live=live);row['live_identity_error']=error;row['state_directory']=str(path)
        cards.append(row)
    board_ids=[r['board'] for r in cards];serials=[r['serial'] for r in cards]
    if len(set(board_ids))!=len(cards) or len(set(serials))!=len(cards):raise ValueError('ambiguous duplicate physical board records')
    links=topology()
    return {'schema':1,'status':'BLOCKED' if not cards or any(not c['live_stock_baseline_complete'] for c in cards) else 'NOT_TESTED',
            'scope':'read_only_commissioning_observation','host':host_identity(),'runtime_matrix':runtimes(),
            'topology':{'devices':links,'relations':relations(links),'unified_vram':False},'boards':cards,
            'physical_certification':'NOT_RUN','control_authority':False,
            'reason':'Hardware commissioning and runtime-write authorization require their independent review.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    for name in ('discover','report'):
        p=commands.add_parser(name);p.add_argument('--board-state',type=Path,action='append',default=[]);p.add_argument('--output',type=Path)
    commands.add_parser('procedure')
    # Preserve all existing Stock entry points and fixed named workload controls.
    for name in ('init','inspect','backup','pci','driver','monitoring','run','plan','dual-plan'):
        p=commands.add_parser(name,add_help=False);p.add_argument('arguments',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if args.action not in ('discover','report','procedure'):
        sys.argv=['validation.stock',args.action,*args.arguments];return stock.main()
    try:
        if args.action=='procedure':result={'schema':1,'stages':stages_for({'passed':{}},live=False)['stages'],'hardware_certification':'NOT_RUN'}
        else:result=report(args.board_state)
        text=json.dumps(result,indent=2,allow_nan=False)+'\n'
        if getattr(args,'output',None):
            if args.output.is_symlink():raise ValueError('report output cannot be a symlink')
            with args.output.open('x') as handle:handle.write(text)
        print(text,end='')
    except (ValueError,KeyError,RuntimeError,OSError) as exc:parser.exit(2,f'Commissioning: {exc}\n')

if __name__=='__main__':raise SystemExit(main())
