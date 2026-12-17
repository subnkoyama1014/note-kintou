# 均等保有投資 今日のハイライト図(10銘柄 vs 日経平均の日中の推移と、勝負の分かれ目)
# 1) python3 highlight.py urls YYYY-MM-DD
#      その日の15分足を取るURL(Yahoo Finance)を11本表示する。1行ずつ「ticker URL」
# 2) python3 highlight.py prep state.json today.json raw.json 出力フォルダ
#      raw.json = {"1321": {"open": 寄り付きの値(open配列の最初), "close": [close配列をnullも含めてそのまま]}, "9684": {...}, ...}(11本)
#      前日の終値は state.json、今日の終値は today.json から取る(最後の点は公式の終値に置き換える)
#      出力: 出力フォルダ/hl.json。標準出力に要約(話の流れ・分かれ目の時刻・その区間の値動き)
# 3) python3 highlight.py fig 出力フォルダ [fill.json]
#      fill.json の hl_lines(「何があった？」の箇条書き3〜5行)と topix(TOPIXの前日比%)があれば図に入れる
#      出力: 出力フォルダ/highlight_YYYY-MM-DD.png
import json, sys, os, glob, datetime
import numpy as np
TICKERS = {"1321": "1321", "9684": "スクエニHD", "7203": "トヨタ自動車", "2914": "JT", "6758": "ソニーG", "7011": "三菱重工業",
           "6762": "TDK", "9432": "NTT", "3003": "ヒューリック", "8766": "東京海上HD", "8316": "三井住友FG"}
def sg(v, nd=2): return ("+" if v > 0.004 else ("±" if abs(v) <= 0.004 else "−")) + f"{abs(v):.{nd}f}"
def lab(x): return f"{9 + x//60}:{x%60:02d}" if x <= 150 else f"{12 + (x-120)//60}:{(x-120)%60:02d}"
mode = sys.argv[1]

if mode == 'urls':
    d = datetime.date.fromisoformat(sys.argv[2])
    p1 = int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp())  # 日本時間9:00
    for tk in TICKERS:
        print(tk, f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}.T?interval=15m&period1={p1}&period2={p1 + 23400}")
    sys.exit(0)

if mode == 'prep':
    st = json.load(open(sys.argv[2])); td = json.load(open(sys.argv[3])); raw = json.load(open(sys.argv[4])); out = sys.argv[5].rstrip('/')
    if td.get('etf_close') is None: print(json.dumps({"skip": "1321の終値が無い"}, ensure_ascii=False)); sys.exit(0)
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
    etf = series(raw['1321'], st['etf_close'], td['etf_close'])
    P = sum(s['value'] for s in st['stocks'].values()); tot = np.zeros(len(xs)); stocks = {}
    for tk, name in TICKERS.items():
        if tk == '1321': continue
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
lines = f.get('hl_lines') or []; topix = f.get('topix')
y, m, dd = d['date'].split('-'); md = f"{int(m)}/{int(dd)}"
t = np.array(d['x']); me = np.array(d['me']); e = np.array(d['etf']); gap = me - e
k = d['k']; win = d['win']; cross = d['cross']; dg = np.diff(gap)
i_max, i_min = int(np.argmax(gap)), int(np.argmin(gap))
contrib = {n: s['w'] * (s['r'][-1] - e[-1]) for n, s in d['stocks'].items()}
fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
fig.text(0.03, 0.935, f"今日のハイライト（#{d['no']} {md}）　10銘柄 vs 日経平均（配当込み）", fontsize=22, fontweight='bold', color=INK)
fig.text(0.03, 0.885, d['story'], fontsize=16, fontweight='bold', color=RED if win else GRN)
if topix is not None:
    fig.text(0.03, 0.85, f"終値の前日比: 私 {sg(me[-1])}%　TOPIX（市場全体）{sg(topix)}%　日経平均 {sg(e[-1])}%", fontsize=12.5, color=SUB)
ax = fig.add_axes([0.06, 0.13, 0.58, 0.68])
ax.fill_between(t, me, e, where=gap >= 0, interpolate=True, color=RED, alpha=0.13, lw=0)
ax.fill_between(t, me, e, where=gap < 0, interpolate=True, color=GRN, alpha=0.13, lw=0)
ax.plot(t, e, color=GRY, lw=2.5, ls=(0, (4, 3)), label='日経平均（1321）')
ax.plot(t, me, color=INK, lw=3, label='私（10銘柄）')
ax.axhline(0, color='#ccc', lw=1, zorder=0); ax.axvline(150, color='#ddd', lw=6, zorder=0)
lo, hi = min(me.min(), e.min()), max(me.max(), e.max()); pad = max((hi-lo)*0.18, 0.1)
top = hi + max(hi-lo, 0.6)*0.85 if lines else hi + pad*1.4
ax.set_ylim(lo-pad, top)
ax.set_xticks([0, 60, 120, 150, 210, 270, 330], ["9:00", "10:00", "11:00", "11:30\n12:30", "13:30", "14:30", "15:30"], fontsize=11, color=SUB)
yt = [v for v in ax.get_yticks() if lo-pad <= v <= hi + 0.3]; ax.set_yticks(yt, [f"{v:+.1f}%" if v else "0%" for v in yt], fontsize=11, color=SUB)
ax.set_ylim(lo-pad, top); ax.set_xlim(-8, 345)
for sp in ['top', 'right']: ax.spines[sp].set_visible(False)
for sp in ['left', 'bottom']: ax.spines[sp].set_color('#ddd')
ax.tick_params(length=0); ax.legend(frameon=False, fontsize=12, loc='lower right')
def pin(i, text, up=True, c=INK, dx=0, ha='center'):
    yv = me[i]; dy = (hi-lo+0.1)*0.16*(1 if up else -1)
    ax.annotate(text, xy=(t[i], yv), xytext=(t[i]+dx, yv+dy), fontsize=11.5, fontweight='bold', color=c, ha=ha,
                va='bottom' if up else 'top', arrowprops=dict(arrowstyle='-', color=c, lw=1))
    ax.plot(t[i], yv, 'o', color=c, ms=7, zorder=5)
lab2 = lambda x: lab(int(x) + (2 if int(x) in (148,) else 0))
pin(0, f"寄り付き\n私 {sg(me[0])}% / 日経 {sg(e[0])}%", up=False, c=RED if gap[0] > 0 else GRN, dx=6, ha="left")
if gap.min() <= -0.3 and i_min not in (0, len(t)-1): pin(i_min, f"最大ビハインド {sg(gap[i_min])}pt\n{lab2(t[i_min])}", up=False, c=GRN)
if gap.max() >= 0.3 and i_max not in (0, len(t)-1): pin(i_max, f"最大リード {sg(gap[i_max])}pt\n{lab2(t[i_max])}", up=True, c=RED)
kc = RED if win else GRN
ax.axvspan(t[k], t[k+1], color=kc, alpha=0.10, lw=0)
if lines:
    ax.text(0.37, 0.975, f"勝負の分かれ目（{d['when']}）　差 {sg(dg[k])}pt\n何があった？", transform=ax.transAxes, fontsize=12.5, fontweight='bold', color=kc, va='top')
    ax.text(0.37, 0.865, "\n".join("・" + l.lstrip("・") for l in lines[:5]), transform=ax.transAxes, fontsize=10.8, color=INK, va='top', linespacing=1.55,
            bbox=dict(boxstyle='round,pad=0.5', fc='white', ec=kc, lw=1.2))
else:
    ax.text((t[k]+t[k+1])/2, hi+pad*1.25, f"勝負の分かれ目\n差 {sg(dg[k])}pt", fontsize=12, fontweight='bold', color=kc, ha='center', va='top')
if cross:
    i = cross[-1]; c = RED if gap[i] > 0 else GRN
    ax.plot(t[i], me[i], 'D', color=c, ms=7, zorder=6)
    ax.text(t[i], me[i]-(hi-lo+0.1)*0.06, f"{lab2(t[i])}\n{'逆転' if gap[i] > 0 else '最後の逆転'}", fontsize=10.5, color=c, ha='center', va='top')
ax.text(t[-1]+4, me[-1], f"私 {sg(me[-1])}%", fontsize=13, fontweight='bold', color=INK, va='center')
ax.text(t[-1]+4, e[-1], f"日経 {sg(e[-1])}%", fontsize=12, color=SUB, va='center')
bx = fig.add_axes([0.79, 0.13, 0.19, 0.64])
order = sorted(contrib, key=lambda n: contrib[n]); vals = [contrib[n] for n in order]
bx.barh(range(len(order)), vals, color=[RED if v > 0 else GRN for v in vals], height=0.62); bx.axvline(0, color='#999', lw=1)
bx.set_yticks(range(len(order)), order, fontsize=12, color=INK)
mx = max(max(abs(v) for v in vals), 0.01)*1.1; bx.set_xlim(-mx, mx*1.9); bx.set_xticks([])
for i, v in enumerate(vals): bx.text(mx*1.9, i, sg(v), fontsize=11, va='center', ha='right', color=RED if v > 0.004 else (GRN if v < -0.004 else SUB), fontweight='bold')
for sp in bx.spines.values(): sp.set_visible(False)
bx.tick_params(length=0)
fig.text(0.70, 0.80, "勝敗への効き目（pt）", fontsize=14, fontweight='bold', color=INK)
fig.text(0.70, 0.775, "赤=勝ちに貢献、緑=足を引っぱった", fontsize=10.5, color=SUB)
fig.text(0.03, 0.025, f"{y}年{int(m)}月{int(dd)}日の値動き（前日の終値=0%）。15分ごとの株価、最後は終値。日経平均はETF「1321」　出典: Yahoo Finance、SBI証券（Moneytree経由）"
         + ("、報道各社" if lines else ""), fontsize=10, color=SUB)
fig.savefig(f"{out}/highlight_{d['date']}.png"); plt.close(fig)
print(f"{out}/highlight_{d['date']}.png")
