"""Read-only platform overview assembled from existing runtime and qualification tools."""
import os
from pathlib import Path
import json
from compute.runtime import discover


def overview():
    runtime=discover()
    if os.name=='posix':
        from validation.topology import discover as topology,relations
        from validation.qualify import host_identity
        devices=topology();host=host_identity();links=relations(devices)
    else:devices=[];links=[];host={'status':'use the native DXGI collector and Windows diagnostics'}
    return {'schema':1,'runtime_matrix':runtime,'host':host,'topology':{'devices':devices,'links':links},
            'health':'NO_GPU_DISCOVERED' if not runtime['devices'] else 'UNQUALIFIED',
            'firmware_writes':'DISABLED','hardware_controls':'BLOCKED','hardware_certification':'NOT_RUN'}


def models():
    from inference.comfy.planner import lock
    data=lock()
    return {'schema':1,'model':data['model'],'hardware_execution':'NOT_RUN',
            'available_actions':['offline memory plan','workflow preparation','explicit model acquisition'],
            'dashboard_downloads':'DISABLED','inference_launch':'BLOCKED','reason':'Complete Stock, operator, runtime and model admission before physical inference.'}
