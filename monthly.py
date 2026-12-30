# 均等保有投資 月次報告(有料記事)の下書きを作るスクリプト。毎月1日に前月分を作る
# 使い方: python3 monthly.py state.json monthly.json 出力フォルダ
#   monthly.json: {"date":"2027-01-01",
#     "positions":[{"name":"スクエニHD","ticker":"9684","qty":100,"value":364500,"acq":322100,"profit":42400}, ...](1321以外の全保有。投資信託もtickerはnullで入れる),
#     "tx":[{"date":"2026-12-04","amount":1134,"desc":"株式配当金 スクウェア・エニックス・ホールディングス"}, ...](前月のSBI証券口座の入出金明細すべて)}
# 仕上げ: python3 monthly.py --fill 出力フォルダ fill.json  ({"honne":"「うまくいったこと」「失敗・後悔」「来月も守るルール」の3つの小見出しで合計8〜15行","hint":"タイトルの一言(任意。有料部分の金額は入れない)"})
# 注意: 見出し画像・タイトル・無料部分には、有料部分の金額(含み損益・配当・税金)を出さない
# 出力: monthly_body.txt / monthly_final.txt / monthly_title.txt / monthly_notion.md / new_state.json / 図(thumbnail_monthly, pl_bars, pl_trend)
import json, sys, os, glob, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch
for p in glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc'): fm.fontManager.addfont(p)
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
RED, GRN, GRY, INK, SUB = '#d62c2c', '#1f9d55', '#9aa0a6', '#222222', '#777777'
TEN = ["スクエニHD", "トヨタ自動車", "JT", "ソニーG", "三菱重工業", "TDK", "NTT", "ヒューリック", "東京海上HD", "三井住友FG"]
def yen(v): return ("+" if v > 0 else ("±" if v == 0 else "−")) + f"{abs(round(v)):,}円"
def pc(v, nd=2): return ("+" if v > 0 else ("±" if v == 0 else "−")) + f"{abs(v):.{nd}f}%"
def col(v): return RED if v > 0 else (GRN if v < 0 else GRY)

if sys.argv[1] == '--fill':
    out = sys.argv[2].rstrip('/'); f = json.load(open(sys.argv[3])); sm = json.load(open(f"{out}/monthly_summary.json"))
    body = open(f"{out}/monthly_body.txt").read().replace("【本音: 5〜10行】", f.get('honne', '').strip())
    title = sm['title_base'] + (f.get('hint') or sm['title_tail'])
    open(f"{out}/monthly_final.txt", 'w').write(body); open(f"{out}/monthly_title.txt", 'w').write(title)
    free, paid = body.split(sm['paywall'])
    N = ['<callout icon="📌" color="yellow_bg">', "月次報告(有料記事)。無料部分と有料部分をそれぞれコピーしてnoteに貼り、間に有料ライン(「ここから有料」)を設定してください。価格はnote側で設定。【画像】の場所に下の同名の図(長押しで保存)。", "</callout>", "",
         f"タイトル案: **{title}**", "", "## 画像(長押しで保存してnoteに入れる)", ""]
    for lab, fn in sm['images']: N += [f"{lab}: {fn}", "{{IMG:" + fn + "}}", ""]
    N += ["## 無料部分", "", "```plain text", free.strip(), "```", "", "## 有料部分(有料ラインの下に貼る)", "", "```plain text", paid.strip(), "```"]
    open(f"{out}/monthly_notion.md", 'w').write("\n".join(N))
    print(json.dumps({"title": title, "notion_md": f"{out}/monthly_notion.md"}, ensure_ascii=False)); sys.exit(0)

st = json.load(open(sys.argv[1])); md = json.load(open(sys.argv[2])); out = sys.argv[3].rstrip('/'); os.makedirs(out, exist_ok=True)
today = datetime.date.fromisoformat(md['date']); last = today.replace(day=1) - datetime.timedelta(days=1); ym = last.strftime("%Y-%m")
mo = st['month'] if st.get('month', {}).get('ym') == ym else st.get('prev_month', {})
alerts = [] if mo.get('ym') == ym else [f"{ym}の月間の勝敗が記録に無い"]
P = md['positions']; ten = [p for p in P if p['name'] in TEN]; others = [p for p in P if p['name'] not in TEN]
tv = sum(p['value'] for p in ten); ta = sum(p['acq'] for p in ten); tp = tv - ta
av = sum(p['value'] for p in P); aa = sum(p['acq'] for p in P); ap = av - aa
mme = (mo.get('end_me', 100) / mo.get('start_me', 100) - 1) * 100 if mo else 0
metf = (mo.get('end_etf', 100) / mo.get('start_etf', 100) - 1) * 100 if mo else 0
# 前月のお金の出入り
cat = {"配当": [], "税金": [], "売買": [], "入金": [], "その他": []}
for t in md.get('tx', []):
    dsc = t['desc']
    k = "配当" if "配当金" in dsc else ("税金" if "譲渡益税" in dsc else ("売買" if ("買付" in dsc or "売却" in dsc) else ("入金" if ("入金" in dsc or "振替" in dsc) else "その他")))
    cat[k].append(t)
div = sum(t['amount'] for t in cat["配当"]); tax = sum(t['amount'] for t in cat["税金"])
if cat["売買"] or cat["その他"]: alerts.append("売買または内容不明の入出金あり。実現損益はSBI証券の「実現損益」画面で確認して本文に足す")
# 推移の記録
hist = [h for h in st.get('pl_hist', []) if h['ym'] != ym] + [{"ym": ym, "ten_profit": tp, "all_profit": ap, "total": av}]
low = min(ten, key=lambda p: p['value'])['name']
NEW = ym >= "2027-01" and 'season' in st  # 2027年からは配当なし・起点は season の日。2026年12月分は旧ルールのまま
BASE10 = st['season']['ten'] if NEW else 3114314  # 起点の日の終値での10銘柄の合計
_b = (st['season']['date'] if NEW else "2026-12-14").split('-'); base_day = f"{_b[0]}年{int(_b[1])}月{int(_b[2])}日"
OPP = "日経平均" if NEW else "日経平均(配当込み)"; MEN = "私の10銘柄" if NEW else "私の10銘柄(配当込み)"
NOTE = "お互い配当は含めず、株価だけで比べています" if NEW else "日経平均は配当込み(ETF「1321」の終値で計算)"
mine = BASE10 * mo.get('end_me', 100) / 100; ifnk = BASE10 * mo.get('end_etf', 100) / 100
ML = [e for e in st.get('log', []) if e['date'].startswith(ym)]
best = max(ML, key=lambda e: e['me']) if ML else None; worst_d = min(ML, key=lambda e: e['me']) if ML else None
peak, dd, dd_from = 0, 0, None
for e in ML:
    if e.get('tv') is None: continue
    if e['tv'] > peak: peak, pk_date = e['tv'], e['date']
    if peak - e['tv'] > dd: dd, dd_from, dd_to = peak - e['tv'], pk_date, e['date']
div_total = st.get('div_total', 0)
def md_(s): dd_ = datetime.date.fromisoformat(s); return f"{dd_.month}/{dd_.day}"
mon = f"{last.year}年{last.month}月"; nxt = f"{today.month}月"
paywall = "―――――――― ここから有料(noteの有料ラインをここに設定) ――――――――"
ranked = sorted(ten, key=lambda p: -p['profit'])
L = ["【この記事の要点】",
     f"{mon}の運用結果と、実際のお金の動きをそのまま報告します。無料部分は月の成績と今月の予定、有料部分は銘柄ごとの取得額と含み損益、受け取った配当と税金、そして数字の裏の本音です。特定の銘柄を勧めるものではなく、私の実績の記録です。", "",
     f"■{mon}の成績", f"・10銘柄: {pc(mme)}", f"・{OPP}: {pc(metf)}",
     f"・{last.month}月の勝負: {mo.get('w', 0)}勝{mo.get('l', 0)}敗", f"・通算: 私 {mo.get('end_me', 100):.2f}/日経平均 {mo.get('end_etf', 100):.2f}", f"※{mon}末の終値ベース。起点は{base_day}の終値(=100)。{NOTE}", "",
     f"■{nxt}にやること(ルールどおり)", "・買い増しは、バランスを見ながら好きなときに行います(1銘柄15%まで)", "",
     "■有料部分の中身", f"・同じ金額を{OPP}に入れていたら、いくら差がついたか(実額)", f"・{last.month}月いちばん良かった日・悪かった日と、最大の落ち込み(円)", "・銘柄ごとの取得額・1株あたりの取得単価・含み損益(円)", "・10銘柄の外の保有の損益", f"・{last.month}月に受け取った配当と、引かれた税金", "・含み損益の推移", "・数字の裏の本音", "",
     paywall, "",
     "■同じ金額を日経平均に入れていたら",
     f"・{base_day}に10銘柄へ入れた {BASE10:,}円 は、{mon}末で",
     f"・{MEN}: {round(mine):,}円",
     f"・もし{OPP}に入れていたら: {round(ifnk):,}円",
     f"・差: {yen(mine - ifnk)}(私の{'勝ち' if mine > ifnk else '負け'})", "",
     f"■{last.month}月いちばん良かった日・悪かった日"] + ([
     f"・いちばん良かった日: {md_(best['date'])} 10銘柄 {pc(best['me'])}", f"・いちばん悪かった日: {md_(worst_d['date'])} 10銘柄 {pc(worst_d['me'])}"] if ML else ["・記録なし"]) + (
     [f"・月の途中の最大の落ち込み: {md_(dd_from)}の高値から{md_(dd_to)}までに 10銘柄の評価額が {dd:,.0f}円 減った"] if dd else ["・月の途中で高値から減った場面はなし"]) + ["",
     "■銘柄ごとの実際の損益", "【画像: pl_bars.png】",
     f"10銘柄の合計: 取得額 {ta:,}円 → 評価額 {tv:,}円、含み損益 {yen(tp)}({pc(tp / ta * 100)})"]
L += [f"・{p['name']}: {p['qty']:,}株(取得単価 {p['acq'] / p['qty']:,.1f}円) 取得 {p['acq']:,}円 → 評価 {p['value']:,}円 {yen(p['profit'])}({pc(p['profit'] / p['acq'] * 100, 1)})" for p in ranked]
chg = [(p['name'], st.get('avg_cost', {}).get(p['name']), p['acq'] / p['qty']) for p in ten if st.get('avg_cost', {}).get(p['name']) and abs(st['avg_cost'][p['name']] - p['acq'] / p['qty']) > 0.05]
if chg: L += ["・今月の買い増しで変わった平均取得単価: " + "、".join(f"{n} {a0:,.1f}円→{a1:,.1f}円" for n, a0, a1 in chg)]
L += ["", "■10銘柄の外"] + [f"・{p['name']}: 取得 {p['acq']:,}円 → 評価 {p['value']:,}円 {yen(p['profit'])}" for p in others]
L += [f"・全保有の合計: 取得額 {aa:,}円 → 評価額 {av:,}円、含み損益 {yen(ap)}({pc(ap / aa * 100)})", "",
      f"■{last.month}月のお金の出入り",
      f"・受け取った配当: {div:,}円" + ("(" + "、".join(f"{t['desc'].replace('株式配当金 ', '')} {t['amount']:,}円" for t in cat['配当']) + ")" if cat['配当'] else ""),
      f"・始めてからの配当の累計(10銘柄): {div_total:,}円",
      f"・税金(源泉徴収と還付の差し引き): {yen(tax)}",
      f"・売買: {'あり(下に実現損益)' if cat['売買'] else 'なし'}"] + (["【実現損益: SBI証券の実現損益画面の数字を書く】"] if cat['売買'] else []) + [
      f"・入金: {sum(t['amount'] for t in cat['入金']):,}円", "",
      "■含み損益の推移", "【画像: pl_trend.png】"]
L += [f"・{h['ym']}: 10銘柄 {yen(h['ten_profit'])}/全保有 {yen(h['all_profit'])}" for h in hist]
L += ["", "■数字の裏の本音", "【本音: 5〜10行】", "",
      "※本記事は投資勧誘を目的としたものではありません。投資判断はご自身の責任でお願いします。数字は筆者の口座の実績で、将来の成果を示すものではありません。", "",
      "#株式投資 #資産公開 #投資日記 #日本株 #均等保有投資"]
open(f"{out}/monthly_body.txt", 'w').write("\n".join(L))
st2 = dict(st, pl_hist=hist, avg_cost={p['name']: round(p['acq'] / p['qty'], 2) for p in ten}); json.dump(st2, open(f"{out}/new_state.json", 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- 図 ----
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); ax = fig.add_axes([0.2, 0.1, 0.62, 0.72])
rv = ranked[::-1]; mx = max(abs(p['profit']) for p in ranked) or 1
ax.barh([p['name'] for p in rv], [p['profit'] for p in rv], color=[col(p['profit']) for p in rv], height=0.62)
for y, p in enumerate(rv):
    v = p['profit']; ax.text(v + (mx*0.02 if v >= 0 else -mx*0.02), y, f"{yen(v)}({pc(v / p['acq'] * 100, 1)})", va='center', ha='left' if v >= 0 else 'right', fontsize=13, fontweight='bold', color=col(v))
ax.axvline(0, color='#555', lw=1); ax.set_xlim(-mx*1.6, mx*1.6); ax.set_xticks([]); ax.tick_params(axis='y', labelsize=16, length=0)
[ax.spines[k].set_visible(False) for k in ['top', 'right', 'bottom', 'left']]
fig.text(0.03, 0.93, f"銘柄ごとの含み損益（{mon}末）", fontsize=26, fontweight='bold', color=INK)
fig.text(0.03, 0.875, f"買った値段との差。10銘柄の合計 {yen(tp)}（{pc(tp / ta * 100)}）", fontsize=15, color=SUB)
fig.text(0.03, 0.03, f"{mon}末の終値ベース", fontsize=11, color=SUB)
fig.savefig(f"{out}/pl_bars.png"); plt.close(fig)
fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
xs = range(len(hist)); ax.plot(xs, [h['ten_profit'] for h in hist], color=INK, lw=3, marker='o', label='10銘柄'); ax.plot(xs, [h['all_profit'] for h in hist], color=GRY, lw=3, ls='--', marker='o', label='全保有')
for i, h in enumerate(hist): ax.text(i, h['ten_profit'], f" {yen(h['ten_profit'])}", fontsize=12, color=col(h['ten_profit']), va='bottom')
ax.axhline(0, color='#ccc', lw=1); ax.set_xticks(list(xs), [h['ym'] for h in hist], fontsize=12); ax.set_yticks([]); ax.legend(frameon=False, fontsize=13)
[ax.spines[k].set_visible(False) for k in ['top', 'right', 'left']]; ax.set_xlim(-0.5, max(len(hist) - 0.5, 1.5))
fig.text(0.03, 0.94, "含み損益の推移（月末）", fontsize=24, fontweight='bold', color=INK); plt.subplots_adjust(top=0.85)
fig.savefig(f"{out}/pl_trend.png"); plt.close(fig)
fig = plt.figure(figsize=(12.8, 6.7), dpi=100)
fig.patches.append(plt.Rectangle((0, 0.985), 1, 0.015, transform=fig.transFigure, fc=RED, ec='none'))
fig.text(0.05, 0.83, f"月次報告　{mon}", fontsize=42, fontweight='bold', color=INK)
fig.text(0.05, 0.74, "実際の損益をそのまま公開", fontsize=22, color=SUB)
bx = fig.add_axes([0.05, 0.38, 0.5, 0.26]); bx.axis('off')
bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.08", fc=INK, ec='none', transform=bx.transAxes))
bx.text(0.5, 0.64, "含み損益・配当・税金の実額", fontsize=22, color='white', ha='center', va='center', transform=bx.transAxes)
bx.text(0.5, 0.30, "有料部分で全部公開", fontsize=36, fontweight='bold', color='white', ha='center', va='center', transform=bx.transAxes)
fig.text(0.05, 0.25, f"{last.month}月の成績 私 {pc(mme)} / 日経平均 {pc(metf)}", fontsize=22, fontweight='bold', color=INK)
fig.text(0.05, 0.15, f"{last.month}月の勝負 {mo.get('w', 0)}勝{mo.get('l', 0)}敗", fontsize=19, color=INK)
fig.text(0.62, 0.55, "有料部分の中身", fontsize=20, color=SUB)
for i, t in enumerate(["銘柄ごとの取得額と含み損益", "受け取った配当と税金", "含み損益の推移", "数字の裏の本音"]): fig.text(0.62, 0.46 - i*0.075, "・" + t, fontsize=18, color=INK)
fig.savefig(f"{out}/thumbnail_monthly.png"); plt.close(fig)
sm = dict(ym=ym, folder=f"{ym}_monthly", title_base=f"【月次報告】{mon}の実際の損益をすべて公開。", title_tail=f"日経平均との勝負は{mo.get('w', 0)}勝{mo.get('l', 0)}敗",
          paywall=paywall, images=[["見出し画像", "thumbnail_monthly.png"], ["「■銘柄ごとの実際の損益」の下", "pl_bars.png"], ["「■含み損益の推移」の下", "pl_trend.png"]], alerts=alerts)
json.dump(sm, open(f"{out}/monthly_summary.json", 'w'), ensure_ascii=False, indent=1); print(json.dumps(sm, ensure_ascii=False))
