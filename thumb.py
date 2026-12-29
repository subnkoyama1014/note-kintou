# 数字を書かないサムネイル(2027年から)。大きな言葉1つと、私・日経平均の2本の線だけ
#   phrase(...) : その日の結果から言葉を選ぶ / draw(path, 言葉, me, etf, 色) : 1280×670の画像を作る
import glob, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
RED, GRN, GRY, INK = '#d62c2c', '#1f9d55', '#9aa0a6', '#222222'

def phrase(me, etf, wins, results, lead_now, lead_prev):
    """me/etf=今日の前日比、wins=今日までの勝敗(True/False/None)の並び、results=10銘柄の勝敗"""
    if me == etf: return "まさかの\n引き分け。"
    win = me > etf
    if lead_now != lead_prev: return "ついに、\n追い抜いた。" if lead_now else "ついに、\n追い抜かれた。"
    if all(r == '勝' for r in results): return "全員、\n勝った。"
    if all(r == '負' for r in results): return "全員、\n負けた。"
    past = wins[:-1]
    if len(past) >= 3 and past[-1] is not None and all(p == past[-1] for p in past[-3:]) and past[-1] != win:
        return "連敗、\n止めた。" if win else "連勝、\n止まった。"
    if me == 0: return "動かず、\n勝った。" if win else "動かず、\n負けた。"
    if me > 0: return "増えて、\n勝った。" if win else "増えたのに、\n負けた。"
    return "減ったのに、\n勝った。" if win else "減って、\n負けた。"

def draw(path, text, me, etf, color):
    if re.search(r"[0-9０-９]", text): raise ValueError("サムネイルに数字は書かない: " + text)
    for p in glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc'): fm.fontManager.addfont(p)
    plt.rcParams['font.family'] = 'Noto Sans CJK JP'
    fig = plt.figure(figsize=(12.8, 6.7), dpi=100, facecolor='white')
    fig.patches.append(plt.Rectangle((0, 0), 0.02, 1, transform=fig.transFigure, fc=color, ec='none'))
    longest = max(len(l) for l in text.split("\n"))
    fig.text(0.07, 0.56, text, fontsize=min(88, 530 // longest), fontweight='bold', color=color, va='center', linespacing=1.35)
    fig.text(0.07, 0.10, "均等保有投資", fontsize=24, fontweight='bold', color='#777777', va='center')
    ax = fig.add_axes([0.64, 0.16, 0.22, 0.68]); ax.axis('off')
    xs = list(range(len(me)))
    ax.plot(xs, etf, color='#b9bec4', lw=5, solid_capstyle='round'); ax.plot(xs, me, color=INK, lw=9, solid_capstyle='round')
    ax.plot(xs[-1], me[-1], 'o', color=color, ms=24, mec='white', mew=3, clip_on=False, zorder=5)
    lo, hi = min(me+etf), max(me+etf); r = max(hi-lo, 0.6); ax.set_ylim(lo-r*0.1, hi+r*0.1)
    gap = me[-1]-etf[-1]; mid = (me[-1]+etf[-1])/2; sep = max(abs(gap), r*0.16)/2; s = 1 if gap >= 0 else -1
    x = xs[-1] + max(len(xs)-1, 1)*0.10
    ax.text(x, mid+s*sep, "私", fontsize=30, fontweight='bold', color=INK, va='center')
    ax.text(x, mid-s*sep, "日経平均", fontsize=22, color='#7d838a', va='center')
    fig.savefig(path); plt.close(fig)
