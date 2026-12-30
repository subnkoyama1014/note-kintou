# 均等保有投資 今日のハイライト図(10銘柄 vs 日経平均の日中の推移と、勝負の分かれ目)
# 1) python3 highlight.py urls YYYY-MM-DD
#      その日の15分足を取るURL(Yahoo Finance)を11本表示する。1行ずつ「ticker URL」
# 2) python3 highlight.py prep state.json today.json raw.json 出力フォルダ
#      raw.json = {"N225": {"open": 寄り付きの値(open配列の最初), "close": [close配列をnullも含めてそのまま]}, "9684": {...}, ...}(11本)
#      前日の終値は state.json、今日の終値は today.json から取る(最後の点は公式の終値に置き換える)
#      出力: 出力フォルダ/hl.json。標準出力に要約(話の流れ・分かれ目の時刻・その区間の値動き)
# 図には出典・証券会社名・Moneytree・1321を出さない(全社ルール 2026-12-16)。報道の出典はNotionの出典欄に書く
# 3) python3 highlight.py fig 出力フォルダ [fill.json]
#      fill.json の hl_note(差が開いた理由。["日経平均側の理由(報道)","私の銘柄側の理由"] の2行まで。無ければ「ここで差が開いた」)を図に入れる
#      出力: 出力フォルダ/highlight_YYYY-MM-DD.png
import json, sys, os, glob, datetime
import numpy as np
TICKERS = {"N225": "N225", "9684": "スクエニHD", "7203": "トヨタ自動車", "2914": "JT", "6758": "ソニーG", "7011": "三菱重工業",
           "6762": "TDK", "9432": "NTT", "3003": "ヒューリック", "8766": "東京海上HD", "8316": "三井住友FG"}
def sg(v, nd=2): return ("+" if v > 0.004 else ("±" if abs(v) <= 0.004 else "−")) + f"{abs(v):.{nd}f}"
def lab(x): return f"{9 + x//60}:{x%60:02d}" if x <= 150 else f"{12 + (x-120)//60}:{(x-120)%60:02d}"
mode = sys.argv[1]

if mode == 'urls':
    d = datetime.date.fromisoformat(sys.argv[2])
    p1 = int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp())  # 日本時間9:00
    for tk in TICKERS:
        print(tk, f"https://query1.finance.yahoo.com/v8/finance/chart/{'%5EN225' if tk == 'N225' else tk + '.T'}?interval=15m&period1={p1}&period2={p1 + 23400}")
    sys.exit(0)

if mode == 'prep':
    st = json.load(open(sys.argv[2])); td = json.load(open(sys.argv[3])); raw = json.load(open(sys.argv[4])); out = sys.argv[5].rstrip('/')
    if td.get('nikkei_close') is None: print(json.dumps({"skip": "日経平均の終値が無い"}, ensure_ascii=False)); sys.exit(0)
    n = max(len(v['close']) for v in raw.values())
    # 足の番号 i(9:00からの15分ごと) → 図の横軸(昼休みを詰めた分)。前場の足は i<=10、後場は i>=14
    xs, idx = [0], []
    for i in range(n):
        if all(i < len(v['close']) and v['close'][i] is None for v in raw.values()): continue
        end = min(15*(i+1), 150) if i <= 10 else min(15*(i+1), 390) - 60
        if xs[-1] >= end: xs[-1] = end - 2
        xs.append(end); idx.append(i)
    def series(v, prev, close):
        c = [v['open']]; last = v['open']
        for i in idx:
            x = v['close'][i] if i < len(v['close']) else None
            last = x if x is not None else last; c.append(last)
        c[-1] = close
        return [round((p/prev - 1)*100, 4) for p in c]
    etf = series(raw['N225'], st['nikkei_close'], td['nikkei_close'])
    P = sum(s['value'] for s in st['stocks'].values()); tot = np.zeros(len(xs)); stocks = {}
    for tk, name in TICKERS.items():
        if tk == 'N225': continue
        s = st['stocks'][name]; prev = s['value']/s['qty']; qty, val = td['positions'][tk]
        r = series(raw[tk], prev, val/qty); stocks[name] = dict(w=s['value']/P, r=r)
        tot += np.array(r) * s['value']/P
    me = [round(v, 4) for v in tot]
    hl = dict(date=td['date'], no=st['no']+1, x=xs, me=me, etf=etf, stocks=stocks)
    # ---- 見どころ ----
    gap = np.array(me) - np.array(etf); dg = np.diff(gap); win = gap[-1] > 0
    k = int(np.argmax(dg) if win else np.argmin(dg))
    cross = [i for i in range(1, len(gap)) if np.sign(gap[i]) != np.sign(gap[i-1]) and np.sign(gap[i]) != 0]
    lunch = xs[k] <= 150 < xs[k+1] + 1 and xs[k+1] > 150
    when = "後場の寄り" if lunch else f"{lab(xs[k])}〜{lab(xs[k+1])}"
    de, dm = etf[k+1]-etf[k], me[k+1]-me[k]
    if win: why = "私が急伸して突き放した" if dm - max(de, 0) >= abs(min(de, 0)) else "日経平均が崩れて突き放した"
    else: why = "日経平均が急伸して突き放された" if de - max(dm, 0) >= abs(min(dm, 0)) else "私が崩れて突き放された"
    parts = ["寄りは私がリード" if gap[0] > 0 else "寄りから追う展開"]
    am = [i for i in cross if xs[i] <= 150]
    if len(am) >= 2: parts.append(f"前場は{len(am)}回入れ替わる接戦")
    if not cross and win and gap.min() > 0: parts = ["寄りから一度もリードを許さず"]
    if not cross and not win and gap.max() < 0: parts = ["寄りから一度もリードできず"]
    parts.append(f"{when}に{why}")
    story = " → ".join(parts) + ("。勝ち" if win else "。負け")
    step = {n: round((s['r'][k+1] - s['r'][k]) * 1, 2) for n, s in stocks.items()}
    hl.update(story=story, k=k, when=when, turn_gap=round(dg[k], 2), win=bool(win), cross=cross)
    json.dump(hl, open(f"{out}/hl.json", 'w'), ensure_ascii=False)
    print(json.dumps(dict(story=story, turn=when, turn_time=f"{lab(xs[k])}〜{lab(xs[k+1])}", turn_gap=round(dg[k], 2),
                          turn_etf=round(de, 2), turn_me=round(dm, 2), turn_stocks=dict(sorted(step.items(), key=lambda kv: -abs(kv[1]))[:4]),
                          me=round(me[-1], 2), etf=round(etf[-1], 2)), ensure_ascii=False))
    sys.exit(0)

# ---- fig ----
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for p in glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc'): fm.fontManager.addfont(p)
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
RED, GRN, GRY, INK, SUB = '#d62c2c', '#1f9d55', '#9aa0a6', '#222222', '#777777'
out = sys.argv[2].rstrip('/'); d = json.load(open(f"{out}/hl.json"))
f = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
y, m, dd = d['date'].split('-'); md = f"{int(m)}/{int(dd)}"
t = np.array(d['x']); me = np.array(d['me']); e = np.array(d['etf']); gap = me - e
k = d['k']; win = d['win']; cross = d['cross']; dg = np.diff(gap)
i_max, i_min = int(np.argmax(gap)), int(np.argmin(gap))
contrib = {n: s['w'] * (s['r'][-1] - e[-1]) for n, s in d['stocks'].items()}
# 文字は最小限(2026-12-23変更): 見出し1行と右端の終値だけ。くわしい説明は記事の本文に書く
C = RED if win else GRN
def tm(x): return lab(int(x) + (2 if int(x) == 148 else 0))
if cross:
    T = tm(t[cross[-1]]); first = gap[0] > 0
    if win: head = f"{T}ごろに{'抜き返して' if first else '逆転して'}、そのまま勝ち"
    else: head = f"{T}ごろに{'逆転されて' if first else '抜き返されて'}、そのまま負け"
else: head = "一度も抜かれずに勝ち" if win else "一度もリードできずに負け"
fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
fig.text(0.03, 0.935, f"今日のハイライト（#{d['no']} {md}）", fontsize=18, fontweight='bold', color=SUB, va='center')
fig.text(0.03, 0.865, head, fontsize=30, fontweight='bold', color=C, va='center')
ax = fig.add_axes([0.06, 0.11, 0.58, 0.67])
ax.fill_between(t, me, e, where=gap >= 0, interpolate=True, color=RED, alpha=0.13, lw=0)
ax.fill_between(t, me, e, where=gap < 0, interpolate=True, color=GRN, alpha=0.13, lw=0)
ax.plot(t, e, color=GRY, lw=3, ls=(0, (4, 3))); ax.plot(t, me, color=INK, lw=4)
ax.axhline(0, color='#ccc', lw=1, zorder=0)
lo, hi = min(me.min(), e.min()), max(me.max(), e.max()); rng = max(hi-lo, 0.4)
ax.set_ylim(lo-rng*0.10, max(hi, 0)+rng*0.12); ax.set_xlim(-8, 345)
yt = [v for v in ax.get_yticks() if lo-rng*0.10 <= v <= max(hi, 0)+rng*0.08]
if len(yt) > 5: yt = yt[::2] if 0 in [round(v, 6) for v in yt[::2]] else yt[1::2]
ylo, yhi = lo-rng*0.10, max(hi, 0)+rng*0.12
ax.set_yticks(yt, [f"{v:+.1f}%" if abs(v) > 1e-9 else "0%" for v in yt], fontsize=14, color=SUB); ax.set_ylim(ylo, yhi)
ax.set_xticks([0, 60, 150, 270, 330], ["9:00", "10:00", "昼休み", "14:30", "15:30"], fontsize=15, color=SUB)
for sp in ['top', 'right']: ax.spines[sp].set_visible(False)
for sp in ['left', 'bottom']: ax.spines[sp].set_color('#ddd')
ax.tick_params(length=0)
# 差がいちばん開いた区間: 帯と矢印で場所を示し、理由を短く書く(fill.json の hl_note。1行13字くらいで2行まで。無ければ「ここで差が開いた」)
note = "\n".join((f.get('hl_note') or ["ここで差が開いた"])[:2])
ylo, yhi = lo-rng*0.10, max(hi, 0)+rng*0.36; ax.set_ylim(ylo, yhi)
ax.axvspan(t[k], t[k+1], color=C, alpha=0.20, lw=0)
cx = (t[k]+t[k+1])/2; right = cx > 170
ax.annotate(note, xy=(cx, max(me[k], me[k+1], e[k], e[k+1])+rng*0.02), xytext=(cx+(-34 if right else 34), yhi-rng*0.13), fontsize=19, linespacing=1.4, fontweight='bold', color=C,
            ha='right' if right else 'left', va='center', arrowprops=dict(arrowstyle='-|>', color=C, lw=2.5, mutation_scale=20, shrinkA=4, shrinkB=0,
            relpos=(1, 0.5) if right else (0, 0.5), connectionstyle='arc3,rad=' + ('-0.3' if right else '0.3')))
mid = (me[-1]+e[-1])/2; sep = max(abs(gap[-1]), rng*0.13)/2; u = 1 if win else -1
ax.text(t[-1]+6, mid+u*sep, f"私 {sg(me[-1])}%", fontsize=17, fontweight='bold', color=INK, va='center')
ax.text(t[-1]+6, mid-u*sep, f"日経 {sg(e[-1])}%", fontsize=16, color=SUB, va='center')
bx = fig.add_axes([0.835, 0.11, 0.145, 0.62])
order = sorted(contrib, key=lambda n: contrib[n]); vals = [contrib[n] for n in order]
bx.barh(range(len(order)), vals, color=[RED if v > 0 else GRN for v in vals], height=0.62); bx.axvline(0, color='#999', lw=1)
bx.set_yticks(range(len(order)), order, fontsize=14, color=INK)
mx = max(max(abs(v) for v in vals), 0.01)*1.1; bx.set_xlim(-mx, mx*1.9); bx.set_xticks([])
for i, v in enumerate(vals): bx.text(mx*1.9, i, sg(v), fontsize=13, va='center', ha='right', color=RED if v > 0.004 else (GRN if v < -0.004 else SUB), fontweight='bold')
for sp in bx.spines.values(): sp.set_visible(False)
bx.tick_params(length=0)
fig.text(0.98, 0.765, "勝敗への貢献（pt）", fontsize=15, fontweight='bold', color=INK, ha='right', va='center')
fig.text(0.03, 0.025, f"{y}年{int(m)}月{int(dd)}日の終値ベース", fontsize=11, color=SUB, va='center')
fig.savefig(f"{out}/highlight_{d['date']}.png"); plt.close(fig)
print(f"{out}/highlight_{d['date']}.png")
