# 均等保有投資 毎日投稿の図(3枚)を作るスクリプト
# 使い方: python3 daily_figs.py input.json 出力フォルダ
# input.json の例:
# {"no":1,"date":"2026-12-15","prev_date":"2026-12-14",
#  "me_chg":-1.01,"etf_chg":-0.67,"total":3178840,"total_chg_yen":-31874,"total_chg_pct":-0.99,
#  "wins":0,"losses":1,"series":[{"date":"12/14","me":100,"etf":100},{"date":"12/15","me":98.99,"etf":99.33}],
#  "stocks":[{"name":"スクエニHD","value":364500,"prev_value":374200,"ret":-2.59,"prev_ret":0,"day":-2.59,
#             "res":"負","w":0,"l":1,"dr":0,"prev_w":null,"streak":"1連敗"}, ...]}
#   ret=起点からの株価騰落率(%)、prev_ret=前日時点の起点からの騰落率、day=今日の株価の前日比(%)
#   res=今日の日経平均との対戦結果(勝/負/分。前日比が日経平均を上回れば勝ち、小数第2位まで同じなら分)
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

# ---- 1. 順位表(リーグ戦: 各銘柄が毎日日経平均と対戦。勝ち数の順、同じなら起点からの騰落率の順) ----
key = lambda s: (-s['w'], -s['ret'])
perf = sorted(S, key=key)
first_day = all(s.get('prev_w') is None for s in S)
prev_rank = {} if first_day else {s['name']: i+1 for i, s in enumerate(sorted(S, key=lambda s: (-s['prev_w'], -s['prev_ret'])))}
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1280); ax.set_ylim(720, 0); ax.axis('off')
ax.text(40, 50, f"順位表（#{d['no']} {md}）　10銘柄 vs 日経平均", fontsize=24, fontweight='bold', color=INK, va='center')
ax.text(40, 90, f"毎日、各銘柄の前日比が日経平均（{sgn(d['etf_chg'])}%）を上回れば勝ち。勝ち数→起点からの騰落率の順。▲▼は前日からの順位の上下",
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
fig.text(0.98, 0.03, f"評価額が最下位: {low['name']}", fontsize=13, color=INK, ha='right', fontweight='bold')
fig.text(0.02, 0.03, foot+"　色は各社のロゴの色に近づけたもの", fontsize=10.5, color=SUB)
fig.savefig(f"{out}/holdings_pie_{date}.png"); plt.close(fig)

# ---- 3. サムネイル(1280×670。#0ルールブックの見本の形) ----
# 左: タイトル/番号・日付/総資産(万円表記)と前日比/「今日は勝ち・負け」の札/私と日経平均の前日比/通算の勝敗
# 右: シーズンの起点からの通算グラフ(黒の実線=私、灰色の点線=日経平均)。series=[{"date":"12/14","me":100,"etf":100},...]
win = d['me_chg'] > d['etf_chg']; WC = RED if win else GRN
def man(v):
    o, r = divmod(int(v), 10000)
    return f"{o}万{r:,}円" if o else f"{r:,}円"
fig = plt.figure(figsize=(12.8, 6.7), dpi=100)
fig.patches.append(plt.Rectangle((0, 0.95), 1, 0.05, transform=fig.transFigure, fc=WC, ec='none'))  # 上の線: 勝ち=赤、負け=緑
# 連勝・連敗の数(通算グラフの記録から数える)
ser = d['series']; rs = []
for i in range(1, len(ser)):
    dm = round((ser[i]['me']/ser[i-1]['me']-1)*100, 2); de = round((ser[i]['etf']/ser[i-1]['etf']-1)*100, 2)
    if i == len(ser)-1: dm, de = d['me_chg'], d['etf_chg']
    rs.append((dm > de) - (dm < de))
run = 0
for r in reversed(rs):
    if r != 0 and r == rs[-1]: run += 1
    else: break
draw = d['me_chg'] == d['etf_chg']
if draw: badge = '引き分け'; WC = GRY; fig.patches[-1].set_facecolor(GRY)
elif run >= 2: badge = f"{run}連勝！" if win else f"{run}連敗"
else: badge = '今日は勝ち' if win else '今日は負け'
fig.text(0.04, 0.865, "均等保有投資 vs 日経平均", fontsize=24, fontweight='bold', color=INK)
fig.text(0.04, 0.80, f"#{d['no']}　{y}.{m}.{dd}", fontsize=17, color=SUB)
bx = fig.add_axes([0.04, 0.535, 0.34, 0.225]); bx.axis('off')
bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.07", fc=WC, ec='none', transform=bx.transAxes))
bx.text(0.5, 0.47, badge, fontsize=62 if len(badge) <= 4 else 50, fontweight='bold', color='white', ha='center', va='center', transform=bx.transAxes)
# スコア: 勝った側を黒の太字、負けた側を灰色(赤・緑は勝ち負けだけに使う)
for x, nm, v, won in ((0.115, "私", d['me_chg'], win or draw), (0.305, "日経平均", d['etf_chg'], not win)):
    c = INK if won else '#8a9097'
    fig.text(x, 0.47, nm, fontsize=18, fontweight='bold' if won else 'normal', color=c, ha='center', va='center')
    fig.text(x, 0.395, f"{sgn(v, 2)}%", fontsize=31, fontweight='bold', color=c, ha='center', va='center')
fig.text(0.21, 0.395, "対", fontsize=18, color=SUB, ha='center', va='center')
fig.patches.append(plt.Rectangle((0.04, 0.335), 0.34, 0.002, transform=fig.transFigure, fc='#e3e3e3', ec='none'))
fig.text(0.04, 0.265, "総資産", fontsize=18, color=SUB, va='center')
fig.text(0.38, 0.265, man(d['total']), fontsize=30, fontweight='bold', color=INK, ha='right', va='center')
fig.text(0.04, 0.175, "通算", fontsize=18, color=SUB, va='center')
fig.text(0.38, 0.175, f"{d['wins']}勝{d['losses']}敗" + (f"{d['draws']}分" if d.get('draws') else ""), fontsize=30, fontweight='bold', color=INK, ha='right', va='center')
# 特別な日だけの1行: 全勝・全敗、通算の逆転、10万円の節目
res = [q['res'] for q in d['stocks']]
if all(r == '勝' for r in res): sp, spc = "10銘柄 全勝！", RED
elif all(r == '負' for r in res): sp, spc = "10銘柄 全敗", GRN
elif len(ser) > 2 and (ser[-1]['me'] > ser[-1]['etf']) != (ser[-2]['me'] > ser[-2]['etf']):
    sp, spc = ("通算で逆転！", RED) if ser[-1]['me'] > ser[-1]['etf'] else ("通算で逆転された", GRN)
elif int(d['total'] // 100000) != int((d['total'] - d['total_chg_yen']) // 100000):
    sp, spc = f"総資産 {int(d['total'] // 100000) * 10}万円台に", INK
else: sp = None
if sp: fig.text(0.21, 0.075, sp, fontsize=24, fontweight='bold', color=spc, ha='center', va='center')
# 右: 通算グラフ(赤・緑は勝ち負けの点だけに使う。差は黒い文字で書く)
ser = d['series']; n = len(ser); xs = list(range(n)); LG = '#b9bec4'
ax = fig.add_axes([0.42, 0.13, 0.54, 0.70])
ax.add_patch(FancyBboxPatch((-0.02, -0.02), 1.04, 1.04, boxstyle="round,pad=0,rounding_size=0.02", fc='white', ec='#e3e3e3', transform=ax.transAxes, clip_on=False, zorder=-5))
me = [p['me'] - 100 for p in ser]; et = [p['etf'] - 100 for p in ser]
ax.axhline(0, color='#e3e3e3', lw=1.5, zorder=0)
ax.plot(xs, et, color=LG, lw=3, ls=(0, (4, 3)), zorder=2)
ax.plot(xs, me, color=INK, lw=5, zorder=3)
# 点の色: その日の前日比で日経平均に勝った日=赤、負けた日=緑、引き分け=灰色、起点=黒
ax.plot(xs[0], me[0], 'o', color=INK, ms=10, zorder=5)
ms = 17 if n <= 12 else (12 if n <= 25 else 7)
for i in range(1, n):
    dm = round((ser[i]['me']/ser[i-1]['me']-1)*100, 2); de = round((ser[i]['etf']/ser[i-1]['etf']-1)*100, 2)
    if i == n-1: dm, de = d['me_chg'], d['etf_chg']
    ax.plot(xs[i], me[i], 'o', color=RED if dm > de else (GRN if dm < de else GRY), ms=ms, mec='white', mew=2, zorder=6)
lo, hi = min(me+et+[0]), max(me+et+[0]); rng = max(hi-lo, 0.6)
bot, top = lo-rng*0.42, hi+rng*0.42
ax.set_ylim(bot, top); ax.set_xlim(-0.05*n, (n-1)+max(1.2, n*0.36))
ax.set_yticks([]); ax.set_xticks([xs[0], xs[-1]], [ser[0]['date'], ser[-1]['date']], fontsize=18, color=SUB)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0, pad=8)
# 右端の名前: 重ならないように最低限の間隔をあける
gap = me[-1] - et[-1]; mid = (me[-1]+et[-1])/2; sep = max(abs(gap), (top-bot)*0.10)/2
s1 = 1 if gap >= 0 else -1; lx = xs[-1] + n*0.04
ax.text(lx, mid+s1*sep, f"私 {sgn(me[-1], 1)}%", fontsize=22, fontweight='bold', color=INK, va='center')
ax.text(lx, mid-s1*sep, f"日経 {sgn(et[-1], 1)}%", fontsize=19, color='#7d838a', va='center')
g = f"{abs(gap):.1f}" if abs(gap) >= 0.05 else f"{abs(gap):.2f}"
msg = f"日経平均を{g}ptリード" if gap > 0 else (f"日経平均まであと{g}pt" if gap < 0 else "日経平均とぴったり同点")
ax.text(0.03, 0.93, msg, fontsize=27, fontweight='bold', color=INK, va='center', transform=ax.transAxes, zorder=8)
for x0, c, t in ((0.035, RED, "勝った日"), (0.27, GRN, "負けた日")):
    ax.plot(x0, 0.06, 'o', color=c, ms=14, transform=ax.transAxes, zorder=8)
    ax.text(x0+0.03, 0.06, t, fontsize=19, color=INK, va='center', transform=ax.transAxes, zorder=8)
ax.set_title(f"{d.get('base_txt', '12月14日')}からの通算", fontsize=18, fontweight='bold', color=INK, loc='left', pad=12)
fig.savefig(f"{out}/thumbnail_{date}.png"); plt.close(fig)
print("ok")
