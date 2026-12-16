# 均等保有投資 毎日投稿の図(3枚)を作るスクリプト
# 使い方: python3 daily_figs.py input.json 出力フォルダ
# input.json の例:
# {"no":1,"date":"2026-12-15","prev_date":"2026-12-14",
#  "me_chg":-1.01,"etf_chg":-0.67,"total":3178840,"total_chg_yen":-31874,"total_chg_pct":-0.99,
#  "wins":0,"losses":1,"series":[{"date":"12/14","me":100,"etf":100},{"date":"12/15","me":98.99,"etf":99.33}],
#  "stocks":[{"name":"スクエニHD","value":364500,"prev_value":374200,"ret":-2.59,"prev_ret":0,"day":-2.59,
#             "res":"負","w":0,"l":1,"dr":0,"prev_w":null,"streak":"1連敗"}, ...]}
#   ret=起点からの株価騰落率(%)、prev_ret=前日時点の起点からの騰落率、day=今日の株価の前日比(%)
#   res=今日の1321との対戦結果(勝/負/分。前日比が1321を上回れば勝ち、小数第2位まで同じなら分)
#   w/l/dr=通算の勝・敗・分、prev_w=前日時点の勝ち数(初日はnull)、streak=「3連勝」「2連敗」など
#   順位表は 勝ち数の多い順→同じなら起点からの騰落率の高い順
#   value/prev_value=今日/前日の評価額(割合と割合順位に使う)
import json, sys, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch
for p in glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc'): fm.fontManager.addfont(p)
plt.rcParams['font.family'] = 'Noto Sans CJK JP'

RED, GRN, GRY, INK, SUB = '#d62c2c', '#1f9d55', '#9aa0a6', '#222222', '#777777'
COLORS = {'スクエニHD':'#231815','トヨタ自動車':'#EB0A1E','JT':'#0F5FA8','三菱重工業':'#C8102E','TDK':'#003E92',
          'ソニーG':'#6E6E6E','NTT':'#0068B7','ヒューリック':'#00A29A','東京海上HD':'#1E8A4C','三井住友FG':'#00523B'}

d = json.load(open(sys.argv[1])); out = sys.argv[2].rstrip('/')
S = d['stocks']; date = d['date']; y, m, dd = date.split('-'); md = f"{int(m)}/{int(dd)}"
pm = d['prev_date'].split('-'); pmd = f"{int(pm[1])}/{int(pm[2])}"
foot = f"{y}年{int(m)}月{int(dd)}日の終値ベース"
def sgn(v, nd=2): return ("+" if v > 0 else ("±" if v == 0 else "−")) + f"{abs(v):.{nd}f}"
def col(v): return RED if v > 0 else (GRN if v < 0 else GRY)

# ---- 1. 順位表(リーグ戦: 各銘柄が毎日1321と対戦。勝ち数の順、同じなら起点からの騰落率の順) ----
key = lambda s: (-s['w'], -s['ret'])
perf = sorted(S, key=key)
first_day = all(s.get('prev_w') is None for s in S)
prev_rank = {} if first_day else {s['name']: i+1 for i, s in enumerate(sorted(S, key=lambda s: (-s['prev_w'], -s['prev_ret'])))}
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1280); ax.set_ylim(720, 0); ax.axis('off')
ax.text(40, 50, f"順位表（#{d['no']} {md}）　10銘柄 vs 日経平均（配当込み）", fontsize=24, fontweight='bold', color=INK, va='center')
ax.text(40, 90, f"毎日、各銘柄の前日比が日経平均・配当込み（{sgn(d['etf_chg'])}%）を上回れば勝ち。勝ち数→起点からの騰落率の順。▲▼は前日からの順位の上下",
        fontsize=13, color=SUB, va='center')
cols = [(75, '順位', 'center'), (160, '変動', 'center'), (215, '銘柄', 'left'), (480, '勝', 'center'), (540, '敗', 'center'),
        (600, '分', 'center'), (680, '勝率', 'center'), (790, '連続', 'center'), (945, '起点から', 'center'), (1150, '今日', 'center')]
top, rh = 120, 50
ax.add_patch(FancyBboxPatch((40, top), 1200, 40, boxstyle="round,pad=0,rounding_size=6", fc='#2b2f36', ec='none'))
for x, t, ha in cols: ax.text(x, top+20, t, color='white', fontsize=15, fontweight='bold', va='center', ha=ha)
for i, s in enumerate(perf):
    r = i+1; yy = top+40+i*rh; cy = yy+rh/2
    ax.add_patch(plt.Rectangle((40, yy), 1200, rh, fc='#f6f7f9' if i % 2 == 0 else 'white', ec='none'))
    ax.add_patch(plt.Rectangle((40, yy), 8, rh, fc=COLORS.get(s['name'], GRY), ec='none'))
    ax.text(75, cy, str(r), fontsize=22, fontweight='bold', color=INK, va='center', ha='center')
    if first_day: mv, mc = '初日', GRY
    else:
        diff = prev_rank[s['name']] - r
        mv, mc = (f"▲{diff}", RED) if diff > 0 else ((f"▼{-diff}", GRN) if diff < 0 else ('→', GRY))
    ax.text(160, cy, mv, fontsize=16, fontweight='bold', color=mc, va='center', ha='center')
    ax.text(215, cy, s['name'], fontsize=18, color=INK, va='center')
    games = s['w']+s['l']  # 勝率は野球と同じく引き分けを除く
    ax.text(480, cy, str(s['w']), fontsize=19, fontweight='bold', color=INK, va='center', ha='center')
    ax.text(540, cy, str(s['l']), fontsize=19, color=INK, va='center', ha='center')
    ax.text(600, cy, str(s['dr']), fontsize=19, color=SUB, va='center', ha='center')
    ax.text(680, cy, f"{s['w']/games:.3f}".lstrip('0') if games else '-', fontsize=17, color=INK, va='center', ha='center')
    st = s.get('streak', '')
    ax.text(790, cy, st, fontsize=15, fontweight='bold', va='center', ha='center',
            color=RED if '連勝' in st else (GRN if '連敗' in st else SUB))
    ax.text(945, cy, f"{sgn(s['ret'])}%", fontsize=17, fontweight='bold', color=col(s['ret']), va='center', ha='center')
    res = s['res']; rc = {'勝': RED, '負': GRN}.get(res, GRY)
    ax.add_patch(plt.Circle((1120, cy), 15, fc=rc, ec='none'))
    ax.text(1120, cy, res, fontsize=14, fontweight='bold', color='white', va='center', ha='center')
    ax.text(1150, cy, f"{sgn(s['day'])}%", fontsize=15, color=col(s['day']), va='center', ha='left')
won = sum(1 for s in S if s['res'] == '勝')
ax.text(40, 706, foot + f"　今日日経平均に勝った銘柄: {won}/10" + ("　※初日のため順位の変動はなし" if first_day else ""), fontsize=11, color=SUB)
fig.savefig(f"{out}/standings_{date}.png"); plt.close(fig)

# ---- 2. 割合の円グラフ(外側=今日、内側=前日。増減と順位の入れ替わり) ----
T = sum(s['value'] for s in S); P = sum(s['prev_value'] for s in S)
order = sorted(S, key=lambda s: -s['value'])
prank = {s['name']: i+1 for i, s in enumerate(sorted(S, key=lambda s: -s['prev_value']))}
fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
w_out, _ = ax.pie([s['value'] for s in order], colors=[COLORS.get(s['name'], GRY) for s in order], radius=1.0,
                  startangle=90, counterclock=False, wedgeprops=dict(width=0.30, edgecolor='white', linewidth=2))
ax.pie([s['prev_value'] for s in order], colors=[COLORS.get(s['name'], GRY) for s in order], radius=0.66,
       startangle=90, counterclock=False, wedgeprops=dict(width=0.10, edgecolor='white', linewidth=1.5, alpha=0.35))
for wd, s in zip(w_out, order):
    a = np.deg2rad((wd.theta1+wd.theta2)/2); x, yv = np.cos(a), np.sin(a)
    now, before = s['value']/T*100, s['prev_value']/P*100; dlt = now-before
    rk_now = order.index(s)+1; rk_prev = prank[s['name']]
    ha = 'left' if x > 0 else 'right'; tx, ty = x*1.30, yv*1.20
    ax.annotate("", xy=(x*1.0, yv*1.0), xytext=(tx, ty), arrowprops=dict(arrowstyle='-', color='#aaa', lw=0.8))
    arrow = "▲" if dlt > 0.005 else ("▼" if dlt < -0.005 else "→")
    ax.text(tx, ty+0.06, f"{s['name']}  {now:.2f}%", fontsize=13.5, ha=ha, va='center', color=INK, fontweight='bold')
    ax.text(tx, ty-0.05, f"{arrow}{abs(dlt):.2f}pt", fontsize=12.5, ha=ha, va='center', color=col(round(dlt, 2)))
    if rk_now != rk_prev:
        up = rk_now < rk_prev
        ax.text(tx, ty-0.155, f"{'順位アップ' if up else '順位ダウン'} {rk_prev}位→{rk_now}位", fontsize=12.5, ha=ha, va='center',
                color=RED if up else GRN, fontweight='bold')
ax.text(0, 0.10, "10銘柄", ha='center', fontsize=14, color=SUB)
ax.text(0, -0.10, f"{T:,}円", ha='center', fontsize=18, fontweight='bold', color=INK)
ax.set_aspect('equal'); plt.subplots_adjust(left=0.22, right=0.78, top=0.84, bottom=0.11)
fig.text(0.02, 0.95, f"10銘柄の割合（#{d['no']} {md}）", fontsize=24, fontweight='bold', color=INK, va='center')
fig.text(0.02, 0.895, f"外側の輪=今日、内側の薄い輪=前日（{pmd}）。▲増えた ▼減った（ポイント）、順位が入れ替わった銘柄は「順位アップ/ダウン」", fontsize=13, color=SUB, va='center')
low = order[-1]
fig.text(0.98, 0.03, f"評価額が最下位（今の時点の買い増し候補）: {low['name']}", fontsize=13, color=INK, ha='right', fontweight='bold')
fig.text(0.02, 0.03, foot+"　色は各社のロゴの色に近づけたもの", fontsize=10.5, color=SUB)
fig.savefig(f"{out}/holdings_pie_{date}.png"); plt.close(fig)

# ---- 3. サムネイル(1280×670。#0ルールブックの見本の形) ----
# 左: タイトル/番号・日付/総資産(万円表記)と前日比/「今日は勝ち・負け」の札/私と1321の前日比/通算の勝敗
# 右: 12月14日からの通算グラフ(黒の実線=私、灰色の点線=日経平均(配当込み。ETF「1321」の終値で計算))。series=[{"date":"12/14","me":100,"etf":100},...]
win = d['me_chg'] > d['etf_chg']; WC = RED if win else GRN
def man(v):
    o, r = divmod(int(v), 10000)
    return f"{o}万{r:,}円" if o else f"{r:,}円"
fig = plt.figure(figsize=(12.8, 6.7), dpi=100)
fig.patches.append(plt.Rectangle((0, 0.95), 1, 0.05, transform=fig.transFigure, fc=WC, ec='none'))  # 上の線: 勝ち=赤、負け=緑
fig.text(0.04, 0.87, "均等保有投資 vs 日経平均", fontsize=24, fontweight='bold', color=INK)
fig.text(0.04, 0.80, f"#{d['no']}　{y}.{m}.{dd}", fontsize=17, color=SUB)
fig.text(0.04, 0.63, man(d['total']), fontsize=46, fontweight='bold', color=INK)
fig.text(0.04, 0.565, f"総資産（前日比 {'+' if d['total_chg_yen']>=0 else '−'}{abs(d['total_chg_yen']):,}円）", fontsize=15, color=SUB)
bx = fig.add_axes([0.04, 0.33, 0.30, 0.19]); bx.axis('off')
bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.08", fc=WC, ec='none', transform=bx.transAxes))
bx.text(0.5, 0.5, '今日は勝ち' if win else '今日は負け', fontsize=40, fontweight='bold', color='white', ha='center', va='center', transform=bx.transAxes)
fig.text(0.04, 0.24, "私 ", fontsize=17, color=INK)
fig.text(0.075, 0.24, f"{sgn(d['me_chg'], 1 if abs(d['me_chg'])>=0.05 else 2)}%", fontsize=17, fontweight='bold', color=col(d['me_chg']))
fig.text(0.17, 0.24, "日経平均 ", fontsize=17, color=INK)
fig.text(0.265, 0.24, f"{sgn(d['etf_chg'], 1 if abs(d['etf_chg'])>=0.05 else 2)}%", fontsize=17, fontweight='bold', color=col(d['etf_chg']))
fig.text(0.04, 0.12, f"通算 {d['wins']}勝{d['losses']}敗", fontsize=24, fontweight='bold', color=INK)
if d.get('record'): fig.text(0.04, 0.05, f"記録: {d['record']}", fontsize=16, fontweight='bold', color=RED)
# 右: 通算グラフ
ser = d['series']; xs = list(range(len(ser)))
ax = fig.add_axes([0.42, 0.13, 0.54, 0.72])
ax.add_patch(FancyBboxPatch((-0.02, -0.02), 1.04, 1.04, boxstyle="round,pad=0,rounding_size=0.02", fc='white', ec='#e3e3e3', transform=ax.transAxes, clip_on=False, zorder=-5))
me = [p['me'] - 100 for p in ser]; et = [p['etf'] - 100 for p in ser]
ax.plot(xs, et, color=GRY, lw=3, ls=(0, (4, 3)), marker='o', ms=6)
ax.plot(xs, me, color=INK, lw=4, marker='o', ms=8)
ax.axhline(0, color='#ddd', lw=1, zorder=0)
lo, hi = min(me+et+[0]), max(me+et+[0]); pad = max(0.3, (hi-lo)*0.35)
ax.set_ylim(lo-pad, hi+pad); ax.set_xlim(-0.3, len(ser)-1+0.9 if len(ser) > 1 else 1.5)
ax.set_xticks(xs, [p['date'] for p in ser], fontsize=12, color=SUB)
ax.set_yticks([0], ['0%'], fontsize=11, color=SUB)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0)
off = (hi-lo+2*pad)*0.07; up_me = me[-1] >= et[-1]
ax.text(xs[-1]+0.12, me[-1]+(off if up_me else -off), f"私 {sgn(me[-1], 1)}%", fontsize=15, fontweight='bold', color=INK, va='center')
ax.text(xs[-1]+0.12, et[-1]+(-off if up_me else off), f"日経平均 {sgn(et[-1], 1)}%", fontsize=14, color=SUB, va='center')
# 日経平均との差(最新の日): 私と日経平均の間に縦の線を引き、差をポイントで書く。リード=赤、ビハインド=緑
gap = me[-1] - et[-1]; GC = RED if gap > 0 else (GRN if gap < 0 else GRY)
gx = xs[-1] + 0.1
ax.plot([gx, gx], [me[-1], et[-1]], color=GC, lw=2.5, solid_capstyle='butt')
for yv in (me[-1], et[-1]): ax.plot([gx-0.04, gx+0.04], [yv, yv], color=GC, lw=2.5)
ax.text(gx+0.08, (me[-1]+et[-1])/2, f"差 {sgn(gap, 1)}pt", fontsize=16, fontweight='bold', color=GC, ha='left', va='center',
        bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none'))
ax.set_title("12月14日からの通算（日経平均は配当込み）", fontsize=15, fontweight='bold', color=INK, loc='left', pad=10)
fig.savefig(f"{out}/thumbnail_{date}.png"); plt.close(fig)
print("ok")
