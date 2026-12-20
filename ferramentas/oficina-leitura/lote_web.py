import sys, json
sys.path.insert(0, '/home/claude/oficina/scripts')
import esparso, vetor
H = json.load(open('/home/claude/oficina/hot.json'))
L = json.loads(sys.argv[1])
try: out = json.load(open('/home/claude/oficina/web_res.json'))
except Exception: out = {}
for nome, pdf in L.items():
    conv = f"/home/claude/oficina/img/{H[nome]['slug']}.webp"; best = {}
    for f in (vetor.melhorar, esparso.melhorar):
        try: r = f(nome, pdf, conv)
        except Exception as e: r = {'falha': repr(e)[:120]}
        for k, v in r.get('hot', {}).items(): best.setdefault(k, v)
        print(nome, f.__module__, len(r.get('hot', {})), r.get('falha', ''), flush=True)
    out[nome] = {'hot': best, 'fonte': pdf}
    json.dump(out, open('/home/claude/oficina/web_res.json', 'w'), ensure_ascii=False)
    print('=>', nome, len(H[nome]['hot']), '->', len(best), '/', H[nome]['npos'], flush=True)
