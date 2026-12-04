"""Bounded read-only history and job views; imported states confer no qualification."""
from collections import deque
import json
from threading import Lock
from time import time


class History:
    def __init__(self):self.rows=deque(maxlen=600);self.guard=Lock()
    def capture(self,report):
        with self.guard:
            self.rows.append({'timestamp':time(),'scope':'live_sysfs_observation','devices':[
                {'identity':row['identity'],'telemetry':row['telemetry'],'hwmon':row['hwmon']}
                for row in report['devices']]})
    def snapshot(self):
        with self.guard:return {'scope':'recorded_read_only_observations','hardware_certification':'NOT_RUN','samples':list(self.rows)}


def jobs(queue):
    if queue is None:return {'status':'NOT_CONFIGURED','jobs':[],'physical_web_dispatch':'DISABLED'}
    state=queue.read()
    return {'scope':'synthetic' if state['simulation'] else 'local_attended_queue',
            'jobs':[{'id':name,'status':row['status'],'kind':row['spec']['kind'],
                     'devices':row['spec']['devices'],'result':row.get('result'),
                     'hardware_certification':'NOT_RUN'} for name,row in state['jobs'].items()],
            'physical_web_dispatch':'DISABLED','hardware_certification':'NOT_RUN'}
