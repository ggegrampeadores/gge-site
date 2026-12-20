import sys, json, traceback
sys.path.insert(0, '/home/claude/oficina/scripts')
import registro
H = json.load(open('/home/claude/oficina/hot.json'))
M = json.load(open('/home/claude/oficina/orig_map.json'))
out = {}
try: out = json.load(open('/home/claude/oficina/registro_res.json'))
except Exception: pass
for nome, pdf in M.items():
    if nome in out or nome not in H: continue
    try:
        r = registro.melhorar(nome, pdf, f"/home/claude/oficina/img/{H[nome]['slug']}.webp")
    except Exception as e:
        r = {'falha': repr(e)[:200]}
    out[nome] = r or {'falha': 'nada lido'}
    json.dump(out, open('/home/claude/oficina/registro_res.json', 'w'), ensure_ascii=False)
    v = out[nome]; print(nome, len(H[nome]['hot']), '->', len(v.get('hot', {})), v.get('inliers'), v.get('falha', ''), flush=True)
