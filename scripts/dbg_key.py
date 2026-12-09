import subprocess, json, urllib.request, base64
cred = subprocess.run(['git','credential','fill'], input='protocol=https\nhost=github.com\n\n', capture_output=True, text=True).stdout
GH_TOKEN = [l.split('=',1)[1] for l in cred.splitlines() if l.startswith('password=')][0]
req = urllib.request.Request('https://api.github.com/repos/Worth-g/flask-cicd-demo/actions/secrets/public-key',
    headers={'Authorization':f'token {GH_TOKEN}','User-Agent':'hw11'})
with urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7890'})).open(req, timeout=30) as r:
    pk = json.loads(r.read().decode())
print('key_id:', pk['key_id'])
print('key:', pk['key'])
print('key 长度:', len(pk['key']))
try:
    raw = base64.b64decode(pk['key'])
    print('解码后字节数:', len(raw))
except Exception as e:
    print('b64 解码失败:', e)
