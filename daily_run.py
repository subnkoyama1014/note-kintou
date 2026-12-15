# 均等保有投資 毎日投稿: 計算・本文の組み立て・図の作成をまとめて行うスクリプト
# 使い方: python3 daily_run.py state.json today.json 出力フォルダ
#   state.json : 前日までの記録(プロジェクトの「均等保有投資_state.json」)
#   today.json : 今日の取得結果 {"date":"2026-12-16","total":3180000,
#                 "positions":{"9684":[100,364500],...}  ← ticker: [株数, 評価額]
#                 "etf_close":606.7, "dividends":{"東京海上HD":2930}}
#               (etf_close は 1321 の今日の終値。取れなければ null)
# 出力: input.json(図用) / body.txt(本文。【】の所だけClaudeが書く) / new_state.json / summary.json / 図3枚
import json, sys, os, subprocess, datetime
# ---- 仕上げモード: python3 daily_run.py --fill 出力フォルダ fill.json ----
# fill.json: {"reasons":["スクエニHD(+2.06%): …(報道)"], "honne":"1〜3行", "hint":"タイトルの一言",
#             "prev_url":"https://note.com/…", "rb_url":"https://note.com/…またはnull", "sources":["https://…"]}
# 出力: final_body.txt(noteに貼る本文) / title.txt / notion.md(Notionページの中身。{{IMG:ファイル名}}を画像に置き換えて使う)
if len(sys.argv) > 1 and sys.argv[1] == '--fill':
    out = sys.argv[2].rstrip('/'); f = json.load(open(sys.argv[3])); sm = json.load(open(f"{out}/summary.json"))
    body = open(f"{out}/body.txt").read().split("\n"); res = []
    for line in body:
        if line.startswith("【値動きの理由"):
            res += [f"・{r}" for r in f.get('reasons', [])]
        elif line.startswith("【本音"):
            res.append(f.get('honne', '').strip())
        else:
            res.append(line.replace("【前回の毎日投稿のURL】", f.get('prev_url') or "https://note.com/30toushinikki/n/n3c4861da29a1")
                           .replace("【#0 ルールブックのURL】", f.get('rb_url') or "【#0 ルールブックのURL】"))
    final = "\n".join(res); title = sm['title_base'] + (f.get('hint') or sm['result'])
    open(f"{out}/final_body.txt", 'w').write(final); open(f"{out}/title.txt", 'w').write(title)
    d = sm['date']; imgs = [("見出し画像", f"thumbnail_{d}.png"), ("「■成績ランキング」の下", f"standings_{d}.png"), ("「■ルールの判定」の下", f"holdings_pie_{d}.png")]
    N = ['<callout icon="📌" color="yellow_bg">', "本文をコピーしてnoteに貼り、【画像】の場所に下の同名の図(長押しで保存)を入れてください。サムネイルは見出し画像。", "</callout>", "",
         f"タイトル案: **{title}**", "", "## 画像(長押しで保存してnoteに入れる)", ""]
    for lab, fn in imgs: N += [f"{lab}: {fn}", "{{IMG:" + fn + "}}", ""]
    N += ["## 本文(noteにそのまま貼れる形)", "", "```plain text", final, "```"]
    if f.get('sources'): N += ["", "出典(値動きの理由)"] + [f"- {u}" for u in f['sources']]
    open(f"{out}/notion.md", 'w').write("\n".join(N))
    print(json.dumps({"title": title, "notion_md": f"{out}/notion.md"}, ensure_ascii=False)); sys.exit(0)
st = json.load(open(sys.argv[1])); td = json.load(open(sys.argv[2])); out = sys.argv[3].rstrip('/')
os.makedirs(out, exist_ok=True)
NAMES = {"9684":"スクエニHD","7203":"トヨタ自動車","2914":"JT","6758":"ソニーG","7011":"三菱重工業",
         "6762":"TDK","9432":"NTT","3003":"ヒューリック","8766":"東京海上HD","8316":"三井住友FG"}
FULL = {"スクエニHD":"スクウェア・エニックスHD"}
def r2(x): return round(x, 2)
def sg(v, nd=2): return ("+" if v > 0 else ("±" if v == 0 else "−")) + f"{abs(v):.{nd}f}"
no = st['no'] + 1; date = td['date']; y, m, d = date.split('-'); md = f"{int(m)}/{int(d)}"
alerts = []
# ---- 銘柄ごとの数字 ----
S = []; buys = 0.0
for code, name in NAMES.items():
    qty, val = td['positions'][code]; p = st['stocks'][name]
    price = val/qty; prev_price = p['value']/p['qty']
    if qty != p['qty']:
        buys += (qty - p['qty']) * price
        alerts.append(f"{name}の株数が{p['qty']}→{qty}に変化。約定一覧で買付・売却額を確認")
    S.append(dict(name=name, code=code, qty=qty, value=val, prev_value=p['value'],
                  ret=r2((price/p['base_price']-1)*100), prev_ret=p['ret'], day=r2((price/prev_price-1)*100),
                  w=p['w'], l=p['l'], dr=p['dr'], prev_w=(p['w'] if st['no'] > 0 else None), streak_prev=p['streak']))
div = sum(td.get('dividends', {}).values())
if div: alerts.append(f"配当の受け取り: {td['dividends']}(成績に含め、月末の最下位の買い増しに使う)")
T = sum(s['value'] for s in S); P = sum(s['prev_value'] for s in S)
me = r2(((T + div - buys)/P - 1)*100)
etf = td.get('etf_close')
if etf is None: etf_chg = None; alerts.append("1321の終値が未取得。日経平均(配当込み)の欄を【未取得】にした")
else:
    etf_chg = r2((etf/st['etf_close'] - 1)*100)
    if (int(m), int(d)) >= (7, 9) and (int(m), int(d)) <= (7, 15) and not st.get('dist_done_'+y):
        alerts.append("1321の分配金落ちの日の可能性。分配金を足し戻して前日比を確認")
# ---- 勝敗 ----
for s in S:
    if etf_chg is None: s['res'] = '分'; continue
    s['res'] = '勝' if s['day'] > etf_chg else ('負' if s['day'] < etf_chg else '分')
    s['w'] += s['res'] == '勝'; s['l'] += s['res'] == '負'; s['dr'] += s['res'] == '分'
    k = {'勝':'連勝','負':'連敗'}.get(s['res'])
    if k and s['streak_prev'].endswith(k): s['streak'] = f"{int(s['streak_prev'][:-2])+1}{k}"
    else: s['streak'] = f"1{k}" if k else '-'
win = None if etf_chg is None else me > etf_chg
wins = st['wins'] + (win is True); losses = st['losses'] + (win is False)
series = st['series'] + [{"date": md, "me": r2(st['series'][-1]['me']*(1+me/100)),
                          "etf": r2(st['series'][-1]['etf']*(1+(etf_chg or 0)/100))}]
# ---- 順位・割合 ----
rank = sorted(S, key=lambda s: (-s['w'], -s['ret']))
prev_rank = {s['name']: i+1 for i, s in enumerate(sorted(S, key=lambda s: (-(s['prev_w'] or 0), -s['prev_ret'])))}
moves = []
if st['no'] > 0:
    for i, s in enumerate(rank):
        dlt = prev_rank[s['name']] - (i+1)
        if abs(dlt) >= 2 or (i == 0 and dlt > 0): moves.append(f"{s['name']}が{abs(dlt)}つ{'上げて' if dlt>0 else '下げて'}{i+1}位")
share = sorted(S, key=lambda s: -s['value']); pshare = sorted(S, key=lambda s: -s['prev_value'])
low, plow = share[-1]['name'], pshare[-1]['name']
swap = [f"{s['name']} {pshare.index(s)+1}位→{i+1}位" for i, s in enumerate(share) if pshare.index(s) != i]
over = [f"{s['name']} {s['value']/T*100:.2f}%" for s in S if s['value']/T > 0.15]
long_w = max(S, key=lambda s: int(s['streak'][:-2]) if s['streak'].endswith('連勝') else 0)
movers = [s for s in S if abs(s['day']) >= 2.0]
top, bot = max(S, key=lambda s: s['day']), min(S, key=lambda s: s['day'])
total = td['total']; tchg = total - st['total']; tpct = r2((total/st['total']-1)*100)
# ---- 図 ----
fig_in = dict(no=no, date=date, prev_date=st['date'], me_chg=me, etf_chg=etf_chg if etf_chg is not None else 0,
              total=total, total_chg_yen=tchg, total_chg_pct=tpct, wins=wins, losses=losses, series=series,
              stocks=[{k: s[k] for k in ('name','value','prev_value','ret','prev_ret','day','res','w','l','dr','prev_w','streak')} for s in S])
json.dump(fig_in, open(f"{out}/input.json", 'w'), ensure_ascii=False)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'daily_figs.py'), f"{out}/input.json", out], check=True)
# ---- 本文 ----
res_txt = '【未取得】' if win is None else ('勝ち' if win else '負け')
won = sum(s['res'] == '勝' for s in S)
L = []
L += ["【今日の結果】", f"・総資産: {total:,}円(前日比 {'+' if tchg>=0 else '−'}{abs(tchg):,}円/{sg(tpct)}%)", f"・10銘柄: {sg(me)}%",
      f"・日経平均(配当込み): {'【未取得】' if etf_chg is None else sg(etf_chg)+'%'}", f"・今日の勝負: {res_txt}",
      f"・通算: 私 {series[-1]['me']:.2f}/日経平均 {series[-1]['etf']:.2f}({wins}勝{losses}敗)",
      f"※{y}年{int(m)}月{int(d)}日の終値ベース。起点は12月14日の終値(=100)です。", "※日経平均は配当込み。ETF「1321」の終値で計算しています。", ""]
L += ["■成績ランキング", f"【画像: standings_{date}.png】", f"今日、日経平均に勝ったのは10銘柄のうち{won}銘柄でした。"]
if moves: L.append("順位の動き: " + "、".join(moves[:3]) + ("ほか" if len(moves) > 3 else ""))
L.append("上位3")
L += [f"・{i+1}位 {FULL.get(s['name'], s['name'])} {s['w']}勝{s['l']}敗 {sg(s['ret'])}%" for i, s in enumerate(rank[:3])]
L.append("下位3")
L += [f"・{i+8}位 {FULL.get(s['name'], s['name'])} {s['w']}勝{s['l']}敗 {sg(s['ret'])}%" for i, s in enumerate(rank[7:])]
L += ["", "■今日の主役と足を引っぱった銘柄",
      f"主役は{FULL.get(top['name'], top['name'])}({sg(top['day'])}%)、足を引っぱったのは{FULL.get(bot['name'], bot['name'])}({sg(bot['day'])}%)です。",
      "【値動きの理由: ±2%以上の銘柄だけ調べて、銘柄ごとに1行。(報道)(推定)を付け、見つからなければ「材料は見つからず」。該当なしならこの行を消す】", ""]
L += ["■ルールの判定", f"【画像: holdings_pie_{date}.png】",
      f"・評価額が最下位: {low} {share[-1]['value']:,}円({share[-1]['value']/T*100:.2f}%)" + ("" if low == plow else f"。{plow}から交代しました") + "。月末までは「今の時点の買い増し候補」です",
      f"・割合の順位の入れ替わり: {('、'.join(swap[:3]) + ('ほか' if len(swap) > 3 else '')) if swap else 'なし'}",
      f"・15%超え: {'、'.join(over) if over else 'なし'}",
      f"・今日の売買: {'あり(約定一覧で確認)' if buys else 'なし'}",
      f"・受け取った配当: {', '.join(f'{k} {v:,}円' for k,v in td.get('dividends',{}).items()) or 'なし'}", "",
      "■本音", "【本音: 1〜3行。予想は書かない】", "",
      "前回の記事: 【前回の毎日投稿のURL】", "ルールブック: 【#0 ルールブックのURL】", "",
      "※本記事は投資勧誘を目的としたものではありません。投資判断はご自身の責任でお願いします。", "",
      "#株式投資 #均等保有投資 #投資日記 #日本株 #資産推移"]
open(f"{out}/body.txt", 'w').write("\n".join(L))
# ---- 新しい記録とまとめ ----
new = dict(no=no, date=date, etf_close=etf if etf is not None else st['etf_close'], total=total, wins=wins, losses=losses,
           series=series, stocks={s['name']: dict(code=s['code'], qty=s['qty'], value=s['value'], base_price=st['stocks'][s['name']]['base_price'],
                                                  ret=s['ret'], w=s['w'], l=s['l'], dr=s['dr'], streak=s['streak']) for s in S})
json.dump(new, open(f"{out}/new_state.json", 'w'), ensure_ascii=False, indent=0)
summ = dict(no=no, date=date, folder=f"{date}_{no:02d}", result=res_txt, me=me, etf=etf_chg, wins=wins, losses=losses,
            title_base=f"#{no} {md} 総資産{total:,}円({sg(tpct)}%)。",
            hints=moves + ([f"最下位が{plow}から{low}に交代"] if low != plow else []) +
                  ([f"{long_w['name']}が{long_w['streak']}"] if long_w['streak'][0] not in '1-' else []),
            research=[f"{s['name']}({s['code']}) {sg(s['day'])}%" for s in movers], alerts=alerts)
json.dump(summ, open(f"{out}/summary.json", 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
