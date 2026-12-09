"""Read-only per-card commissioning readiness and unapproved power previews.

Uses existing Stock evidence, thermal policies and PCIe placement. There is no
hardware executor, sensor synthesis or firmware/runtime-write path here.
"""
import argparse
import json
import os
from pathlib import Path

from control.access import accessible
from control.electrical import ElectricalBudget, EXPERIMENT_WATTS, preview
from control.sysfs import ControlError
from control.thermal import ThermalPolicy
from . import stock, topology

REQUIRED = (*stock.REQUIRED_STOCK, 'vram', 'transfers')
PROTOCOL = Path(__file__).resolve().parents[1]/'benchmarks/phase10/platform-protocol.json'


def readiness(states, devices, electrical_policy, *, live_errors=None, job=None):
    """Evaluate already validated Stock records; results never authorize writes."""
    live_errors = live_errors or {}
    count=len(states)
    if not 1<=count<=8 or len({s['board'] for s in states})!=count or len({s['serial'] for s in states})!=count:
        raise ControlError('one to eight distinct independent Stock board records required')
    bound = [s.get('binding') or {} for s in states]
    if any(not b.get('bdf') or not b.get('fingerprint') for b in bound):
        raise ControlError('all records require explicit live PCI identities')
    if any(len({b[k] for b in bound}) != count for k in ('bdf', 'fingerprint')):
        raise ControlError('duplicate physical Stock binding')
    fleet = {d['bdf']: d for d in devices}
    if len(fleet) != len(devices):raise ControlError('ambiguous observed PCI inventory')
    cards = []
    for state, binding in zip(states, bound):
        bdf = binding['bdf']; observed = fleet.get(bdf); reasons = []
        missing = [key for key in REQUIRED if key not in state['passed']]
        if missing:reasons.append('missing independent Stock stages: '+', '.join(missing))
        if bdf in live_errors:reasons.append(live_errors[bdf])
        if observed is None or observed.get('fingerprint') != binding['fingerprint']:
            reasons.append('live PCI identity missing or changed')
        elif not accessible(observed, hip=True):reasons.append('own live render/KFD access unavailable')
        try:
            ThermalPolicy.from_document((state.get('monitoring_policy') or {}).get('document'), state['board'], binding['fingerprint'])
        except ControlError as exc:reasons.append(str(exc))
        cards.append({'board': state['board'], 'serial': state['serial'], 'bdf': bdf,
                      'status': 'BLOCKED' if reasons else 'PREREQUISITES_PRESENT', 'reasons': reasons,
                      'observed_link_width': observed.get('link_width') if observed else None,
                      'observed_total_vram_bytes': observed.get('total_vram_bytes') if observed else None,
                      'stock_baseline_complete': stock.plan(state)['stock_baseline_complete']})
    selected=[fleet.get(b['bdf'],{}) for b in bound]
    topology_ready=all(type(d.get('link_width')) is int and 0<d['link_width']<=32 for d in selected)
    warnings=[{'bdf':d.get('bdf'),'reason':'narrow negotiated link; benchmark transfers before distributed workloads'}
              for d in selected if isinstance(d.get('link_width'),int) and d['link_width']<8]
    try:
        budget = ElectricalBudget(electrical_policy)
        electrical = budget.assess(devices);budget.bind_monitoring(states)
    except (ControlError, ValueError) as exc:
        electrical = {'status': 'BLOCKED', 'reason': str(exc)}
    good = topology_ready and electrical['status'] == 'PASS' and all(c['status'] == 'PREREQUISITES_PRESENT' for c in cards)
    result = {'schema': 1, 'status': 'PREREQUISITES_PRESENT' if good else 'BLOCKED',
              'scope': 'read-only commissioning preflight; not execution admission',
              'cards': cards, 'electrical': electrical,
              'topology_status': 'OBSERVED_TARGET' if topology_ready else 'BLOCKED',
              'target': {'cards':count,'nominal_vram_bytes_per_card':16*1024**3,
                         'nominal_distributed_vram_bytes':count*16*1024**3},
              'topology_warnings':warnings,
              'links': topology.relations(devices), 'unified_vram': False,
              'full_hbm_integrity': 'requires per-card scalable VRAM test evidence; allocated virtual buffers do not prove every physical cell',
              'live_thermal_preflight': 'performed again by attended queue before each workload',
              'physical_certification': 'NOT_RUN', 'gpu_execution': 'NOT_RUN', 'control_authority': False}
    if job is not None:
        result['placement'] = topology.choose(devices, {**job, 'electrical_budget': electrical_policy}) if good else {'status': 'BLOCKED', 'reason': 'three-card prerequisites are incomplete'}
    return result


def report(paths, policy, job=None):
    states = [stock.load(path) for path in paths];errors = {}
    for state in states:
        try:stock.selected_device(state)
        except (ValueError, ControlError, OSError) as exc:errors[(state.get('binding') or {}).get('bdf')] = str(exc)
    if job is not None:
        # Observed available host RAM replaces an old/offline configuration value.
        job = {**job, 'host_free_bytes': os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')}
    return readiness(states, topology.discover(), policy, live_errors=errors, job=job)


def prepare_benchmarks(selected, transfer_binary, library_dirs, output, rccl_binary=None):
    """Materialize existing queue manifests using actual operator-observed IDs."""
    from control.engine import validate
    if len(selected) != 3:raise ValueError('exactly three observed HIP index/BDF pairs required')
    devices = [{'hip_index': int(index), 'bdf': bdf} for index, bdf in selected]
    libraries = [str(p.absolute()) for p in library_dirs]
    if not libraries or any(not Path(p).is_dir() for p in libraries):
        raise ValueError('existing isolated runtime library directories required')
    protocol = stock.document(PROTOCOL)
    cases = []
    for case in protocol['cases']:
        binary = rccl_binary if case['kind'] == 'rccl' else transfer_binary
        if binary is None:continue
        binary = binary.absolute()
        if binary.is_symlink() or not binary.is_file():raise ValueError('regular native collector binary required')
        digest = stock.digest(binary,64*1024**2)
        groups = [[d] for d in devices] if case['selection'] == 'each-card' else (
            [[devices[i], devices[j]] for i,j in ((0,1),(0,2),(1,2))] if case['selection'] == 'each-pair' else [devices])
        for n, group in enumerate(groups):
            spec = {k: case[k] for k in ('kind','bytes','repeats','memory_bytes')}
            spec.update(id=case['id']+'-'+str(n), devices=group, binary=str(binary), sha256=digest, library_dirs=libraries)
            validate(spec);cases.append(spec)
    # Validate all inputs before creating output; neither binary is executed.
    output = output.absolute()
    stock.private_directory(output.parent)
    if output.exists() or output.is_symlink():raise ValueError('new benchmark manifest directory required')
    output.mkdir(mode=0o700)
    for spec in cases:
        with (output/(spec['id']+'.json')).open('x') as handle:json.dump(spec,handle,indent=2,allow_nan=False)
    result = {'schema': 1, 'status': 'PREPARED_NOT_RUN', 'protocol_sha256': stock.digest(PROTOCOL),
              'manifests': [spec['id']+'.json' for spec in cases], 'hardware_certification': 'NOT_RUN',
              'rccl': 'PREPARED_NOT_RUN' if rccl_binary else 'BLOCKED: no matching native RCCL collector supplied'}
    with (output/'preparation.json').open('x') as handle:json.dump(result,handle,indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('power-preview')
    p.add_argument('--card-watts', type=int, nargs='+')
    p.add_argument('--host-reserve-watts', type=int, required=True)
    p.add_argument('--host-budget-watts', type=int, required=True)
    p = sub.add_parser('report')
    p.add_argument('--board-state', action='append', type=Path, required=True)
    p.add_argument('--electrical-policy', type=Path, required=True)
    p.add_argument('--job', type=Path)
    p = sub.add_parser('prepare-benchmarks')
    p.add_argument('--device', action='append', nargs=2, required=True, metavar=('HIP_INDEX', 'BDF'))
    p.add_argument('--transfer-binary', type=Path, required=True)
    p.add_argument('--rccl-binary', type=Path)
    p.add_argument('--library-dir', action='append', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == 'power-preview':
            rows = [args.card_watts] if args.card_watts else [[w]*3 for w in EXPERIMENT_WATTS]
            result = {'schema': 1, 'status': 'PREVIEW_ONLY', 'research_targets_approved': False,
                      'previews': [preview(row, args.host_reserve_watts, args.host_budget_watts) for row in rows]}
        elif args.action == 'prepare-benchmarks':
            result = prepare_benchmarks(args.device,args.transfer_binary,args.library_dir,args.output,args.rccl_binary)
        else:
            result = report(args.board_state, stock.document(args.electrical_policy,64*1024), stock.document(args.job) if args.job else None)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, KeyError, ControlError, OSError) as exc:parser.exit(2, f'Platform readiness: {exc}\n')


if __name__ == '__main__':main()
