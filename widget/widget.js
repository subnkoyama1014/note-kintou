// オルカン(eMAXIS Slim 全世界株式)の買い時を 0〜100 点で表す。点が高いほど、過去の値動きと比べて安い。
// 点数 = 最高値からの下落率(60点満点、-20%で満点) + 200日平均との差(40点満点、+10%で0点、-10%で満点)
const settingsOf = ctx => ctx.settings ?? Object.fromEntries(Object.entries(widget.settings).map(([key, s]) => [key, s.default]));
const DATA = "https://www.am.mufg.jp/fund_file/chart/chart_data_253425.js", PAGE = "https://www.am.mufg.jp/fund/253425.html";
const BANDS = ["高値圏", "ふつう", "やや買い時", "買い時", "強い買い時"], RANGES = ["0〜19点", "20〜39点", "40〜59点", "60〜79点", "80点以上"];
const PERIODS = { "3か月": 62, "6か月": 125, "1年": 250, "3年": 750 };
const clamp = x => Math.max(0, Math.min(1, x));
const scoreOf = (down, gap) => Math.round(60 * clamp(-down / 0.2) + 40 * clamp((0.1 - gap) / 0.2));
const bandOf = score => Math.min(4, Math.floor(score / 20));

const FULL = { maxWidth: "infinity", maxHeight: "infinity" }, LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, ground = { light: "#FFFFFF", dark: "#1F1F1F" };
const BLUE = { light: "#2563EB", dark: "#6EA0FF" }, GREEN = { light: "#15803D", dark: "#4ADE80" }, TRACK = { color: ink, opacity: 0.16 };
const root = { containerBackground: { linear: [ground, ground] }, tint: BLUE, color: ink, lineGap: 3, padding: 4, ...FULL };
const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o });
const second = (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o });
const accent = score => (score >= 40 ? GREEN : BLUE);
const yen = v => Math.round(v).toLocaleString("ja-JP") + "円";
const pct = v => { const n = (Math.abs(v) * 100).toFixed(1); return (n === "0.0" ? "" : v < 0 ? "−" : "+") + n + "%"; };
const md = d => +d.slice(4, 6) + "/" + +d.slice(6, 8);

// 0〜100 の目盛り。20点ごとに1区切り
const meter = (score, w, h) => { const seg = (w - 16) / 5;
  return HStack({ spacing: 4, width: w, height: h, accentable: true, label: "100点中" + score + "点" }, BANDS.map((_, i) =>
    ZStack({ align: "leading", width: seg, height: h, clip: "capsule" }, Rectangle({ fill: TRACK, width: seg, height: h }),
      score > i * 20 ? Rectangle({ fill: accent(score), width: seg * clamp((score - i * 20) / 20), height: h }) : null))); };
const hero = (s, font) => t(s.score + "点", font, "bold", { contentTransition: "numericText", accentable: true });
const verdict = (s, font) => t(BANDS[bandOf(s.score)], font, "semibold", { color: accent(s.score) });
const chart = (ctx, w, h) => { const p = settingsOf(ctx).timePeriod, n = PERIODS[p] ?? 250;
  const data = n > 250 ? ctx.state.long : ctx.state.year.slice(-n), step = Math.ceil(data.length / 125);
  const thin = data.filter((_, i) => (data.length - 1 - i) % step === 0);
  return Chart({ type: "line", data: thin, color: BLUE, lineWidth: 2, fill: { from: 0.2, to: 0 }, mark: { at: -1, dot: 8 }, xAxis: false, yAxis: false, width: w, height: h, label: "基準価額の推移、" + p }); };
const row = (label, value, font, h) => HStack({ spacing: 8, height: h, maxWidth: "infinity" }, second(label, font, LEFT), t(value, font, "semibold", { monospacedDigit: true, fixedSize: true }));
const facts = (s, font, h, wide) => Link(PAGE, VStack({ spacing: 0, maxWidth: "infinity" },
  row(wide ? "最高値" + yen(s.peak) + "から" : "最高値から", pct(s.down), font, h),
  row("200日平均から", pct(s.gap), font, h),
  row((wide ? "基準価額 " : "価額 ") + md(s.date), yen(s.price), font, h)));
const again = () => Button({ action: "refresh" }, Icon("arrow-clockwise", { label: "更新", font: 17, color: gray, width: 32, height: 32, frameAlign: "trailing" }));
const head = (font, button = true) => HStack({ spacing: 8, height: 32, maxWidth: "infinity" }, t("オルカンの買い時", font, "semibold", LEFT), button ? again() : null);
// 点数ごとに、過去の営業日の何%がそこに入ったか
const spread = (s, w, h) => VStack({ align: "leading", spacing: 0, width: w, height: h }, second("過去の点数の割合(" + s.since + "年から)", 15, { height: 24 }),
  s.share.map((v, i) => { const on = i === bandOf(s.score), bw = w - 84 - 48;
    return HStack({ spacing: 0, height: (h - 24) / 5 }, t(RANGES[i], 13, on ? "semibold" : "regular", { width: 84, frameAlign: "leading", color: on ? ink : gray }),
      HStack({ width: bw, frameAlign: "leading" }, RoundedRectangle({ radius: 3, width: Math.max(4, bw * v / Math.max(...s.share)), height: 12, fill: on ? accent(s.score) : { color: ink, opacity: 0.25 } })),
      t(v < 1 ? "1%未満" : Math.round(v) + "%", 13, on ? "semibold" : "regular", { width: 48, frameAlign: "trailing", color: on ? ink : gray })); }));
const top = (ctx, s, w, ch, button) => [head(17, button), HStack({ spacing: 12, align: "baseline", height: 42, margin: { bottom: 6 } }, hero(s, 34), verdict(s, 20)), meter(s.score, w, 12),
  HStack({ height: 20, margin: { top: 8 }, maxWidth: "infinity" }, second("基準価額の推移", 13, LEFT), second(settingsOf(ctx).timePeriod, 13)), chart(ctx, w, ch)];

widget = {
  layout: 2,
  settings: { timePeriod: { title: "グラフの期間", type: "list", choices: Object.keys(PERIODS), default: "1年" } },
  initialState: { now: null, year: [], long: [] }, refreshMinutes: 180,
  async load(ctx) {
    const r = await fetch(DATA);
    if (!r.ok) throw new Error("HTTP " + r.status + " for fund prices: " + (await r.text()).slice(0, 200));
    const rows = ((await r.json()).ROWS ?? []).filter(x => x.REINVEST_BASE_PRICE > 0 && x.BASE_DATE);
    if (rows.length < 400) throw new Error("no fund prices");
    const v = rows.map(x => x.REINVEST_BASE_PRICE), days = [0, 0, 0, 0, 0];
    let peak = 0, sum = 0, down = 0, gap = 0, score = 0;
    v.forEach((x, i) => {
      peak = Math.max(peak, x); sum += x - (i >= 200 ? v[i - 200] : 0);
      if (i < 199) return;
      down = x / peak - 1; gap = x / (sum / 200) - 1; score = scoreOf(down, gap); days[bandOf(score)]++;
    });
    const last = rows[rows.length - 1], total = v.length - 199;
    ctx.state.now = { date: String(last.BASE_DATE), price: last.BASE_PRICE ?? last.REINVEST_BASE_PRICE, peak, down, gap, score, share: days.map(d => d / total * 100), since: String(rows[199].BASE_DATE).slice(0, 4) };
    ctx.state.year = v.slice(-250);
    ctx.state.long = v.slice(-750).filter((_, i, a) => (a.length - 1 - i) % 6 === 0);
  },
  leftOut: { small: ["refresh"] },
  actions: { async refresh(ctx) { await widget.load(ctx); } },
  render(ctx) {
    const s = ctx.state.now, f = ctx.family, w = ctx.width - 40, h = ctx.height - 40, col = { ...root, align: "leading", spacing: 0 };
    if (!s) return VStack({ ...col, align: "center", spacing: 12 }, Icon("chart-line", { font: 48, style: "duotone", color: BLUE }), t("オルカンの買い時", 13, "semibold"), second(ctx.loadError ? "データなし" : "取得中", 13));
    if (f === "small") return VStack(col, second("オルカンの買い時", 13), hero(s, 34), verdict(s, 17), Spacer({ minLength: 0 }), meter(s.score, w, 10), second("最高値から" + pct(s.down), 13, { margin: { top: 8 }, minScale: 0.9 }));
    if (f === "medium") return VStack(col, head(15), HStack({ spacing: 20, align: "top", height: h - 32, maxWidth: "infinity" },
      VStack({ align: "leading", spacing: 0, width: 116, height: h - 32 }, hero(s, 34), verdict(s, 15), Spacer({ minLength: 0 }), meter(s.score, 116, 10)),
      VStack({ spacing: 4, height: h - 32, maxWidth: "infinity" }, facts(s, 13, 22), chart(ctx, w - 136, h - 32 - 70))));
    if (f === "extraWide") { const cw = (w - 32) / 2; return HStack({ ...root, spacing: 32, align: "top" },
      VStack({ align: "leading", spacing: 0, width: cw, height: h }, top(ctx, s, cw, h - 120, false)),
      VStack({ align: "leading", spacing: 16, width: cw, height: h }, HStack({ height: 32, maxWidth: "infinity" }, second("今の値", 15, LEFT), again()), facts(s, 15, 32, true), spread(s, cw, h - 160))); }
    const xl = f === "extraLarge", extra = xl ? 180 : 0;
    return VStack(col, top(ctx, s, w, h - 120 - 104 - extra), VStack({ height: 96, margin: { top: 8 }, maxWidth: "infinity" }, facts(s, 15, 32, true)), xl ? VStack({ margin: { top: 16 } }, spread(s, w, 164)) : null);
  },
  lockScreen: {
    circular: ctx => { const s = ctx.state.now; return s ? Gauge({ value: s.score, max: 100, valueLabel: String(s.score), label: "買い時", style: "circularCapacity" }) : Icon("chart-line", { font: 24, label: "オルカンの買い時" }); },
    rectangular: ctx => { const s = ctx.state.now; return VStack({ align: "leading", spacing: 0, ...LEFT }, Text("オルカンの買い時", { font: 15, weight: "semibold", lineLimit: 1 }),
      Text(s ? s.score + "点 " + BANDS[bandOf(s.score)] : "取得中", { font: 15, lineLimit: 1 }), s ? Text("最高値から" + pct(s.down), { font: 15, lineLimit: 1, minScale: 0.6 }) : null); },
    inline: ctx => { const s = ctx.state.now; return Text(s ? "オルカン " + s.score + "点 " + BANDS[bandOf(s.score)] : "オルカン 取得中"); },
  },
  extraWide: ctx => widget.render(ctx),
};
