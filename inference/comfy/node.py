"""Optional ComfyUI diagnostics node. No monkey patching, downloads or tuning."""
import json

class VegaReviveRuntimeReport:
    @classmethod
    def INPUT_TYPES(cls):return {'required':{}}
    RETURN_TYPES=('STRING',)
    FUNCTION='describe'
    CATEGORY='VegaRevive/diagnostics'
    def describe(self):
        try:
            from compute.runtime import discover
            value=discover()
        except (ImportError,ValueError,OSError) as exc:
            value={'status':'BLOCKED','reason':str(exc),'hint':'Launch with the VegaRevive SDK on PYTHONPATH.'}
        return (json.dumps(value,indent=2),)

NODE_CLASS_MAPPINGS={'VegaReviveRuntimeReport':VegaReviveRuntimeReport}
NODE_DISPLAY_NAME_MAPPINGS={'VegaReviveRuntimeReport':'VegaRevive Runtime Compatibility (read only)'}
