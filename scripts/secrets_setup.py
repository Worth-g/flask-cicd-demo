"""一次性脚本：把 DockerHub 用户名和 token 加密后写进 GitHub Actions Secrets
实际值（用户名/token）通过环境变量传入，不写死在代码里，避免被 GitHub 推送保护拦截。
用法：DH_USER=xxx DH_TOKEN=xxx python scripts/secrets_setup.py
"""
import subprocess, json, base64, urllib.request, os, sys
import nacl.public

DH_USER = os.environ.get('DH_USER') or sys.exit('请设置环境变量 DH_USER')
DH_TOKEN = os.environ.get('DH_TOKEN') or sys.exit('请设置环境变量 DH_TOKEN')

cred = subprocess.run(['git','credential','fill'], input='protocol=https\nhost=github.com\n\n',
                      capture_output=True, text=True).stdout
GH_TOKEN = [l.split('=',1)[1] for l in cred.splitlines() if l.startswith('password=')][0]
API = 'https://api.github.com/repos/Worth-g/flask-cicd-demo'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http':'http://127.0.0.1:7890','https':'http://127.0.0.1:7890'}))

def api(path, method='GET', data=None):
    req = urllib.request.Request(API+path, method=method,
        headers={'Authorization':f'token {GH_TOKEN}','Accept':'application/vnd.github+json','User-Agent':'hw11'})
    if data is not None: req.add_header('Content-Type','application/json')
    body = json.dumps(data).encode() if data is not None else None
    try:
        with opener.open(req, body, timeout=30) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]

st, pk = api('/actions/secrets/public-key')
print('公钥接口:', st)
key_id = pk['key_id']
pubkey = nacl.public.PublicKey(base64.b64decode(pk['key']))  # 关键：先 b64 解码成 32 字节

def seal(v):
    return base64.b64encode(nacl.public.SealedBox(pubkey).encrypt(v.encode())).decode()

for name, val in [('DOCKERHUB_USERNAME', DH_USER), ('DOCKERHUB_TOKEN', DH_TOKEN)]:
    st, resp = api(f'/actions/secrets/{name}','PUT',{'encrypted_value':seal(val),'key_id':key_id})
    print(f'Secret {name}: HTTP {st}', 'OK' if st in (201,204) else resp)

st, lst = api('/actions/secrets')
print('仓库现有 secrets:', sorted(s['name'] for s in lst.get('secrets',[])))
