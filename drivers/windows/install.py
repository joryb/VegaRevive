"""Install an original, revision-matched AMD driver on one live MI25."""

import ctypes
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from .acquire import fetch
from .package import digest, extracted, safe_member
from .qualification import captured, known

ROOT = Path(__file__).resolve().parents[2]
MI25 = re.compile(r'^PCI\\VEN_1002&DEV_6860&[^\\]*\bREV_([0-9A-F]{2})(?:&[^\\]*)?\\[^\\]+$', re.I)


def choose_device(intake, requested=None):
    rows = [row for row in intake['devices'] if MI25.fullmatch(row.get('instance_id', ''))]
    if requested is not None:
        rows = [row for row in rows if row['instance_id'].casefold() == requested.casefold()]
    if not rows:
        raise ValueError('no present native PCI 1002:6860 MI25 with a captured hardware revision')
    if len(rows) != 1:
        raise ValueError('multiple native MI25 devices present; select --instance-id ' +
                         ' or '.join(repr(row['instance_id']) for row in rows))
    device = rows[0]
    identity, target = captured(intake, device['instance_id'])
    revision = MI25.fullmatch(device['instance_id'])[1].upper()
    revision_suffix = '&REV_' + revision
    if device.get('revision_id') != revision or not any(
        identifier.upper().startswith('PCI\\VEN_1002&DEV_6860&') and
        identifier.upper().endswith(revision_suffix) for identifier in identity['hardware_ids']
    ):
        raise ValueError('MI25 revision could not be corroborated by the ordered Windows HardwareIds')
    if (target['architecture'], target['major'], target['minor']) != ('amd64', 10, 0):
        raise ValueError('Windows 10, Windows 11 or corresponding x64 Server build required')
    return device, identity, target


def candidate_for(identity, target, revision):
    for candidate in known(identity, target)['candidates']:
        if candidate['id'] not in ('enterprise-19q1-1', 'pro-server-17q4'):
            continue
        matches = [match for match in candidate['matches'] if
                   match['matched_id'].startswith('PCI\\VEN_1002&DEV_6860&') and
                   match['matched_id'].endswith('&REV_' + revision) and
                   match['signature']['status'] == 'PRIOR_OBSERVATION_BOUND']
        if matches:
            return candidate, matches
    raise ValueError(f'no reviewed original AMD package matches MI25 REV_{revision} on the captured Windows target')


def system_tool(provided, choices, label):
    if provided is not None and not provided.is_absolute():
        raise ValueError(f'use an absolute path for {label}')
    for path in [provided] if provided is not None else choices:
        if path.is_file() and not path.is_symlink() and path.suffix.lower() == '.exe':
            return path.resolve(strict=True)
    raise ValueError(f'{label} is required; pass its absolute executable path')


def powershell(script, args, output, timeout):
    executable = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(executable), '-NoProfile', '-NonInteractive', '-File',
                             str(ROOT / 'windows' / script), *args, '-OutputPath', str(output)],
                            capture_output=True, text=True, errors='replace', timeout=timeout)
    if result.returncode or not output.is_file():
        raise ValueError(f'{script} failed: {(result.stderr or result.stdout)[-3000:]}')
    return json.loads(output.read_text(encoding='utf-8-sig'))


def verify_catalog(proof, inf_hash, catalog_hash):
    return (proof.get('scope') == 'windows_kernel_policy_catalog_verification'
            and proof.get('inf_sha256') == inf_hash and proof.get('catalog_sha256') == catalog_hash
            and proof['inf_catalog_membership']['exit_code'] == 0
            and proof['catalog_kernel_policy']['exit_code'] == 0
            and proof['authenticode']['status'] == 'Valid')


def verified_infs(root, matches, sign_tool, evidence, rejected):
    files = {path.relative_to(root).as_posix().casefold(): path for path in root.rglob('*') if path.is_file()}
    grouped = {}
    for match in matches:
        name = safe_member(match['inf']).casefold()
        grouped.setdefault(name, []).append(match)
    for index, (name, rows) in enumerate(grouped.items()):
        inf = files[name]
        inf_hash = rows[0]['inf_sha256']
        if digest(inf) != inf_hash:
            raise ValueError(f'INF differs from original reviewed contents: {inf.name}')
        pins = {item['catalog_sha256'] for row in rows for item in row['signature']['observations']}
        # Keep the INF and its catalog siblings together for the driver store.
        catalogs = [path for path in inf.parent.iterdir() if path.suffix.lower() == '.cat' and digest(path) in pins]
        if len(catalogs) != 1:
            raise ValueError(f'expected one original catalog for {inf.name}')
        catalog = catalogs[0]
        output = evidence / f'catalog-{index}.json'
        try:
            proof = powershell('catalog-verify.ps1', ['-InfPath', str(inf), '-CatalogPath', str(catalog),
                                                    '-SignTool', str(sign_tool)], output, 45)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            rejected.append({'inf': inf.name, 'reason': str(error)})
            continue
        if not verify_catalog(proof, inf_hash, digest(catalog)):
            rejected.append({'inf': inf.name, 'reason': 'current Windows kernel signature or catalog membership failed'})
            continue
        allowed = {(row['install_section'].casefold(), row['matched_id']) for row in rows}
        yield inf, inf_hash, allowed


def require_administrator():
    if os.name != 'nt' or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise OSError('run this installer on the target with native 64-bit Windows Python')
    if not ctypes.WinDLL('shell32.dll').IsUserAnAdmin():
        raise OSError('open an Administrator terminal before running the installer')


def save_journal(journal, report):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=journal.parent, delete=False) as stream:
        pending = Path(stream.name)
        json.dump(report, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    pending.replace(journal)


def install(cache, output, *, instance=None, extractor=None, signtool=None, replace=False):
    require_administrator()
    from .pnp import Pnp

    program_files = Path(os.environ['ProgramFiles'])
    kits = Path(os.environ.get('ProgramFiles(x86)', str(program_files))) / 'Windows Kits/10/bin'
    extractor = system_tool(extractor, [program_files / '7-Zip/7z.exe'], '7-Zip')
    signtool = system_tool(signtool, sorted(kits.glob('*/x64/signtool.exe'), reverse=True), 'Windows SDK SignTool')
    output = output.absolute()
    output.mkdir(parents=True, exist_ok=False)
    journal = output / 'installation.json'
    report = {'status': 'STARTED', 'step': 'intake', 'mi25_gpu_execution': 'BLOCKED_PENDING_PHYSICAL_VALIDATION',
              'reboot_required': False, 'published_inf': None}

    def checkpoint(step):
        report['step'] = step
        save_journal(journal, report)

    try:
        checkpoint('intake')
        args = ['-InstanceId', instance] if instance else []
        device, identity, target = choose_device(powershell('qualify-driver.ps1', args, output / 'before.json', 45), instance)
        instance = device['instance_id']
        pnp = Pnp()
        before = pnp.status(instance)
        prior_inf = device['properties'].get('DEVPKEY_Device_DriverInfPath') or ''
        report.update(instance_id=instance, revision=device['revision_id'], prior_inf=prior_inf,
                      prior_version=device['properties'].get('DEVPKEY_Device_DriverVersion'), before=before)
        candidate, matches = candidate_for(identity, target, device['revision_id'])
        report.update(package_id=candidate['id'], package_sha256=candidate['package_sha256'])
        checkpoint('acquire')
        archive = fetch(candidate['id'], cache)
        checkpoint('verify')
        with extracted(archive, extractor, display_package=True) as root:
            if digest(archive) != candidate['package_sha256']:
                raise ValueError('AMD archive changed during extraction')
            usable = []
            rejected = []
            for inf, inf_hash, allowed in verified_infs(root, matches, signtool, output, rejected):
                try:
                    driver = pnp.probe(instance, inf, allowed, inf_hash)
                except (ValueError, OSError) as error:
                    rejected.append({'inf': inf.name, 'reason': str(error)})
                    continue
                usable.append((driver, inf, inf_hash, allowed))
            report['windows_rejected_candidates'] = rejected
            if not usable:
                raise ValueError('Windows found no eligible signed driver for the selected native revision')
            driver, inf, inf_hash, allowed = min(usable, key=lambda row: (row[0]['rank'], row[1].name.casefold()))
            report.update(driver=driver, selected_inf=inf.name, inf_sha256=inf_hash)
            windows_inf = Path(os.environ['SystemRoot']) / 'INF'
            if before['started'] and not prior_inf:
                raise ValueError('the live device has started but Windows did not report its installed INF')
            if re.fullmatch(r'oem\d+\.inf', prior_inf, re.I) and before['started'] and not before['problem_code']:
                if digest(windows_inf / prior_inf) == inf_hash and report['prior_version'] == driver['version']:
                    report.update(status='ALREADY_INSTALLED', published_inf=prior_inf)
                    checkpoint('complete')
                    return report
                if not replace:
                    raise ValueError('a working OEM driver is installed; use --replace-working-driver to replace it')
            checkpoint('stage')
            published = pnp.stage(inf, inf_hash)
            report['published_inf'] = published.name
            checkpoint('install')
            current, current_ids, current_target = choose_device(
                powershell('qualify-driver.ps1', ['-InstanceId', instance], output / 'preinstall.json', 45), instance)
            if (current_ids != identity or current_target != target or current['subsystem_id'] != device['subsystem_id']
                    or current['properties'].get('DEVPKEY_Device_DriverInfPath') !=
                       device['properties'].get('DEVPKEY_Device_DriverInfPath')):
                raise ValueError('MI25 identity or active driver changed after package verification')
            outcome = pnp.install(instance, published, allowed, inf_hash, before['devinst'])
            report.update(installation=outcome, reboot_required=outcome['reboot_required'])
            checkpoint('verify_start')
        if report['reboot_required']:
            report['status'] = 'REBOOT_REQUIRED'
        else:
            for _ in range(20):
                after_status = pnp.status(instance)
                if after_status['started'] or after_status['problem_code']:
                    break
                time.sleep(0.5)
            after, _, _ = choose_device(powershell('qualify-driver.ps1', ['-InstanceId', instance],
                                                  output / 'after.json', 45), instance)
            report['after'] = after_status
            current_inf = after['properties'].get('DEVPKEY_Device_DriverInfPath') or ''
            current_version = after['properties'].get('DEVPKEY_Device_DriverVersion')
            if (current_inf.casefold() != published.name.casefold() or current_version != driver['version']
                    or not after_status['started'] or after_status['problem_code']):
                raise ValueError(f'package did not start on the target. Active INF {current_inf!r}, '
                                 f'version {current_version!r}, Device Manager code {after_status["problem_code"]}')
            report['status'] = 'DRIVER_STARTED'
        checkpoint('complete')
        return report
    except (KeyError, TypeError, OSError, ValueError, subprocess.SubprocessError) as error:
        report.update(status='FAIL', error=str(error))
        checkpoint(report['step'])
        raise ValueError(f'{error} (installation state: {journal})') from error


def uninstall(installation, output):
    require_administrator()
    from .pnp import Pnp

    if installation.is_symlink() or not installation.is_file() or installation.stat().st_size > 1024**2:
        raise ValueError('select the original installation.json from VegaRevive')
    installed = json.loads(installation.read_text(encoding='utf-8'))
    instance, published = installed['instance_id'], installed['published_inf']
    if (not MI25.fullmatch(instance) or not re.fullmatch(r'oem\d+\.inf', published, re.I)
            or installed.get('status') == 'ALREADY_INSTALLED'
            or installed['prior_inf'].casefold() == published.casefold()):
        raise ValueError('this journal did not install a driver on a native MI25')
    output = output.absolute()
    output.mkdir(parents=True, exist_ok=False)
    journal = output / 'uninstall.json'
    record = {'status': 'STARTED', 'instance_id': instance, 'published_inf': published}
    save_journal(journal, record)
    try:
        device, identity, target = choose_device(
            powershell('qualify-driver.ps1', ['-InstanceId', instance], output / 'before.json', 45), instance)
        active = device['properties']
        candidate, matches = candidate_for(identity, target, device['revision_id'])
        inf = Path(os.environ['SystemRoot']) / 'INF' / published
        if (candidate['package_sha256'] != installed['package_sha256']
                or installed['inf_sha256'] not in {match['inf_sha256'] for match in matches}
                or digest(inf) != installed['inf_sha256']
                or (active.get('DEVPKEY_Device_DriverInfPath') or '').casefold() != published.casefold()
                or active.get('DEVPKEY_Device_DriverVersion') != installed['driver']['version']):
            raise ValueError('current device or driver differs from the journal; nothing was removed')

        pnp = Pnp()
        record['before'] = pnp.status(instance)
        save_journal(journal, record)
        prior_inf = installed['prior_inf']
        reboot = pnp.restore(instance, record['before']['devinst'], previously_unbound=not prior_inf)
        record.update(status='REBOOT_REQUIRED' if reboot else 'VERIFYING', reboot_required=reboot, prior_inf=prior_inf)
        save_journal(journal, record)
        if not reboot:
            after, _, _ = choose_device(
                powershell('qualify-driver.ps1', ['-InstanceId', instance], output / 'after.json', 45), instance)
            props = after['properties']
            record['after'] = pnp.status(instance)
            if (props.get('DEVPKEY_Device_DriverInfPath') or '').casefold() != prior_inf.casefold():
                raise ValueError('the active INF after removal differs from the pre-installation driver')
            if prior_inf and (props.get('DEVPKEY_Device_DriverVersion') != installed['prior_version']
                              or record['after']['problem_code']):
                raise ValueError('the restored driver version or device status could not be verified')
            record['status'] = 'DRIVER_RESTORED' if prior_inf else 'DRIVER_DETACHED'
        save_journal(journal, record)
        return record
    except (KeyError, TypeError, OSError, ValueError, subprocess.SubprocessError) as error:
        record.update(status='FAIL', error=str(error))
        save_journal(journal, record)
        raise ValueError(f'{error} (driver removal state: {journal})') from error
