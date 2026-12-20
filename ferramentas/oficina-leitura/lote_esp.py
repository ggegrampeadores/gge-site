import sys, json
sys.path.insert(0, '/home/claude/oficina/scripts')
import esparso
H = json.load(open('/home/claude/oficina/hot.json')); L = json.load(open('/home/claude/oficina/fila_esparso.json'))
try: out = json.load(open('/home/claude/oficina/esp_res.json'))
except Exception: out = {}
for nome, pdf in L.items():
    if nome in out: continue
    try: r = esparso.melhorar(nome, pdf, f"/home/claude/oficina/img/{H[nome]['slug']}.webp")
    except Exception as e: r = {'falha': repr(e)[:120]}
    out[nome] = r; json.dump(out, open('/home/claude/oficina/esp_res.json', 'w'), ensure_ascii=False)
    print(nome, len(H[nome]['hot']), '->', len(r.get('hot', {})), '/', H[nome]['npos'], r.get('falha', ''), flush=True)
