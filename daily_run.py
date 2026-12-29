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
# fill.json(金曜は weekly_reasons / weekly_honne / weekly_sources も): {"reasons":["スクエニHD(+2.06%): …(報道)"], "honne":"1〜3行", "hint":"タイトルの一言",
#             "prev_url":"https://note.com/…", "rb_url":"https://note.com/…またはnull", "sources":["https://…"]}
#   ハイライト図(highlight.py prep で 出力フォルダ/hl.json ができている日だけ): "hl_note":["差が開いた理由を2行まで。1行目=日経平均側(報道)、2行目=私の銘柄側"],
#             "hl_comment":"本文用の1〜2文(分かれ目に何があったか)", (理由が見つからない日は hl_note を入れない)
# 出力: final_body.txt(noteに貼る本文) / title.txt / notion.md(Notionページの中身。{{IMG:ファイル名}}を画像に置き換えて使う)
if len(sys.argv) > 1 and sys.argv[1] == '--fill':
    out = sys.argv[2].rstrip('/'); f = json.load(open(sys.argv[3])); sm = json.load(open(f"{out}/summary.json"))
    body = open(f"{out}/body.txt").read().split("\n"); res = []
    hl = None
    if os.path.exists(f"{out}/hl.json"):
        try:
            subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'highlight.py'), 'fig', out, sys.argv[3]], check=True)
            hl = json.load(open(f"{out}/hl.json"))
        except Exception as ex: print("ハイライト図は作れず:", ex, file=sys.stderr)
    for line in body:
        if line == "【ハイライト】" and not hl: continue
        if (line.startswith("■成績ランキング") or line == "【ハイライト】") and hl:
            res += ["■今日の試合の流れ", f"【画像: highlight_{hl['date']}.png】", hl['story'].replace("。勝ち", "。今日は勝ち").replace("。負け", "。今日は負け") + "。"]
            if f.get('hl_comment'): res.append(f['hl_comment'].strip())
            res.append("")
            if line == "【ハイライト】": continue
        if line.startswith("【値動きの理由"):
            res += [f"・{r}" for r in f.get('reasons', [])]
        elif line.startswith("【本音"):
            res.append(f.get('honne', '').strip())
        else:
            res.append(line.replace("【前回の毎日投稿のURL】", f.get('prev_url') or "https://note.com/30toushinikki/n/n3c4861da29a1")
                           .replace("【#0 ルールブックのURL】", f.get('rb_url') or "【#0 ルールブックのURL】"))
    final = "\n".join(res)
    if sm.get('short'):
        n = len("".join(l for l in final.split("前回の記事:")[0].split("\n") if not l.startswith("【画像")))
        if n > 500: print(f"注意: 本文が{n}字。1分で読めるように500字以内に削る", file=sys.stderr)
    title = sm['title_base'] + (f.get('hint') or sm['result'])
    open(f"{out}/final_body.txt", 'w').write(final); open(f"{out}/title.txt", 'w').write(title)
    d = sm['date']; imgs = [("見出し画像", f"thumbnail_{d}.png"), ("「■成績ランキング」の下", f"standings_{d}.png"), ("「■ルールの判定」の下", f"holdings_pie_{d}.png")]
    if sm.get('short'): imgs = imgs[:1]
    if hl: imgs.insert(1, ("「■今日の試合の流れ」の下", f"highlight_{d}.png"))
    N = ['<callout icon="📌" color="yellow_bg">', "本文をコピーしてnoteに貼り、【画像】の場所に下の同名の図(長押しで保存)を入れてください。サムネイルは見出し画像。", "</callout>", "",
         f"タイトル案: **{title}**", "", "## 画像(長押しで保存してnoteに入れる)", ""]
    for lab, fn in imgs: N += [f"{lab}: {fn}", "{{IMG:" + fn + "}}", ""]
    N += ["## 本文(noteにそのまま貼れる形)", "", "```plain text", final, "```"]
    if f.get('sources'): N += ["", "出典(値動きの理由)"] + [f"- {u}" for u in f['sources']]
    open(f"{out}/notion.md", 'w').write("\n".join(N))
    res_w = {}
    if sm.get('weekly'):
        wk = sm['weekly']; WB = []
        for line in open(f"{out}/weekly_body.txt").read().split("\n"):
            if line.startswith("【週の理由"): WB += [f"・{r}" for r in f.get('weekly_reasons', [])]
            elif line.startswith("【週の本音"): WB.append(f.get('weekly_honne', '').strip())
            else: WB.append(line.replace("【前回の毎日投稿のURL】", f.get('prev_url') or "https://note.com/30toushinikki/n/n3c4861da29a1")
                                .replace("【#0 ルールブックのURL】", f.get('rb_url') or "【#0 ルールブックのURL】"))
        wf = "\n".join(WB); open(f"{out}/weekly_final.txt", 'w').write(wf); open(f"{out}/weekly_title.txt", 'w').write(wk['title'])
        M = ['<callout icon="📌" color="yellow_bg">', "週間まとめ。本文をコピーしてnoteに貼り、【画像】の場所に下の同名の図(長押しで保存)を入れてください。サムネイルは見出し画像。", "</callout>", "",
             f"タイトル案: **{wk['title']}**", "", "## 画像(長押しで保存してnoteに入れる)", "",
             f"見出し画像: thumbnail_weekly_{d}.png", "{{IMG:" + f"thumbnail_weekly_{d}.png" + "}}", "",
             f"「■今週の勝敗表」の下: week_chart_{d}.png", "{{IMG:" + f"week_chart_{d}.png" + "}}", "",
             "## 本文(noteにそのまま貼れる形)", "", "```plain text", wf, "```"]
        if f.get('weekly_sources'): M += ["", "出典(値動きの理由)"] + [f"- {u}" for u in f['weekly_sources']]
        open(f"{out}/weekly_notion.md", 'w').write("\n".join(M)); res_w = {"weekly_title": wk['title'], "weekly_notion_md": f"{out}/weekly_notion.md"}
    print(json.dumps(dict({"title": title, "notion_md": f"{out}/notion.md", "images": [fn for _, fn in imgs]}, **res_w), ensure_ascii=False)); sys.exit(0)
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
# ---- 今日の記録(節目) ----
records = []
for s in S:
    n = int(s['streak'][:-2]) if s['streak'][:-2].isdigit() else 0
    if n >= 3: records.append(f"{s['name']}が{s['streak']}")
lowd = (st.get('low', {}).get('days', 0) + 1) if st.get('low', {}).get('name') == share[-1]['name'] else 1
if lowd >= 3: records.append(f"{share[-1]['name']}が{lowd}日連続で最下位")
lead_now = series[-1]['me'] > series[-1]['etf']; lead_prev = series[-2]['me'] > series[-2]['etf']
if lead_now != lead_prev: records.append("通算で日経平均を逆転" if lead_now else "通算で日経平均に逆転された")
if int(td['total'] // 100000) != int(st['total'] // 100000):
    records.append(f"総資産が{int(td['total'] // 100000) * 10}万円台に" + ("乗せた" if td['total'] > st['total'] else "下がった"))
for s in S:
    sh = s['value'] / T * 100
    if sh >= 13: records.append(f"{s['name']}の割合が{sh:.1f}%(15%で売る目安)")
total = td['total']; tchg = total - st['total']; tpct = r2((total/st['total']-1)*100)
# ---- 番外(10銘柄の外。勝負には入れない) ----
EXTRA = {"4755": "楽天グループ"}
extra_out = {}; extra_lines = []
for code, name in EXTRA.items():
    if code not in td.get('extra', {}) or name not in st.get('extra', {}): continue
    qty, val = td['extra'][code]; p = st['extra'][name]
    pr = val/qty; dday = r2((pr/(p['value']/p['qty'])-1)*100); ret = r2((pr/p['base_price']-1)*100)
    if etf_chg is None: res = '分'
    else: res = '勝' if dday > etf_chg else ('負' if dday < etf_chg else '分')
    w, l, dr = p['w'] + (res == '勝'), p['l'] + (res == '負'), p['dr'] + (res == '分')
    k = {'勝': '連勝', '負': '連敗'}.get(res)
    stv = (f"{int(p['streak'][:-2])+1}{k}" if k and p['streak'].endswith(k) else (f"1{k}" if k else '-'))
    extra_out[name] = dict(code=code, qty=qty, value=val, base_price=p['base_price'], w=w, l=l, dr=dr, streak=stv)
    extra_lines.append(f"・{name}: 今日{sg(dday)}%(日経平均に{ {'勝':'勝ち','負':'負け','分':'引き分け'}[res] })、12/14から{sg(ret)}%、通算{w}勝{l}敗、{stv}")
    if stv[:-2].isdigit() and int(stv[:-2]) >= 3: records.append(f"番外の{name}が{stv}")
# ---- 図 ----
fig_in = dict(no=no, date=date, prev_date=st['date'], me_chg=me, etf_chg=etf_chg if etf_chg is not None else 0,
              record=(records[0] if records else ''), total=total, total_chg_yen=tchg, total_chg_pct=tpct, wins=wins, losses=losses, series=series,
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
if records: L.append("今日の記録: " + "、".join(records[:3]))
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
      ] + ((["■番外: 楽天グループ(勝負の外。株主優待が目的)"] + extra_lines + [""]) if extra_lines else []) + [
      "■本音", "【本音: 1〜3行。予想は書かない】", "",
      "前回の記事: 【前回の毎日投稿のURL】", "ルールブック: 【#0 ルールブックのURL】", "",
      "※本記事は投資勧誘を目的としたものではありません。投資判断はご自身の責任でお願いします。", "",
      "#株式投資 #均等保有投資 #投資日記 #日本株 #資産推移"]
# ---- 2027年からの本文: 1分(500字)で読める長さにする。サムネイルは数字なし(thumb.py) ----
#   events(逆転・連勝の節目・全勝全敗・売買)は、タイトルと本音で何を書くかのヒント
def run_len(ws):
    n = 0
    for v in reversed(ws):
        if v is None or v != ws[-1]: break
        n += 1
    return n
past = [e['win'] for e in st.get('log', [])]
lost = sum(s['res'] == '負' for s in S); events = []
if lead_now != lead_prev: events.append("通算の逆転")
if win is not None:
    n = run_len(past + [win]); pn = run_len(past) if past else 0
    if n == 3 or (n and n % 5 == 0): events.append(f"{n}連{'勝' if win else '敗'}")
    elif pn >= 3 and past[-1] != win: events.append(f"{pn}連{'勝' if past[-1] else '敗'}でストップ")
if won == len(S): events.append("10銘柄すべてが勝ち")
if lost == len(S): events.append("10銘柄すべてが負け")
if any(s['qty'] != st['stocks'][s['name']]['qty'] for s in S): events.append("売買した日")
short = date >= "2027-01-01"
if short:
    L = ["【本音: 1〜3行。予想は書かない】", "",
         "【今日の結果】", f"・今日の勝負: {res_txt}(私 {sg(me)}% / 日経平均(配当込み) {'【未取得】' if etf_chg is None else sg(etf_chg)+'%'})",
         f"・総資産: {total:,}円(前日比 {'+' if tchg>=0 else '−'}{abs(tchg):,}円)", f"・通算: {wins}勝{losses}敗"]
    tr = [f"{s['name']} {st['stocks'][s['name']]['qty']}→{s['qty']}株" for s in S if s['qty'] != st['stocks'][s['name']]['qty']]
    if tr: L.append("・今日の売買: " + "、".join(tr))
    if div: L.append(f"・受け取った配当: {', '.join(f'{k} {v:,}円' for k, v in td['dividends'].items())}")
    L += ["", "【ハイライト】",
          f"主役は{FULL.get(top['name'], top['name'])}({sg(top['day'])}%)、足を引っぱったのは{FULL.get(bot['name'], bot['name'])}({sg(bot['day'])}%)です。"]
    if movers: L.append("【値動きの理由: ±2%以上の銘柄だけ、1行ずつ。(報道)(推定)を付ける】")
    L += ["", "順位表と保有割合は、" + ("今週の週次報告" if datetime.date(int(y), int(m), int(d)).weekday() == 4 else "金曜日の週次報告") + "にまとめます。", "",
          f"※{y}年{int(m)}月{int(d)}日の終値ベース。日経平均は配当込みで、ETF「1321」の終値で計算しています。", "",
          "前回の記事: 【前回の毎日投稿のURL】", "ルールブック: 【#0 ルールブックのURL】", "",
          "※本記事は投資勧誘を目的としたものではありません。投資判断はご自身の責任でお願いします。", "",
          "#株式投資 #均等保有投資 #投資日記 #日本株 #資産推移"]
    import thumb
    WC1 = {True: thumb.RED, False: thumb.GRN}.get(None if etf_chg is None or me == etf_chg else win, thumb.GRY)
    word = "結果は、\n本文で。" if etf_chg is None else thumb.phrase(me, etf_chg, past + [None if me == etf_chg else win], [s['res'] for s in S], lead_now, lead_prev)
    thumb.draw(f"{out}/thumbnail_{date}.png", word, [e['me'] for e in series], [e['etf'] for e in series], WC1)
open(f"{out}/body.txt", 'w').write("\n".join(L))
# ---- 新しい記録とまとめ ----
new = dict(no=no, date=date, etf_close=etf if etf is not None else st['etf_close'], total=total, wins=wins, losses=losses,
           series=series, stocks={s['name']: dict(code=s['code'], qty=s['qty'], value=s['value'], base_price=st['stocks'][s['name']]['base_price'],
                                                  ret=s['ret'], w=s['w'], l=s['l'], dr=s['dr'], streak=s['streak']) for s in S})
if extra_out: new['extra'] = extra_out
elif st.get('extra'): new['extra'] = st['extra']
ym = date[:7]; mo = st.get('month') if st.get('month', {}).get('ym') == ym else {"ym": ym, "w": 0, "l": 0, "start_me": st['series'][-1]['me'], "start_etf": st['series'][-1]['etf'], "start_total": st['total']}
mo = dict(mo, w=mo['w'] + (win is True), l=mo['l'] + (win is False), end_me=series[-1]['me'], end_etf=series[-1]['etf'], end_total=td['total'])
if st.get('month') and st['month'].get('ym') != ym: new['prev_month'] = st['month']
elif st.get('prev_month'): new['prev_month'] = st['prev_month']
new['month'] = mo
new['low'] = {"name": share[-1]['name'], "days": lowd}
new['log'] = (st.get('log', []) + [{"date": date, "me": me, "etf": etf_chg, "win": win, "rec": records, "tv": T, "div": div, "day": {s['name']: s['day'] for s in S}}])[-25:]
new['div_total'] = st.get('div_total', 0) + div
json.dump(new, open(f"{out}/new_state.json", 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- 週末まとめ(金曜日だけ) ----
weekly = None
dt = datetime.date(int(y), int(m), int(d))
if dt.weekday() == 4:
    monday = dt - datetime.timedelta(days=4)
    W = [e for e in new['log'] if datetime.date.fromisoformat(e['date']) >= monday]
    def chain(vals):
        x = 1.0
        for v in vals: x *= 1 + (v or 0)/100
        return r2((x-1)*100)
    wme, wetf = chain(e['me'] for e in W), chain(e['etf'] for e in W)
    ww = sum(e['win'] is True for e in W); wl = sum(e['win'] is False for e in W)
    sw = {n: chain(e['day'].get(n, 0) for e in W) for n in NAMES.values()}
    mvp = max(sw, key=sw.get); worst = min(sw, key=sw.get)
    wrec = []
    for e in W:
        for r in e.get('rec', []):
            if r not in wrec: wrec.append(r)
    wno = (st.get('week_no', 0) + 1)
    new['week_no'] = wno
    rng = f"{monday.month}/{monday.day}〜{md}"
    wres = '勝ち越し' if ww > wl else ('負け越し' if ww < wl else '五分')
    weekly = dict(no=wno, range=rng, me=wme, etf=wetf, ww=ww, wl=wl, mvp=mvp, mvp_v=sw[mvp], worst=worst, worst_v=sw[worst],
                  title=f"週間まとめ #W{wno} {rng} 私 {sg(wme)}% vs 日経平均 {sg(wetf)}%。今週のMVPは{FULL.get(mvp, mvp)}")
    WL = ["【今週の結果】", f"・10銘柄: {sg(wme)}%", f"・日経平均(配当込み): {sg(wetf)}%",
          f"・今週の勝負: {ww}勝{wl}敗({wres})", f"・通算: 私 {series[-1]['me']:.2f}/日経平均 {series[-1]['etf']:.2f}({wins}勝{losses}敗)",
          f"※{rng}の終値ベース。起点は12月14日の終値(=100)です。", "※日経平均は配当込み。ETF「1321」の終値で計算しています。", "",
          "■今週の勝敗表", f"【画像: week_chart_{date}.png】"]
    WD = "月火水木金土日"
    def _md(e): dd = datetime.date.fromisoformat(e['date']); return f"{dd.month}/{dd.day}({WD[dd.weekday()]})"
    WL += [f"・{_md(e)} {'勝ち' if e['win'] else ('負け' if e['win'] is False else '-')} 差 {sg(e['me'] - (e['etf'] or 0))}ポイント(私 {sg(e['me'])}% / 日経平均 {sg(e['etf'] or 0)}%)" for e in W]
    if W:
        cl = min(W, key=lambda e: abs(e['me'] - (e['etf'] or 0)))
        WL.append(f"→ {ww}勝{wl}敗。いちばんの接戦は{_md(cl)}の{abs(e_d := cl['me'] - (cl['etf'] or 0)):.2f}ポイント差({'勝ち' if cl['win'] else '負け'})")
    WL += ["", "■今週のMVPとワースト", f"・MVP: {FULL.get(mvp, mvp)}({sg(sw[mvp])}%)", f"・ワースト: {FULL.get(worst, worst)}({sg(sw[worst])}%)",
           "【週の理由: MVPとワーストの値動きの理由を1行ずつ。(報道)(推定)。見つからなければ「材料は見つからず」】", ""]
    WL += ["■今週の記録"] + ([f"・{r}" for r in wrec] or ["・特になし"]) + ["",
           "■ルールの判定", f"・今の時点の買い増し候補(評価額が最下位): {low}", "・判断は月末の評価額で行い、翌月の初めに売買します", "",
           "■本音", "【週の本音: 1〜3行。予想は書かない】", "",
           "前回の記事: 【前回の毎日投稿のURL】", "ルールブック: 【#0 ルールブックのURL】", "",
           "※本記事は投資勧誘を目的としたものではありません。投資判断はご自身の責任でお願いします。", "",
           "#株式投資 #均等保有投資 #投資日記 #日本株 #資産推移"]
    open(f"{out}/weekly_body.txt", 'w').write("\n".join(WL))
    json.dump(new, open(f"{out}/new_state.json", 'w'), ensure_ascii=False, separators=(',', ':'))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, glob
    from matplotlib import font_manager as fm
    from matplotlib.patches import FancyBboxPatch
    for p in glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc'): fm.fontManager.addfont(p)
    plt.rcParams['font.family'] = 'Noto Sans CJK JP'
    RED, GRN, GRY, INK, SUB = '#d62c2c', '#1f9d55', '#9aa0a6', '#222222', '#777777'
    labs = [f"{datetime.date.fromisoformat(e['date']).month}/{datetime.date.fromisoformat(e['date']).day}" for e in W]
    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100); import numpy as np; x = np.arange(len(W))
    ax.bar(x-0.18, [e['me'] for e in W], 0.34, color=[RED if e['win'] else GRN for e in W], label='私(10銘柄)')
    ax.bar(x+0.18, [e['etf'] or 0 for e in W], 0.34, color=GRY, label='日経平均(配当込み)')
    for i, e in enumerate(W):
        ax.text(i-0.18, e['me'] + (0.05 if e['me'] >= 0 else -0.05), f"{sg(e['me'])}%", ha='center', va='bottom' if e['me'] >= 0 else 'top', fontsize=12, fontweight='bold', color=RED if e['win'] else GRN)
        ax.text(i, ax.get_ylim()[1] if False else 0, "", fontsize=1)
    ax.axhline(0, color='#555', lw=1); ax.set_xticks(x, [f"{l}\n{'勝ち' if e['win'] else '負け'}" for l, e in zip(labs, W)], fontsize=14)
    ax.set_yticks([]); [ax.spines[k].set_visible(False) for k in ['top', 'right', 'left']]; ax.legend(frameon=False, fontsize=13, loc='upper right')
    fig.text(0.03, 0.94, f"今週の勝敗表（#W{wno} {rng}）", fontsize=24, fontweight='bold', color=INK)
    fig.text(0.03, 0.89, f"毎日の前日比。今週は{ww}勝{wl}敗、週の成績は 私 {sg(wme)}% / 日経平均 {sg(wetf)}%", fontsize=14, color=SUB)
    fig.text(0.03, 0.02, f"{rng}の終値ベース", fontsize=11, color=SUB)
    plt.subplots_adjust(top=0.84, bottom=0.12); fig.savefig(f"{out}/week_chart_{date}.png"); plt.close(fig)
    win_w = wme > wetf; WC = RED if win_w else GRN
    fig = plt.figure(figsize=(12.8, 6.7), dpi=100)
    fig.patches.append(plt.Rectangle((0, 0.985), 1, 0.015, transform=fig.transFigure, fc=RED, ec='none'))
    fig.text(0.05, 0.84, f"週間まとめ #W{wno}", fontsize=40, fontweight='bold', color=INK)
    fig.text(0.05, 0.75, f"{rng}　均等保有投資 vs 日経平均", fontsize=20, color=SUB)
    bx = fig.add_axes([0.05, 0.40, 0.40, 0.25]); bx.axis('off')
    bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.08", fc=WC, ec='none', transform=bx.transAxes))
    bx.text(0.5, 0.5, f"今週は{'勝ち' if win_w else '負け'}", fontsize=44, fontweight='bold', color='white', ha='center', va='center', transform=bx.transAxes)
    fig.text(0.05, 0.27, f"私 {sg(wme)}%　/　日経平均 {sg(wetf)}%", fontsize=24, fontweight='bold', color=INK)
    fig.text(0.05, 0.15, f"今週 {ww}勝{wl}敗　通算 {wins}勝{losses}敗", fontsize=22, color=INK)
    fig.text(0.55, 0.55, "今週のMVP", fontsize=20, color=SUB); fig.text(0.55, 0.44, f"{mvp}", fontsize=38, fontweight='bold', color=RED)
    fig.text(0.55, 0.36, f"{sg(sw[mvp])}%", fontsize=24, fontweight='bold', color=col(sw[mvp]) if False else (RED if sw[mvp] > 0 else GRN))
    fig.text(0.55, 0.22, f"ワースト: {worst} {sg(sw[worst])}%", fontsize=18, color=SUB)
    fig.savefig(f"{out}/thumbnail_weekly_{date}.png"); plt.close(fig)
    if short:
        n = len(W) + 1
        word = "今週は、\n引き分け。" if wme == wetf else ("今週は、\n勝った。" if win_w else "今週は、\n負けた。")
        thumb.draw(f"{out}/thumbnail_weekly_{date}.png", word, [e['me'] for e in series[-n:]], [e['etf'] for e in series[-n:]], thumb.GRY if wme == wetf else WC)
summ = dict(no=no, short=short, events=events, date=date, folder=f"{date}_{no:02d}", result=res_txt, me=me, etf=etf_chg, wins=wins, losses=losses,
            title_base=f"#{no} {md} 総資産{total:,}円({sg(tpct)}%)。",
            hints=records + moves + ([f"最下位が{plow}から{low}に交代"] if low != plow else []) +
                  ([f"{long_w['name']}が{long_w['streak']}"] if long_w['streak'][0] not in '1-' else []),
            research=[f"{s['name']}({s['code']}) {sg(s['day'])}%" for s in movers], alerts=alerts, records=records,
            weekly=(dict(weekly, research=[weekly['mvp'], weekly['worst']]) if weekly else None))
# ---- Notion「日次データ」の1行(毎日そのまま追加する) ----
row = {"日付": f"#{no} {date}", "date:日:start": date, "date:日:is_datetime": 0, "No": no,
       "勝敗": {True: "勝ち", False: "負け", None: "引き分け"}[win] if etf_chg is not None else "引き分け",
       "私 前日比%": me, "通算勝": wins, "通算負": losses, "私 指数": series[-1]['me'], "日経平均 指数": series[-1]['etf'],
       "総資産": total, "10銘柄評価額": T, "配当": div, "首位": rank[0]['name'], "評価額最下位": low, "記録": " / ".join(records)}
if etf_chg is not None: row["日経平均 前日比%"] = etf_chg; row["1321終値"] = etf
trades = []
for s in S:
    row[s['name']] = s['value']; row[s['name'] + " 株数"] = s['qty']
    pq = st['stocks'][s['name']]['qty']
    if s['qty'] != pq: trades.append(f"{s['name']} {pq}→{s['qty']}株({'+' if s['qty'] > pq else '−'}{abs(s['qty']-pq)})")
for name, v in extra_out.items():
    row[name] = v['value']; row[name + " 株数"] = v['qty']
    pq = st['extra'][name]['qty']
    if v['qty'] != pq: trades.append(f"{name} {pq}→{v['qty']}株({'+' if v['qty'] > pq else '−'}{abs(v['qty']-pq)})")
row["売買"] = " / ".join(trades)
json.dump(row, open(f"{out}/notion_row.json", 'w'), ensure_ascii=False)
json.dump(summ, open(f"{out}/summary.json", 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
