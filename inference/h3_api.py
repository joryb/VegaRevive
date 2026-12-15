"""Single attended worker. Only local authenticated requests may enqueue work."""
import base64
import fcntl
import hmac
import json
import os
import re
import shutil
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from vegarevive.__main__ import private, read, save


def submit(jobs, body, validate):
    j=validate(json.loads(body))
    images={}
    for key in ('first','last','reference'):
        if key in j:
            data=base64.b64decode(j[key],validate=True)
            if len(data)<33 or data[:8]!=b'\x89PNG\r\n\x1a\n' or data[12:16]!=b'IHDR' or not all(1<=x<=4096 for x in struct.unpack('>II',data[16:24])):
                raise ValueError('expected a PNG up to 4096 per side')
            images[key]=data
    d=jobs/str(time.time_ns())
    d.mkdir(mode=0o700)
    for key,data in images.items():
        path=d/(key+'.png')
        path.write_bytes(data)
        j[key]=str(path)
    save(d/'request.json',j)
    return d.name


def status(d):
    if (d/'result.json').exists():
        return read(d/'result.json')
    running=(d/'started').exists()
    row={'status':'RUNNING' if running else 'QUEUED'}
    if (d/'cancel').exists():
        row['status']='CANCELING'
    if (d/'live.json').exists():
        row['sample']=read(d/'live.json')
    for log in ('stderr.log','stdout.json'):
        if (d/log).exists():
            with (d/log).open('rb') as f:
                f.seek(max(0,os.fstat(f.fileno()).st_size-8192))
                steps=re.findall(rb'(\d+)\s*/\s*(\d+)',f.read())
                if steps:
                    row['last_counter']=list(map(int,steps[-1]))
    return row


def serve(args,jobs):
    from inference.h3 import run,validate
    token=os.environ.get('VEGA_H3_TOKEN','')
    if len(token)<32 or not token.isascii():
        raise ValueError('use a private random VEGA_H3_TOKEN of at least 32 ASCII characters')
    lock=(jobs/'worker.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    stop=threading.Event()

    def dirs():
        return sorted(p.parent for p in jobs.glob('[0-9]*/request.json') if p.parent.name.isdecimal())

    def worker():
        while not stop.is_set():
            for d in dirs():
                if stop.is_set():
                    return
                if (d/'result.json').exists():
                    continue
                if (d/'cancel').exists():
                    save(d/'result.json',{'status':'CANCELED'})
                elif (d/'started').exists():
                    save(d/'result.json',{'status':'FAIL','error':'worker interrupted, resubmit after review'})
                else:
                    (d/'started').touch()
                    try:
                        run(args,validate(read(d/'request.json')),d)
                    except Exception as e:
                        save(d/'result.json',{'status':'FAIL','error':str(e)})
            stop.wait(.5)

    class Handler(BaseHTTPRequestHandler):
        timeout=15

        def reply(self,data,code=200):
            raw=json.dumps(data).encode()
            self.send_response(code)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def handle_job(self):
            if self.headers.get('Origin') or not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):
                return self.reply({},403)
            if self.path=='/jobs':
                if self.command=='GET':
                    return self.reply([{'id':d.name,'status':status(d)['status']} for d in dirs()])
                if self.command=='POST':
                    try:
                        n=int(self.headers.get('Content-Length','0'))
                        if not 0<n<=12*1024**2 or self.headers.get_content_type()!='application/json':
                            raise ValueError('JSON required, 12 MiB limit')
                        return self.reply({'id':submit(jobs,self.rfile.read(n),validate)},202)
                    except (ValueError,TypeError,RecursionError) as e:
                        return self.reply({'error':str(e)},400)
            m=re.fullmatch(r'/jobs/([0-9]{16,20})(/video)?',self.path)
            if not m or not (jobs/m[1]/'request.json').exists():
                return self.reply({},404)
            d=jobs/m[1]
            if self.command=='DELETE' and not m[2] and not (d/'result.json').exists():
                (d/'cancel').touch()
                return self.reply({'status':'CANCEL_REQUESTED'},202)
            if self.command!='GET':
                return self.reply({},409)
            row=status(d)
            if not m[2]:
                return self.reply(row)
            if row['status']!='PASS':
                return self.reply({},409)
            with (d/'video.mp4').open('rb') as f:
                self.send_response(200)
                self.send_header('Content-Type','video/mp4')
                self.send_header('Content-Length',str(os.fstat(f.fileno()).st_size))
                self.end_headers()
                shutil.copyfileobj(f,self.wfile)

        do_GET=do_POST=do_DELETE=handle_job

    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        thread=threading.Thread(target=worker)
        thread.start()
        try:
            server.serve_forever()
        finally:
            stop.set()
            for d in dirs():
                if (d/'started').exists() and not (d/'result.json').exists():
                    (d/'cancel').touch()
            thread.join()
