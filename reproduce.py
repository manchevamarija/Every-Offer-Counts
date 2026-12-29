"""Second, separately written scorer. It imports nothing from this package, reads only data/ and recounts the main results.
It shares the stored answers and references with reproduce.py, so it checks the computation, not the references.
Run: python3 reproduce.py"""
import collections, csv, json, math, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '')
rows = lambda n: list(csv.DictReader(open(D + n + '.csv', encoding='utf-8-sig')))
Q = {q['id']: q for q in json.load(open(D + 'questions.json', encoding='utf8'))}; N = [q for q in Q if q[0] == 'N']
AN = json.load(open(D + 'answers.json', encoding='utf8')); AN.update(json.load(open(D + 'answers_other_models.json', encoding='utf8'))); AN.update(json.load(open(D + 'reader_experiment_answers.json', encoding='utf8')))
num = lambda x: None if x is None or isinstance(x, (dict, list)) else float(x)

def exact(q, a, accept_absent_zero=False):
    e, u, t = Q[q]['expected'], Q[q]['unit'], max(Q[q]['tolerance'], 1e-9)
    if a.get('status') == 'error' or a.get('unknown_answer_sources'): return False
    if u == 'number':
        if a.get('status') == 'absent' and not accept_absent_zero: return False
        return num(a.get('number')) is not None and abs(num(a['number']) - float(e)) <= t
    if u == 'groups': g = a.get('groups') or {}; return set(g) == set(e) and all(num(g[k]) is not None and abs(num(g[k]) - float(e[k])) <= t for k in e)
    if u == 'ranks': return [set(x) for x in a.get('ranks') or []] == [set(x) for x in e]
    return set(a.get({'offers': 'ids', 'stores': 'stores'}[u]) or []) == set(e)

def mcnemar(a, b): x, y = len(a - b), len(b - a); n = x + y; return x, y, min(1., 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n) if n else 1.
def wilson(k, n, z=1.959963985): p = k / n; m, h = (p + z * z / 2 / n) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return m - h, m + h
def newcombe(a, b):
    n = len(N); e, f, g = len(a & b), len(a - b), len(b - a); h = n - e - f - g; p, q = (e + f) / n, (e + g) / n; (l1, u1), (l2, u2) = wilson(e + f, n), wilson(e + g, n)
    v = (e + f) * (g + h) * (e + g) * (f + h); c = e * h - f * g; r = (max(c - n / 2, 0) if c > 0 else c) / math.sqrt(v) if v else 0
    return [round(100 * x, 1) for x in (p - q, p - q - math.sqrt((p - l1) ** 2 - 2 * r * (p - l1) * (u2 - q) + (u2 - q) ** 2), p - q + math.sqrt((u1 - p) ** 2 - 2 * r * (u1 - p) * (q - l2) + (q - l2) ** 2))]
def families(a, b):
    d = collections.Counter()
    for q in N: d[Q[q]['family']] += (q in a) - (q in b)
    d = [abs(x) for x in d.values() if x]; dist = collections.Counter({0: 1})
    for x in d:
        new = collections.Counter()
        for k, v in dist.items(): new[k + x] += v; new[k - x] += v
        dist = new
    return sum(v for k, v in dist.items() if abs(k) >= abs(len(a) - len(b))) / 2 ** len(d)

bad = 0
def check(name, got, want):
    global bad; ok = got == want; bad += not ok; print('  ok      ' if ok else '  DIFFERS ', name, got, '' if ok else f'expected {want}')
CONF = ['first_sql', 'first_naive', 'first_mix', 'gemma_first_sql', 'gemma_first_naive', 'gemma_first_mix', 'main_sql', 'main_naive', 'main_mix', 'A', 'B']
E = {c: {q for q in N if exact(q, AN[c][q])} for c in CONF}; Z = {c: {q for q in N if exact(q, AN[c][q], True)} for c in CONF}
check('exact answers', [len(E[c]) for c in CONF], [46, 9, 8, 17, 1, 0, 44, 13, 17, 16, 25])
check('unusable answers', [sum(AN[c][q]['status'] == 'error' or c.endswith('sql') and not AN[c][q]['plan_executed'] for q in N) for c in CONF[:9]], [4, 0, 0, 32, 42, 51, 4, 0, 1])
for a, b, want in (('first_sql', 'first_naive', [52.1, 37.0, 63.8]), ('first_sql', 'first_mix', [53.5, 40.2, 63.9]), ('gemma_first_sql', 'gemma_first_naive', [22.5, 12.5, 33.6]), ('gemma_first_sql', 'gemma_first_mix', [23.9, 14.1, 35.0]), ('main_sql', 'main_naive', [43.7, 27.9, 56.4]), ('main_sql', 'main_mix', [38.0, 22.0, 51.4]), ('B', 'A', [12.7, 2.7, 22.5])): check(f'{a} - {b}: points and interval', newcombe(E[a], E[b]), want)
p = sorted(mcnemar(E[a], E[b])[2] for a, b in (('main_sql', 'main_naive'), ('main_sql', 'main_mix'), ('main_mix', 'main_naive'))); check('two Holm-adjusted p below 0.0001', 3 * p[0] < 1e-4 and max(3 * p[0], 2 * p[1]) < 1e-4, True)
check('reader experiment: gains, losses, p, p over families', [*mcnemar(E['B'], E['A'])[:2], round(mcnemar(E['B'], E['A'])[2], 3), round(families(E['B'], E['A']), 3)], [11, 2, .022, .047])
check('questions that change if a zero with the status absent is accepted', sorted({(c, q) for c in CONF for q in Z[c] - E[c]}), [('A', 'N54'), ('main_mix', 'N54'), ('main_naive', 'N54')])
check('reader experiment with this zero accepted', [len(Z['A']), *mcnemar(Z['B'], Z['A'])[:2], round(mcnemar(Z['B'], Z['A'])[2], 3), round(families(Z['B'], Z['A']), 3)], [17, 10, 2, .039, .076])
check('SQL leads with this zero accepted, over families below 0.001', all(families(Z['main_sql'], Z[c]) < .001 for c in ('main_naive', 'main_mix')), True)
clean = lambda c: {q for q in E[c] if not AN[c][q].get('error')}; check('reader experiment without invalid citations', [len(clean('B')), len(clean('A')), round(mcnemar(clean('B'), clean('A'))[2], 3), round(families(clean('B'), clean('A')), 3)], [17, 10, .118, .065])
old = {r['question'] for r in rows('older_silver_replay') if r['exact_with_the_older_silver'] == '1'}; strict = {r['question'] for r in rows('sql_plan_check') if r['question'] in E['main_sql'] and r['rejected_by_full_schema'] == '0'}; check('SQL sensitivity', [len(old), len(strict), len(old & strict)], [39, 36, 31])
s = [(m, [r for r in rows('sql_planning_calls') if m in r['model'] and r['question_group'] == 'structured']) for m in ('mini', 'gemma')]; check('SQL calls, mean input tokens and charge of the 71 questions', [x for _, r in s for x in (len(r), round(sum(int(y['input_tokens']) for y in r) / 71), round(sum(float(y['cost_usd']) for y in r), 3))], [88, 1850, .071, 120, 2282, .045])

from pathlib import Path
import statistics
out=Path(D).parent/'outputs'
out.mkdir(exist_ok=True)
def export(name,header,items):
    with open(out/(name+'.csv'),'w',newline='',encoding='utf8') as stream:
        w=csv.writer(stream)
        w.writerow(header.split())
        w.writerows(items)

if len(N)!=71 or len(set(N))!=71 or any(set(AN[c])!=set(N) for c in CONF):
    raise ValueError("Expected all 71 question IDs in every answer file")
runs=CONF[:9]
def unusable(c):
    return sum(a['status']=='error' or c.endswith('sql') and not a['plan_executed'] for a in AN[c].values())
export('table_II','system exact percent unusable',[(c,len(E[c]),round(100*len(E[c])/71,1),unusable(c)) for c in runs])
export('scores','id family unit '+' '.join(CONF),[[q,Q[q]['family'],Q[q]['unit']]+[int(q in E[c]) for c in CONF] for q in N])
pairs=[(runs[i+a],runs[i+b]) for i in (0,3,6) for a,b in [(0,1),(0,2),(2,1)]]+list(zip(runs[:3],runs[3:6]))
adj={}
for i,pair in enumerate(sorted(pairs[6:9],key=lambda t:mcnemar(E[t[0]],E[t[1]])[2])):
    adj[pair]=min(1,max([0,*adj.values(),(3-i)*mcnemar(E[pair[0]],E[pair[1]])[2]]))
export('table_III','first second pp low95 high95 first_only second_only p_exact p_holm_main p_family',
       [[a,b,*newcombe(E[a],E[b]),*mcnemar(E[a],E[b]),adj.get((a,b)),families(E[a],E[b])] for a,b in pairs])
types={u:{q for q in N if Q[q]['unit']==u} for u in ('ranks','groups','number','offers','stores')}
export('table_IV','type n '+' '.join(runs),[[u,len(ids),*[len(E[c]&ids) for c in runs]] for u,ids in types.items()])
timings=[]
for c in runs:
    records=[r for r in rows('model_runs') if r['configuration']==c]
    t=[float(r['seconds']) for r in records if r['answered_from_an_earlier_identical_request']=='0']
    q1,med,q3=statistics.quantiles(t,method='inclusive')
    if c.startswith('main'):
        tokens=sum(int(r['prompt_tokens']) for r in rows('prompt_tokens') if r['configuration']==c)
        charge='unbilled'
    else:
        sql=c.endswith('sql')
        calls=dict(s)['gemma' if c.startswith('gemma') else 'mini'] if sql else records
        tokens=sum(int(r['input_tokens' if sql else 'reader_input_tokens'] or 0) for r in calls)
        charge=round(sum(float(r['cost_usd'] or 0) for r in calls)/71,4)
    timings.append([c,round(med,1),round(q1,1),round(q3,1),len(t),round(tokens/71),charge])
export('table_V','system median_s q1_s q3_s timed_n mean_input mean_USD',timings)
main=runs[6:9]
current={q:Q[q]['expected'] for q in N}
changed={q for q in N if Q[q]['expected_before_correction']!=current[q]}
check('changed references',sorted(changed),'N16 N35 N42 N43 N44 N46 N50'.split())
for q in changed: Q[q]['expected']=Q[q]['expected_before_correction']
prior={c:{q for q in N if exact(q,AN[c][q])} for c in main}
for q in changed: Q[q]['expected']=current[q]
check('earlier references SQL Naive Mix',[len(prior[c]) for c in main],[37,12,15])
stable={q for q in N if not Q[q]['choice_dependent'] and q not in changed}
check('unchanged unambiguous subset',len(stable),48)
def compare(name,subset,scores):
    x,y,z=[scores[c]&subset for c in main]
    return [name,len(subset),len(x),len(y),len(z),100*(len(x)-len(y))/len(subset),100*(len(x)-len(z))/len(subset),mcnemar(x,y)[2],mcnemar(x,z)[2]]
loo=[compare('omit_'+str(f),{q for q in N if Q[q]['family']!=f},E) for f in sorted({Q[q]['family'] for q in N})]
diffs=[x for r in loo for x in r[5:7]]
check('families and rounded range',[len(loo),round(min(diffs)),round(max(diffs))],[19,35,48])
export('sensitivity','scenario n SQL Naive Mix SQL_Naive_pp SQL_Mix_pp p_Naive p_Mix',[compare('current',set(N),E),compare('earlier',set(N),prior),compare('stable',stable,E),*loo])
later=json.load(open(D+'later.json'))
check('post hoc ten, stored flags',[sum(r[c] for r in later.values()) for c in ('medallion','lightrag_naive','lightrag_mix')],[4,4,3])
export('reader','rule A B B_only A_only p p_family',[[k,len(a),len(b),*mcnemar(b,a),families(b,a)] for k,a,b in [('primary',E['A'],E['B']),('citation_required',clean('A'),clean('B')),('zero_accepted',Z['A'],Z['B'])]])
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="404" font-family="sans-serif" font-size="15"><rect width="100%" height="100%" fill="white"/><text x="16" y="26">Figure 2   |   Outcomes per 71 questions</text>']
for i,c in enumerate(runs):
    y=45+i*35
    x=165
    hit=len(E[c])
    err=unusable(c)
    svg.append(f'<text x="12" y="{y+17}">{c}</text>')
    for n,color in zip((hit,71-hit-err,err),('#147565','#52648b','#a13532')):
        svg.append(f'<rect x="{x}" y="{y}" width="{n*8}" height="23" fill="{color}"/>')
        x+=n*8
    svg.append(f'<text x="745" y="{y+17}">{hit} / {71-hit-err} / {err}</text>')
svg.append('<text x="15" y="386">Left to right and counts: exact / incorrect usable / unusable</text></svg>')
(out/'figure_2.svg').write_bytes('\n'.join(svg).encode('utf8'))

audit=rows('audit_counts')
check('audit rows, answers, sets, required, omitted, extra',[len(audit)]+[sum(int(x[k]) for x in audit) for k in audit[0]],[19,18,14,157,34,0])
check('stable subset SQL Naive Mix',[len(stable&E[c]) for c in main],[31,11,14])
check('timed responses',[r[4] for r in timings],[71]*6+[63,69,69])
if bad: raise SystemExit(f'{bad} failed checks')
print('PASS')
