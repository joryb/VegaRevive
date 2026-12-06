"""Hardware-management views and offline previews without write dispatch."""
import os
from control.capabilities import fleet, preview
from control.sysfs import ControlError, inventory


def overview(observation=None, platform=None):
    platform=platform or ('Linux' if os.name=='posix' else 'Windows')
    report=fleet(inventory() if observation is None else observation,platform)
    report.update(phase=9,hardware_controls='DISABLED',firmware_writes='DISABLED',
                  existing_power_trial='Separate legacy administrator route; not invoked or authorized by this phase or dashboard.',
                  display={'physical_routing':'UNKNOWN','mini_displayport_execution':'NOT_RUN',
                           'required_evidence':['board-specific connector wiring','DRM connector and EDID observations','AUX/HPD/link-training evidence','GOP and OS output tests']},
                  observations='Device observations and imported reports do not certify supported operating limits.')
    return report


def configuration(body, observation=None):
    if not isinstance(body,dict) or set(body)!={'bdf','configuration'} or not isinstance(body['bdf'],str):
        raise ControlError('one device address and offline configuration required')
    observed=inventory() if observation is None else observation
    matrix=fleet(observed)
    chosen=[r for r in observed['devices'] if r.get('identity',{}).get('bdf')==body['bdf']]
    matching=[r for r in matrix['devices'] if r['identity'].get('bdf')==body['bdf']]
    if len(chosen)!=1 or len(matching)!=1 or matching[0]['binding_status']!='BOUND_OBSERVATION':
        raise ControlError('one uniquely identified and nonduplicated device required')
    result=preview(chosen[0],body['configuration'])
    result.update(configuration_persisted=False,physical_web_dispatch='DISABLED')
    return result
