import sys, json
sys.path.insert(0, '/home/claude/oficina/scripts')
import vetor
H = json.load(open('/home/claude/oficina/hot.json')); M = json.load(open('/home/claude/oficina/orig_map.json'))
out = {}
for nome, pdf in M.items():
    try: r = vetor.melhorar(nome, pdf, f"/home/claude/oficina/img/{H[nome]['slug']}.webp")
    except Exception as e: r = {'falha': repr(e)[:150]}
    out[nome] = r
    print(nome, H[nome]['npos'], len(H[nome]['hot']), '->', len(r.get('hot', {})), r.get('lidas'), r.get('inliers'), r.get('falha', ''), flush=True)
json.dump(out, open('/home/claude/oficina/vetor_res.json', 'w'), ensure_ascii=False)
