"""Structured offline editing and validation of Vega 10 PowerPlay 8.1."""

import argparse
import json
import re
from decimal import Decimal, DecimalException, localcontext
from hashlib import sha256
from pathlib import Path

from firmware.parser import RomError, analyze_rom
from firmware.parser.__main__ import read_rom
from firmware.parser.layouts import LINUX, SOURCES
from firmware.powerplay import powerplay

CLOCK_TABLES = frozenset(('gfxclk', 'mclk', 'socclk', 'dcefclk', 'pixclk', 'dispclk', 'phyclk'))
VOLTAGE_TABLES = frozenset(('vddc', 'vddmem', 'vddci'))
VOLTAGE_REFERENCES = {
    'voltage_index': 'vddc', 'vddc_index': 'vddc', 'soc_voltage_index': 'vddc',
    'mem_voltage_index': 'vddmem', 'vddci_index': 'vddci',
}
MULTIMEDIA_CLOCKS = frozenset(('dclk', 'vclk', 'eclk', 'pspclk'))
TOP_LEVEL = frozenset(('max_od_engine_clock', 'max_od_memory_clock', 'power_control_limit'))
FAN_FIELDS = frozenset(('acoustic_limit', 'throttling_rpm', 'multi_gpu_throttling_rpm',
                        'target_temperature', 'minimum_pwm_limit', 'start_temperature',
                        'stop_temperature', 'target_gfxclk', 'output_sensitivity', 'max_rpm',
                        'gain_edge', 'gain_hotspot', 'gain_liquid', 'gain_vr_vddc',
                        'gain_vr_mvdd', 'gain_plx', 'gain_hbm'))
POWER_FIELDS = frozenset(('socket_power_limit', 'battery_power_limit', 'small_power_limit'))
PLATFORM_FLAGS = {
    0x1: 'powerplay', 0x2: 'sbios_power_source', 0x4: 'hardware_dc', 0x8: 'baco',
    0x10: 'pcc_thermal_combine',
}
ENTRY = re.compile(r'entry\[(0|[1-9][0-9]{0,2})\]')
VOLTAGE_MODE = {0: 'avfs_interpolate', 1: 'avfs_worst_case', 2: 'static'}
PCI_GENERATIONS = {generation - 1: generation for generation in range(1, 4)}
VOLTAGE_HANDLER = LINUX + 'pm/powerplay/hwmgr/vega10_hwmgr.c'


def edit_rule(parts):
    if len(parts) == 1 and parts[0] in TOP_LEVEL:
        return 'overdrive_parameter', None
    if len(parts) == 2:
        table, name = parts
        if table == 'fan' and name in FAN_FIELDS:
            return 'fan_parameter', None
        if table == 'power_tune' and name in POWER_FIELDS:
            return 'power_tune_parameter', None
    if len(parts) != 3 or not ENTRY.fullmatch(parts[1]):
        return None, None
    table, _, name = parts
    if table in CLOCK_TABLES and name == 'clock':
        return 'frequency', None
    if table == 'multimedia' and name in MULTIMEDIA_CLOCKS:
        return 'frequency', None
    if table in VOLTAGE_TABLES and name == 'voltage_raw':
        return 'voltage_wire_encoding', None
    if name in VOLTAGE_REFERENCES:
        return 'voltage_lookup_index', VOLTAGE_REFERENCES[name]
    return None, None


def decoded_fields(raw, table):
    """Flatten explicit fields and retain the revision and wire encoding of each."""
    fields = {}
    lookup_sizes = {child['name']: child['fields'].get('entry_count', {}).get('value', 0)
                    for child in table['children'] if child['name'] in VOLTAGE_TABLES}

    def visit(region, path=(), revision=None):
        revision = region['fields'].get('revision', {}).get('value', revision)
        for name, field in region['fields'].items():
            parts = (*path, name)
            key = '/'.join(parts)
            kind, target = edit_rule(parts)
            length = field['size']
            offset = field['offset']
            legal_range = [0, 2 ** (length * 8) - 1] if type(field['value']) is int else None
            dependencies = list(field['dependencies'])
            if target:
                count = lookup_sizes.get(target, 0)
                legal_range = [0, count - 1] if count else None
                dependencies.append(f'{target} voltage lookup table')
            elif kind == 'frequency':
                dependencies.append('nondecreasing DPM clock order')
            elif kind in ('fan_parameter', 'power_tune_parameter', 'overdrive_parameter'):
                dependencies.append('physical-board calibration and firmware policy')
            interpreted = field['value']
            unit = field['unit']
            driver = SOURCES['ppt_driver']
            if kind == 'voltage_wire_encoding':
                driver = VOLTAGE_HANDLER
                dependencies.append('board AVFS and leakage-voltage resolution')
                if field['value'] >= 0xff00:
                    interpreted = ('virtual leakage voltage ID' if 0xff01 <= field['value'] <= 0xff08
                                   else 'UNKNOWN')
                    kind = None
                elif parts[0] in ('vddc', 'vddmem'):
                    unit = 'mV'
            if key == 'platform_caps':
                interpreted = {'flags': [label for bit, label in PLATFORM_FLAGS.items() if field['value'] & bit],
                               'unknown_bitmask': field['value'] & ~sum(PLATFORM_FLAGS)}
            elif key in ('fan/fan_parameters', 'thermal_controller/fan_parameters'):
                interpreted = {'tachometer_pulses_per_revolution': field['value'] & 0x0f,
                               'no_fan_flag': bool(field['value'] & 0x80),
                               'unknown_bitmask': field['value'] & 0x70}
            elif len(parts) == 1 and name.endswith('_voltage_mode'):
                interpreted = VOLTAGE_MODE.get(field['value'], 'UNKNOWN')
            elif key == 'fan/minimum_pwm_limit' or key == 'power_control_limit':
                unit = '%'
            elif key in ('fan/fan_min_rpm_raw', 'fan/fan_max_rpm_raw'):
                interpreted = field['value'] * 100
                unit = '100RPM'
            elif parts[0] == 'pcie' and name == 'generation_raw':
                interpreted = PCI_GENERATIONS.get(field['value'], 'UNKNOWN')
            fields[key] = {
                **field, 'length': length, 'endianness': 'little', 'raw_hex': raw[offset:offset + length].hex(),
                'raw_value': field['value'], 'interpreted_value': interpreted,
                'legal_encoding_range': legal_range, 'field_class': kind, 'revision': revision,
                'atom_revision': table['revision'], 'driver_reference': driver,
                'dependencies': dependencies, 'hardware_operating_range': None, 'unit': unit,
                'offline_editable': kind is not None and legal_range is not None,
            }
        for child in region['children']:
            visit(child, (*path, child['name']), revision)

    visit(table, revision=table['fields']['table_revision']['value'])
    return fields


def inspect(raw):
    """Return Phase 3 field metadata without changing Phase 2 report encoding."""
    report = analyze_rom(raw)
    table = powerplay(report)
    return {'schema_version': 1, 'source_sha256': report['sha256'],
            'atom_revision': table['revision'], 'offset': table['offset'], 'length': table['size'],
            'hardware_operating_limits': 'UNVERIFIED',
            'subtables': {row['name']: {'offset': row['offset'], 'length': row['size'],
                          'revision': row['fields']['revision']['value'],
                          'opaque': len(row['fields']) == 1}
                          for row in table['children']},
            'fields': decoded_fields(raw, table)}


def proposed_raw(edit, field):
    value, unit = edit['value'], edit.get('unit', 'raw')
    if unit == 'raw':
        if type(value) is not int:
            raise RomError('raw proposal requires an integer')
        return value
    if unit == field['unit'] and type(value) is int:
        return value
    if field['unit'] == '10kHz' and unit == 'MHz' and type(value) in (int, str):
        if len(str(value)) > 32:
            raise RomError('frequency conversion input is too long')
        try:
            with localcontext() as ctx:
                ctx.prec = 40
                scaled = Decimal(value) * 100
            if scaled.is_finite() and 0 < scaled <= 2**32 - 1 and scaled == scaled.to_integral_value():
                return int(scaled)
        except DecimalException:
            pass
    raise RomError('value is not exactly representable in the requested field unit')


def validate_relationships(fields, changed_paths):
    domains = {path.split('/')[0] for path in changed_paths if fields[path]['field_class'] == 'frequency'}
    modified_voltage_tables = {path.split('/')[0] for path in changed_paths
                               if fields[path]['field_class'] == 'voltage_wire_encoding'}
    for domain in sorted(domains):
        columns = MULTIMEDIA_CLOCKS if domain == 'multimedia' else {'clock'}
        for column in sorted(columns):
            sequence = [(int(parts[1][6:-1]), field['raw_value']) for path, field in fields.items()
                        if len(parts := path.split('/')) == 3 and parts[0] == domain and parts[2] == column]
            values = [value for _, value in sorted(sequence)]
            if any(first > second for first, second in zip(values, values[1:])):
                raise RomError(f'{domain}/{column}: edited DPM clock sequence is out of order')
    for path, field in fields.items():
        if path in changed_paths and field['field_class'] == 'frequency' and field['raw_value'] == 0:
            raise RomError(f'{path}: edited clock cannot be zero')
        if field['field_class'] != 'voltage_lookup_index':
            continue
        target = VOLTAGE_REFERENCES[path.rsplit('/', 1)[1]]
        if path in changed_paths or path.split('/')[0] in domains or target in modified_voltage_tables:
            bounds = field['legal_encoding_range']
            if bounds is None or not bounds[0] <= field['raw_value'] <= bounds[1]:
                raise RomError(f'{path}: invalid {target} lookup index')
    if {'fan/start_temperature', 'fan/stop_temperature'} & changed_paths:
        if fields['fan/stop_temperature']['raw_value'] > fields['fan/start_temperature']['raw_value']:
            raise RomError('fan stop temperature exceeds start temperature')
    if ('fan/minimum_pwm_limit' in changed_paths
            and fields['fan/minimum_pwm_limit']['raw_value'] > 100):
        raise RomError('fan minimum PWM exceeds 100 percent')


def input_report(raw, request):
    if (not isinstance(request, dict) or set(request) != {'source_sha256', 'atom_revision', 'edits'}
            or type(request['atom_revision']) is not list or request['atom_revision'] != [8, 1]
            or any(type(value) is not int for value in request['atom_revision'])
            or not isinstance(request['edits'], list) or not 1 <= len(request['edits']) <= 1024):
        raise RomError('expected source_sha256, atom_revision [8, 1] and 1 to 1024 edits')
    if request['source_sha256'] != sha256(raw).hexdigest():
        raise RomError('source ROM SHA-256 mismatch')
    report = analyze_rom(raw)
    if not report['pci_images'][0].get('checksum', {}).get('valid'):
        raise RomError('source legacy checksum is invalid')
    if report['psp'] and not report['psp']['checksum']['valid']:
        raise RomError('source PSP directory checksum is invalid')
    return report


def protect_span(report, table, offset, length):
    atom = report['atom']
    regions = [atom['header'], atom['data_directory']]
    if 'command_directory' in atom:
        regions.append(atom['command_directory'])
    regions.extend(atom.get('command_tables', []))
    regions.extend(row for row in atom['data_tables'] if row is not table)
    psp = report['psp']
    if psp:
        regions.append(psp['directory'])
        for entry in psp['payloads']:
            payload = entry.get('payload')
            if not payload:
                continue
            # The enclosing legacy-ROM span is separately identified by the
            # parser. Its authentication status remains unverified.
            if entry['entry_type'] != 4 or 'header_magic' in payload['fields']:
                regions.append(payload)
    if any(offset < row['offset'] + row['size'] and row['offset'] < offset + length for row in regions):
        raise RomError('PowerPlay table overlaps another ATOM structure or PSP payload')
    image = report['pci_images'][0]
    if any(offset < row['offset'] + row['size'] and row['offset'] < offset + length
           for row in image['children']):
        raise RomError('PowerPlay table overlaps PCI metadata')


def plan_edit(raw, request):
    """Generate an exact reversible byte manifest. Modified ROM bytes are never returned."""
    report = input_report(raw, request)
    table = powerplay(report)
    protect_span(report, table, table['offset'], table['size'])
    fields = decoded_fields(raw, table)
    pending = bytearray(raw)
    edited = {}
    edited_bytes = set()
    for edit in request['edits']:
        if (not isinstance(edit, dict) or not {'path', 'expected_raw', 'value'} <= edit.keys()
                or edit.keys() - {'path', 'expected_raw', 'value', 'unit'} or not isinstance(edit['path'], str)
                or not isinstance(edit.get('unit', 'raw'), str)):
            raise RomError('each edit requires path, expected_raw and value, with optional unit')
        path = edit['path']
        field = fields.get(path)
        if not field or not field['offline_editable']:
            raise RomError(f'{path}: field is missing or has no offline edit policy')
        if path in edited:
            raise RomError(f'{path}: duplicate field')
        old = edit['expected_raw']
        if type(old) is not int or old != field['raw_value']:
            raise RomError(f'{path}: expected original value does not match ROM')
        new = proposed_raw(edit, field)
        low, high = field['legal_encoding_range']
        if not low <= new <= high or new == old:
            raise RomError(f'{path}: proposed encoding is unchanged or out of range')
        if field['field_class'] == 'voltage_wire_encoding' and not 0 < new < 0xff00:
            raise RomError(f'{path}: proposed voltage is zero or overlaps reserved encodings')
        offset, length = field['offset'], field['length']
        if offset + length > report['pci_images'][0]['checksum']['size']:
            raise RomError('proposed change exceeds legacy checksum span')
        affected = set(range(offset, offset + length))
        if edited_bytes & affected:
            raise RomError(f'{path}: overlapping fields')
        edited_bytes |= affected
        pending[offset:offset + length] = new.to_bytes(length, 'little')
        edited[path] = {**field, 'path': path, 'proposed_value': new,
                        'validation_status': 'ENCODING_VERIFIED', 'hardware_validation': 'NOT_RUN'}

    candidate_report = analyze_rom(pending)
    candidate_table = powerplay(candidate_report)
    actual = decoded_fields(pending, candidate_table)
    if actual.keys() != fields.keys():
        raise RomError('reparsed field inventory changed')
    for path, field in fields.items():
        offset, length, revision = (field[key] for key in ('offset', 'length', 'revision'))
        expected = edited[path]['proposed_value'] if path in edited else field['raw_value']
        if (actual[path]['offset'], actual[path]['length'], actual[path]['revision'], actual[path]['raw_value']) != (
                offset, length, revision, expected):
            raise RomError(f'{path}: reparse differs from expected structure or value')
    validate_relationships(actual, set(edited))
    changes = [{'offset': offset, 'before': raw[offset], 'after': pending[offset]}
               for offset in sorted(edited_bytes) if raw[offset] != pending[offset]]
    reverse = [{'offset': row['offset'], 'before': row['after'], 'after': row['before']}
               for row in reversed(changes)]
    checksum = sum(row['after'] - row['before'] for row in changes) % 256
    if candidate_report['pci_images'][0]['checksum']['value'] != checksum:
        raise RomError('legacy checksum delta failed to reconcile')
    if candidate_report['psp'] and not candidate_report['psp']['checksum']['valid']:
        raise RomError('PSP directory checksum changed')
    for row in reverse:
        pending[row['offset']] = row['after']
    if pending != raw:
        raise RomError('reverse edit did not reproduce the exact original input')
    return {'schema_version': 1, 'source_sha256': report['sha256'], 'atom_revision': table['revision'],
            'status': 'EXPERIMENTAL', 'flashable': False, 'fields': [edited[path] for path in sorted(edited)],
            'changes': changes, 'reverse': reverse, 'structural_reparse': 'PASS', 'reverse_round_trip': 'PASS',
            'integrity': {'source_checksum_sum8': 0, 'preview_checksum_sum8': checksum,
                          'legacy_sum8_compensation': (-checksum) % 256,
                          'checksum_compensation_applied': False,
                          'signature_verification': 'NOT_RUN'},
            'hardware_operating_ranges': 'UNVERIFIED'}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RomError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('--request', type=Path, help='JSON edit request. Omit to list the decoded fields.')
    args = parser.parse_args()
    try:
        raw, _ = read_rom(args.rom)
        if args.request is None:
            result = inspect(raw)
        else:
            with args.request.open('rb') as request_file:
                request_data = request_file.read(262145)
            if len(request_data) > 262144:
                raise RomError('edit request exceeds 256 KiB')
            result = plan_edit(raw, json.loads(request_data, object_pairs_hook=unique_keys))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f'PowerPlay document error: {exc}\n')
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
