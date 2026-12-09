"""Thin bindings for a single-device Windows SetupAPI installation."""

import ctypes as C
from contextlib import contextmanager
import os
from pathlib import Path

from .package import digest

DWORD = C.c_uint32
BOOL = C.c_int32
HANDLE = C.c_void_p
WCHAR = C.c_wchar
P = C.POINTER
MAX_PATH = 260
SPDIT_COMPATDRIVER = 2
ERROR_NO_MORE_ITEMS = 259


class Device(C.Structure):
    _fields_ = [('size', DWORD), ('class_guid', C.c_ubyte * 16), ('devinst', DWORD),
                ('reserved', C.c_size_t)]


class DeviceParameters(C.Structure):
    _fields_ = [('size', DWORD), ('flags', DWORD), ('flags_ex', DWORD), ('parent', HANDLE),
                ('callback', HANDLE), ('callback_context', HANDLE), ('file_queue', HANDLE),
                ('class_reserved', C.c_size_t), ('reserved', DWORD), ('path', WCHAR * MAX_PATH)]


class Driver(C.Structure):
    _fields_ = [('size', DWORD), ('type', DWORD), ('reserved', C.c_size_t),
                ('description', WCHAR * 256), ('manufacturer', WCHAR * 256),
                ('provider', WCHAR * 256), ('date', DWORD * 2), ('version', C.c_uint64)]


class DriverDetail(C.Structure):
    _fields_ = [('size', DWORD), ('date', DWORD * 2), ('compatible_offset', DWORD),
                ('compatible_length', DWORD), ('reserved', C.c_size_t), ('section', WCHAR * 256),
                ('inf', WCHAR * MAX_PATH), ('description', WCHAR * 256), ('ids', WCHAR * 1)]


class DriverParameters(C.Structure):
    _fields_ = [('size', DWORD), ('rank', DWORD), ('flags', DWORD),
                ('reserved', C.c_size_t), ('reserved2', DWORD)]


def sized(kind):
    value = kind()
    value.size = C.sizeof(kind)
    return value


def api(library, name, result, *arguments):
    call = getattr(library, name)
    call.restype = result
    call.argtypes = arguments
    return call


def checked(call, *args):
    if not call(*args):
        error = C.get_last_error()
        raise OSError(error, f'{call.__name__}: {C.FormatError(error).strip()}')


class Pnp:
    def __init__(self):
        if os.name != 'nt' or C.sizeof(HANDLE) != 8:
            raise OSError('native 64-bit Windows Python required')
        setup = C.WinDLL('setupapi.dll', use_last_error=True)
        cm = C.WinDLL('cfgmgr32.dll', use_last_error=True)
        newdev = C.WinDLL('newdev.dll', use_last_error=True)
        self.create_list = api(setup, 'SetupDiCreateDeviceInfoList', HANDLE, HANDLE, HANDLE)
        self.destroy_list = api(setup, 'SetupDiDestroyDeviceInfoList', BOOL, HANDLE)
        self.open_device = api(setup, 'SetupDiOpenDeviceInfoW', BOOL, HANDLE, C.c_wchar_p, HANDLE, DWORD, P(Device))
        self.get_device_parameters = api(setup, 'SetupDiGetDeviceInstallParamsW', BOOL, HANDLE, P(Device), P(DeviceParameters))
        self.set_device_parameters = api(setup, 'SetupDiSetDeviceInstallParamsW', BOOL, HANDLE, P(Device), P(DeviceParameters))
        self.build_list = api(setup, 'SetupDiBuildDriverInfoList', BOOL, HANDLE, P(Device), DWORD)
        self.enum = api(setup, 'SetupDiEnumDriverInfoW', BOOL, HANDLE, P(Device), DWORD, DWORD, P(Driver))
        self.detail = api(setup, 'SetupDiGetDriverInfoDetailW', BOOL, HANDLE, P(Device), P(Driver), HANDLE, DWORD, P(DWORD))
        self.parameters = api(setup, 'SetupDiGetDriverInstallParamsW', BOOL, HANDLE, P(Device), P(Driver), P(DriverParameters))
        self.copy_inf = api(setup, 'SetupCopyOEMInfW', BOOL, C.c_wchar_p, C.c_wchar_p, DWORD, DWORD,
                            P(WCHAR), DWORD, P(DWORD), HANDLE)
        self.install_device = api(newdev, 'DiInstallDevice', BOOL, HANDLE, HANDLE, P(Device), P(Driver), DWORD, P(BOOL))
        self.rollback_driver = api(newdev, 'DiRollbackDriver', BOOL, HANDLE, P(Device), HANDLE, DWORD, P(BOOL))
        self.locate = api(cm, 'CM_Locate_DevNodeW', DWORD, P(DWORD), C.c_wchar_p, DWORD)
        self.node_status = api(cm, 'CM_Get_DevNode_Status', DWORD, P(DWORD), P(DWORD), DWORD, DWORD)

    def status(self, instance):
        node, flags, problem = DWORD(), DWORD(), DWORD()
        error = self.locate(C.byref(node), instance, 0)  # Present nodes only.
        if error:
            raise OSError(error, 'CM_Locate_DevNodeW could not find the live device')
        error = self.node_status(C.byref(flags), C.byref(problem), node, 0)
        if error:
            raise OSError(error, 'CM_Get_DevNode_Status failed')
        return {'devinst': node.value, 'started': bool(flags.value & 0x8), 'problem_code': problem.value}

    @contextmanager
    def device(self, instance):
        present = self.status(instance)
        handle = self.create_list(None, None)
        if not handle or handle == HANDLE(-1).value:
            raise C.WinError(C.get_last_error())
        try:
            device = sized(Device)
            checked(self.open_device, handle, instance, None, 0, C.byref(device))
            if device.devinst != present['devinst']:
                raise ValueError('Windows device identity changed during setup')
            yield handle, device
        finally:
            self.destroy_list(handle)

    def matching(self, handle, device, inf, allowed, inf_hash):
        params = sized(DeviceParameters)
        if len(str(inf)) >= MAX_PATH:
            raise ValueError('use a shorter cache path for Windows SetupAPI')
        checked(self.get_device_parameters, handle, C.byref(device), C.byref(params))
        params.flags |= 0x10000  # DI_ENUMSINGLEINF
        params.flags_ex |= 0x800  # DI_FLAGSEX_ALLOWEXCLUDEDDRVS
        params.path = str(inf)
        checked(self.set_device_parameters, handle, C.byref(device), C.byref(params))
        checked(self.build_list, handle, C.byref(device), SPDIT_COMPATDRIVER)
        candidates = []
        for index in range(128):
            driver = sized(Driver)
            if not self.enum(handle, C.byref(device), SPDIT_COMPATDRIVER, index, C.byref(driver)):
                if C.get_last_error() != ERROR_NO_MORE_ITEMS:
                    raise C.WinError(C.get_last_error())
                break
            buffer = C.create_string_buffer(16 * 1024)
            info = DriverDetail.from_buffer(buffer)
            info.size = C.sizeof(DriverDetail)
            needed = DWORD()
            checked(self.detail, handle, C.byref(device), C.byref(driver), buffer, len(buffer), C.byref(needed))
            ids_offset = DriverDetail.ids.offset
            if not ids_offset < needed.value <= len(buffer) or (needed.value - ids_offset) % C.sizeof(WCHAR):
                raise ValueError('Windows returned an invalid driver ID list length')
            ids = set(buffer.raw[ids_offset:needed.value].decode('utf-16-le').upper().strip('\0').split('\0'))
            match = sorted(hardware for section, hardware in allowed if section == info.section.casefold() and hardware in ids)
            if not match:
                continue
            chosen_inf = Path(info.inf)
            if not chosen_inf.is_absolute() or digest(chosen_inf) != inf_hash:
                raise ValueError('Windows selected an INF with different contents')
            install_params = sized(DriverParameters)
            checked(self.parameters, handle, C.byref(device), C.byref(driver), C.byref(install_params))
            version = '.'.join(str((driver.version >> part) & 0xffff) for part in (48, 32, 16, 0))
            candidates.append((driver, {'rank': install_params.rank, 'version': version, 'section': info.section,
                                        'hardware_id': match[0], 'description': driver.description}))
        else:
            raise ValueError('Windows compatible-driver list exceeded the entry limit')
        if not candidates:
            raise ValueError('Windows SetupAPI found no matching native MI25 row in this INF')
        return min(candidates, key=lambda pair: pair[1]['rank'])

    def probe(self, instance, inf, allowed, inf_hash):
        with self.device(instance) as (handle, device):
            return self.matching(handle, device, inf, allowed, inf_hash)[1]

    def stage(self, inf, inf_hash):
        output = C.create_unicode_buffer(1024)
        checked(self.copy_inf, str(inf), None, 1, 0, output, len(output), None, None)  # SPOST_PATH
        published = Path(output.value)
        windows_inf = Path(os.environ['SystemRoot']) / 'INF'
        if published.parent.resolve() != windows_inf.resolve() or digest(published) != inf_hash:
            raise ValueError('staged Windows INF does not match the verified package')
        return published

    def install(self, instance, inf, allowed, inf_hash, expected_node):
        with self.device(instance) as (handle, device):
            if device.devinst != expected_node:
                raise ValueError('MI25 device instance was replaced during installation')
            driver, record = self.matching(handle, device, inf, allowed, inf_hash)
            reboot = BOOL()
            checked(self.install_device, None, handle, C.byref(device), C.byref(driver), 0, C.byref(reboot))
            return {**record, 'reboot_required': bool(reboot.value)}

    def restore(self, instance, expected_node, *, previously_unbound):
        with self.device(instance) as (handle, device):
            if device.devinst != expected_node:
                raise ValueError('MI25 device instance was replaced during driver removal')
            reboot = BOOL()
            if previously_unbound:
                # DIIDFLAG_INSTALLNULLDRIVER detaches this devnode only.
                checked(self.install_device, None, handle, C.byref(device), None, 4, C.byref(reboot))
            elif not self.rollback_driver(handle, C.byref(device), None, 1, C.byref(reboot)):
                error = C.get_last_error()
                if error == 259:  # ERROR_NO_MORE_ITEMS
                    raise OSError(error, 'Windows has no backup driver for this device. Use Device Manager to select the previously installed driver.')
                raise C.WinError(error)
            return bool(reboot.value)
