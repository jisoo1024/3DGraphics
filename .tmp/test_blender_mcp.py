import subprocess, threading, queue, json

p = subprocess.Popen([r'C:\Users\djsjd\.local\bin\uvx.exe', '--offline', 'mcp-for-blender'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
q = queue.Queue()
errors = []
def readerr():
    for line in p.stderr:
        errors.append(line)
threading.Thread(target=readerr, daemon=True).start()
def readout():
    for line in p.stdout:
        q.put(line)
threading.Thread(target=readout, daemon=True).start()
def request(i, method, params):
    p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':method,'params':params})+'\n'); p.stdin.flush()
    while True:
        line = q.get(timeout=35)
        result = json.loads(line)
        if result.get('id') == i:
            return result
try:
    print('INITIALIZE', json.dumps(request(1,'initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'connection-test','version':'1'}})))
    p.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n'); p.stdin.flush()
    result=request(2,'tools/list',{})
    names=[t['name'] for t in result.get('result',{}).get('tools',[])]
    print('TOOLS',json.dumps(names))
    scene=next((n for n in names if n=='get_scene_info'),None)
    if scene:
        print('SCENE',json.dumps(request(3,'tools/call',{'name':scene,'arguments':{}})))
except Exception as exc:
    print('TEST_ERROR',repr(exc))
finally:
    p.terminate()
    try: p.wait(timeout=5)
    except subprocess.TimeoutExpired: p.kill()
    print('STDERR', ''.join(errors)[-4000:])
