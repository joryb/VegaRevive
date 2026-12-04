"""Validate native collector result contracts; imported JSON never certifies hardware."""
import argparse
import json
from pathlib import Path
import re
from control.stability import finite

LUID = re.compile(r"[0-9a-f]{8}:[0-9a-f]{8}")


def _adapter(value):
    if (not isinstance(value, dict) or not isinstance(value.get('name'), str)
            or not isinstance(value.get('luid'), str) or not LUID.fullmatch(value['luid'])):
        raise ValueError('Adapter identity is malformed')
    if type(value.get('software_adapter')) is not bool:
        raise ValueError('Adapter software status must be a boolean')
    for field in ('vendor_id', 'device_id', 'subsystem_id', 'revision', 'dedicated_vram_bytes',
                  'dedicated_system_bytes', 'shared_system_bytes'):
        if type(value.get(field)) is not int or not 0 <= value[field] < 2**64:
            raise ValueError(f'Invalid adapter field: {field}')
    for field in ('local_memory', 'nonlocal_memory'):
        budget = value.get(field)
        if budget is None:
            continue
        if not isinstance(budget, dict):
            raise ValueError('Adapter memory budget is malformed')
        for name in ('budget_bytes', 'current_usage_bytes', 'available_reservation_bytes', 'current_reservation_bytes'):
            if type(budget.get(name)) is not int or not 0 <= budget[name] < 2**64:
                raise ValueError('Adapter memory budget is invalid')


def validate(report, backend, *, luid=None, software_fixture=False, repeats=3, binary_sha256=None):
    if (not isinstance(report, dict) or backend not in ('inventory', 'd3d12', 'directml')
            or report.get('hardware_certification') != 'NOT_RUN' or report.get('status') not in ('PASS', 'FAIL', 'BLOCKED')):
        raise ValueError('Unsupported collector report or hardware certification claim')
    if binary_sha256 is not None and (not isinstance(binary_sha256, str) or not re.fullmatch(r'[a-f0-9]{64}', binary_sha256)
                                     or report.get('collector_binary_sha256') != binary_sha256):
        raise ValueError('Collector executable digest differs')
    if report['status'] != 'PASS':
        if not isinstance(report.get('error'), str) or not report['error']:
            raise ValueError('Failure report requires a reason')
        return {'status': report['status'], 'scope': 'imported_report_structure', 'hardware_certification': 'NOT_RUN'}
    if type(report.get('schema')) is not int or report['schema'] != 1:
        raise ValueError('Unsupported collector schema')
    if backend == 'inventory':
        if luid is not None or software_fixture:
            raise ValueError('Inventory has no execution selector')
        items = report.get('adapters')
        if report.get('scope') != 'dxgi_read_only_inventory' or not isinstance(items, list) or len(items) > 64:
            raise ValueError('Inventory scope or count differs')
        seen = set()
        for item in items:
            _adapter(item)
            if item['luid'] in seen:
                raise ValueError('Ambiguous adapter LUID')
            seen.add(item['luid'])
    else:
        if software_fixture == (luid is not None) or type(repeats) is not int or not 1 <= repeats <= 10:
            raise ValueError('Exactly one valid selector and a bounded repetition count are required')
        if (report.get('backend') != backend or report.get('precision') != 'FP32'
                or type(report.get('checked_elements_per_dispatch')) is not int or report['checked_elements_per_dispatch'] != 64
                or type(report.get('warmup_dispatches')) is not int or report['warmup_dispatches'] != 1
                or report.get('timing_scope') != 'host_dispatch_copy_readback_wait'):
            raise ValueError('Numerical workload or timing scope differs')
        _adapter(report.get('adapter'))
        if type(report.get('cpu_fallback')) is not bool:
            raise ValueError('CPU fallback must be an explicit boolean')
        if software_fixture:
            if (report.get('scope') != 'software_fixture' or report.get('evidence_class') != 'CPU_NUMERICAL_PASS'
                    or not report['cpu_fallback'] or not report['adapter']['software_adapter']):
                raise ValueError('Software fixture was represented as hardware')
        elif (not isinstance(luid, str) or not LUID.fullmatch(luid) or report.get('scope') != 'physical_gpu'
              or report.get('evidence_class') != 'GPU_NUMERICAL_PASS' or report['cpu_fallback']
              or report['adapter']['software_adapter'] or report['adapter']['luid'] != luid
              or report['adapter']['vendor_id'] != 0x1002 or report['adapter']['device_id'] not in (0x6860, 0x6861)):
            raise ValueError('Hardware execution identity or scope differs')
        values = report.get('repeated_ms')
        if (not isinstance(values, list) or len(values) != repeats
                or any(not finite(v) or v <= 0 for v in values)):
            raise ValueError('Invalid repeated timing measurements')
    return {'status': 'PASS', 'scope': 'imported_report_structure', 'original_scope': report['scope'],
            'evidence_class': 'STATIC_VERIFIED', 'hardware_certification': 'NOT_RUN'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--backend', choices=('inventory', 'd3d12', 'directml'), required=True)
    selector = parser.add_mutually_exclusive_group()
    selector.add_argument('--luid')
    selector.add_argument('--software-fixture', action='store_true')
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--binary-sha256')
    args = parser.parse_args()
    try:
        if args.report.is_symlink() or not args.report.is_file():
            raise ValueError('Regular collector report required')
        with args.report.open('rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError('Collector report exceeds 64 KiB')
        document = json.loads(raw.decode('utf-8-sig'))
        print(json.dumps(validate(document, args.backend, luid=args.luid, software_fixture=args.software_fixture,
                                  repeats=args.repeats, binary_sha256=args.binary_sha256), indent=2))
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f'Windows collector report: {exc}\n')


if __name__ == '__main__':
    main()
