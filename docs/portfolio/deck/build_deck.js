/* ClauseCheck final-exam deck generator.
 * Run from a folder that has pptxgenjs@3.12.0, react-icons@5.3.0, react@18.3.1,
 * react-dom@18.3.1, sharp@0.33.5 installed (see DECK_NODE_MODULES below):
 *   node build_deck.js
 */
const path = require("path");
const Module = require("module");
const NM = process.env.DECK_NODE_MODULES ||
  "C:/Users/user/AppData/Local/Temp/claude/af1e354041d8724b/c5ae6e60-4a76-435c-89df-efbcd7a0e813/scratchpad/deckbuild/node_modules";
const req = Module.createRequire(path.join(NM, "x.js"));
const pptxgen = req("pptxgenjs");
const React = req("react");
const ReactDOMServer = req("react-dom/server");
const sharp = req("sharp");
const lu = req("react-icons/lu");
const SKILL = process.env.PPTX_SKILL ||
  "C:/Users/user/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/afd74913-c13d-40b8-8d1b-a7594d8b5ed0/f82a20b6-e7c4-4df6-90a3-dd831ba5de16/skills/pptx";
const { applyTheme } = require(SKILL + "/scripts/apply_theme.js");

const ROOT = process.env.DECK_ROOT || "C:/Users/user/contract-risk-assistant/docs/portfolio";
const CH = ROOT + "/charts/";
const SH = ROOT + "/screenshots/";
const OUT = ROOT + "/deck/ClauseCheck_Final_Presentation.pptx";

const THEME = {
  name: "ClauseCheck",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1E22", lt1: "FFFFFF", dk2: "0F1216", lt2: "F0F0EC",
    accent1: "1D5B94", accent2: "86B4E3", accent3: "A3261C",
    accent4: "865100", accent5: "2D6930", accent6: "5C6168",
    hlink: "1D5B94", folHlink: "174A7A",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "ClauseCheck: AI contract risk review";
pres.author = "ClauseCheck team";
const C = pres.SchemeColor;

const INK = C.text1, WHITE = C.background1;
const PETROL = C.accent1, SKY = C.accent2, HIGH = C.accent3, MED = C.accent4, LOW = C.accent5, MUTED = C.accent6;
const TINT = "E6EEF6", LINE = "DCDCD6", SURFACE = "161A20", DLINE = "3A4048";

const FOOT = "ClauseCheck · IT Project Management Final · Team [№]";
const LM = 0.5, CW = 12.333, CY = 1.75; // left margin, content width, content top
const SECTIONS = [["Problem", "Kopbergen A."], ["Plan", "Manarbekuly A."], ["Product", "Makhambet Y."], ["Quality", "Altynbek M."], ["Results", "Dinmukhamed Z."]];
// running example used across the deck
const EXAMPLE = "Freelance agreement: Northwind Studios ↔ Jordan Reyes";

// ---------- layouts ----------
function ph(name, type, x, y, w, h, fontSize, bold, color) {
  return { placeholder: { options: { name, type, x, y, w, h, fontSize, bold, color, align: "left", valign: "top", margin: 0 }, text: "" } };
}
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: "0F1216" },
  objects: [
    ph("title", "title", 0.5, 1.0, 6.2, 1.0, 54, true, WHITE),
    ph("body", "body", 0.5, 2.05, 6.2, 0.6, 28, false, SKY),
  ],
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: "0F1216" },
  objects: [ph("title", "title", 0.5, 0.45, CW, 1.1, 36, true, WHITE)],
  slideNumber: { x: 11.83, y: 7.0, w: 1.0, h: 0.3, fontSize: 11, color: "9AA0A8", align: "right", valign: "middle", margin: 0 },
});
pres.defineSlideMaster({
  title: "CONTENT_TITLE_ONLY",
  background: { color: "FFFFFF" },
  objects: [
    ph("title", "title", 0.5, 0.45, CW, 1.1, 34, true, INK),
    { text: { text: FOOT, options: { x: 0.5, y: 7.0, w: 9, h: 0.3, fontSize: 11, color: MUTED, align: "left", valign: "middle", margin: 0 } } },
  ],
  slideNumber: { x: 11.83, y: 7.0, w: 1.0, h: 0.3, fontSize: 11, color: MUTED, align: "right", valign: "middle", margin: 0 },
});

// ---------- helpers ----------
const iconCache = {};
async function iconPng(name, color = "#FFFFFF") {
  const key = name + color;
  if (iconCache[key]) return iconCache[key];
  const comp = lu["Lu" + name];
  if (!comp) throw new Error("missing icon " + name);
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(comp, { color, size: 256 }));
  const buf = await sharp(Buffer.from(svg), { density: 300 }).resize(256, 256).png().toBuffer();
  return (iconCache[key] = "image/png;base64," + buf.toString("base64"));
}
async function icon(s, name, x, y, d = 0.6, fill = PETROL, alt) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: "Icon circle " + name });
  const g = d * 0.52;
  s.addImage({ data: await iconPng(name), x: x + (d - g) / 2, y: y + (d - g) / 2, w: g, h: g, altText: alt || name + " icon", objectName: "Icon " + name });
}
function tx(s, t, x, y, w, h, o = {}) {
  s.addText(t, Object.assign({ x, y, w, h, isTextBox: true, margin: 0, valign: "top", fontSize: 18, color: INK }, o));
}
function panel(s, x, y, w, h, fill = TINT, name = "Panel", extra = {}) {
  s.addShape(pres.ShapeType.roundRect, Object.assign({ x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: name }, extra));
}
function stat(s, num, label, x, y, w, size = 44, color = PETROL, numH, labelColor = MUTED) {
  const nh = numH || size / 72 * 1.25;
  tx(s, num, x, y, w, nh, { fontSize: size, bold: true, color, valign: "middle" });
  tx(s, label, x, y + nh + 0.03, w, 0.7, { fontSize: 16, color: labelColor });
}
async function framed(s, file, x, y, w, h, o = {}) {
  const dark = !!o.dark;
  let img = sharp(file);
  if (o.crop) img = img.extract(o.crop);
  const src = await img.png().toBuffer();
  const meta = await sharp(src).metadata();
  if (!h) h = w * meta.height / meta.width;
  const pxW = Math.min(meta.width, Math.round(w * 220));
  const pxH = Math.round(pxW * h / w);
  const r = 0.12, rPx = Math.round(r / w * pxW);
  const mask = Buffer.from(`<svg width="${pxW}" height="${pxH}"><rect width="${pxW}" height="${pxH}" rx="${rPx}" ry="${rPx}"/></svg>`);
  const buf = await sharp(src).resize(pxW, pxH, { fit: "cover", position: o.position || "top" })
    .composite([{ input: mask, blend: "dest-in" }]).png().toBuffer();
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: r, fill: { color: dark ? SURFACE : "FFFFFF" }, line: { color: dark ? DLINE : LINE, width: 0.75 },
    shadow: { type: "outer", color: "000000", opacity: dark ? 0.5 : 0.16, blur: 10, offset: 3, angle: 90 },
    objectName: (o.name || "Image") + " frame",
  });
  s.addImage({ data: "image/png;base64," + buf.toString("base64"), x, y, w, h, altText: o.alt || o.name || "Screenshot", objectName: o.name || "Image" });
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: r, fill: { type: "none" }, line: { color: dark ? DLINE : LINE, width: 0.75 }, objectName: (o.name || "Image") + " border" });
  return h;
}
// plain chart image (deck variant has no built-in title)
function chart(s, name, x, y, w, alt) {
  const h = w * 900 / 1600;
  s.addImage({ path: CH + name + "_deck.png", x, y, w, h, altText: alt, objectName: alt });
  return h;
}
// numbered callout marker
function marker(s, k, x, y, d = 0.5) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: PETROL }, line: { color: WHITE, width: 2.5 }, objectName: "Callout " + k });
  tx(s, String(k), x, y, d, d, { fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
}
const bdr = (c = LINE) => [0, 1, 2, 3].map(() => ({ type: "solid", pt: 1, color: c }));
function hdrCell(t, o = {}) { return { text: t, options: Object.assign({ bold: true, color: WHITE, fill: { color: PETROL }, fontSize: 16, valign: "middle", border: bdr(), margin: [0.05, 0.12, 0.05, 0.12] }, o) }; }
function cell(t, o = {}) { return { text: t, options: Object.assign({ color: INK, fontSize: 16, valign: "middle", border: bdr(), margin: [0.05, 0.12, 0.05, 0.12] }, o) }; }

let n = 0, hiddenCount = 0;
// section tracker (top) shows where we are and who is speaking
function tracker(s, sec, dark) {
  const runs = [];
  SECTIONS.forEach((a, i) => {
    const on = i === sec;
    runs.push({ text: a[0].toUpperCase(), options: { bold: on, color: on ? (dark ? SKY : PETROL) : (dark ? "6B717A" : "A0A4AA") } });
    if (i < SECTIONS.length - 1) runs.push({ text: "   ·   ", options: { color: dark ? "6B717A" : "A0A4AA" } });
  });
  tx(s, runs, LM, 0.12, 9.0, 0.28, { fontSize: 11, valign: "middle", charSpacing: 1 });
  tx(s, SECTIONS[sec][1], 9.5, 0.12, 3.333, 0.28, { fontSize: 12, bold: true, color: dark ? SKY : PETROL, align: "right", valign: "middle" });
}
function slide(layout, sec, title, notes, opts = {}) {
  const s = pres.addSlide({ masterName: layout, sectionTitle: opts.hidden ? "Backup" : SECTIONS[sec][0] });
  if (opts.hidden) { s.hidden = true; hiddenCount++; } else n++;
  if (title) s.addText(title, { placeholder: "title" });
  if (!opts.noTracker) {
    if (opts.hidden) tx(s, "BACKUP · for questions", LM, 0.12, 9, 0.28, { fontSize: 11, bold: true, color: MED, valign: "middle", charSpacing: 1 });
    else tracker(s, sec, layout !== "CONTENT_TITLE_ONLY");
  }
  s.addNotes(notes);
  return s;
}

// ---------- speaker notes (about 60-80 words each) ----------
const NOTES = {
  title: "[Kopbergen A.] Good morning. We are Team [№]. ClauseCheck checks a contract before you sign it. Over four sprints we planned, built, tested and deployed it. Today we show the product on one real contract, how we managed the project, how we checked quality, and what went wrong and how we fixed it. I am the Product Owner, and my four teammates present their parts.",
  agenda: "[Kopbergen A.] Our talk has five parts, and each of us presents one. I start with the problem and the product. Manarbekuly presents the plan. Makhambet shows how we managed the work and gives the demo. Altynbek covers quality and risk. Dinmukhamed closes with the results, the lessons and the team. The bar at the top of every slide shows where we are.",
  problem: "[Kopbergen A.] One lawyer review costs about 15,000 to 30,000 tenge, our assumption from the early analysis, and it means waiting for days. So many people sign without checking, and they miss typical clauses: one-sided termination, 90-day payment, unlimited liability, automatic renewal, hidden fees and non-compete. Our users are small businesses, freelancers and students. The cost of one missed clause is much higher than the cost of checking.",
  product: "[Kopbergen A.] Here is ClauseCheck on one real contract, a freelance agreement we use through the whole talk. One: the risky clause is quoted and highlighted in the text. Here the client can end the contract at any time, but the freelancer must give 30 days' notice. Two: it is rated High risk. Three: a plain-language explanation says why. The same works in Russian and Kazakh, and the file is deleted after the analysis.",
  business: "[Kopbergen A.] Our business case uses a freemium model with plans at 0, 2,990 and 9,990 tenge. The forecast gives revenue of 13.09 million tenge in year one, profit from Month 6 and payback in Month 11. Break-even is about 193 paying users. The measured AI cost is about 4 tenge per analysis, not the 40 we assumed, which improves the case by about 2.1 million.",
  vision: "[Manarbekuly A.] Our vision is that nobody should sign a contract without understanding its risks. We turned it into measurable objectives. Speed, privacy and three languages are met: about 4 seconds per analysis, and no file is kept. Recall was our weak point: 76 percent in Sprint 1. In Sprint 4 we built a new reference set; on two contracts the model had never seen, it found all 28 risky clauses.",
  stories: "[Manarbekuly A.] We wrote 12 user stories with testable acceptance criteria and MoSCoW priorities. Must items came first, including the AI tasks. Payments and email verification are Won't for this release. On the right is US2, finding risky clauses: all four criteria now pass, and each criterion is linked to a test case, so we can trace a story to a test.",
  roadmap: "[Manarbekuly A.] Our roadmap has six stages: the idea and plan in SIS 1 to 7, then four sprints, and the launch in 2027. Our defense is on 20 December. On 9 November a client change request, CR-01 version comparison, grew the backlog from 21 to 37 story points. We decided it the same day with an impact table and moved other stories to keep Sprint 2 at 11 points.",
  sprints: "[Manarbekuly A.] Each sprint had one clear goal, and all were met. One story point is four hours; team capacity is 66 hours per sprint. With Planning Poker we estimate drafting, review and testing separately. That cut our estimate error from 28 percent to 9 percent, as the right chart shows. Velocity stayed at about 11 to 13 points.",
  tools: "[Makhambet Y.] This is our Sprint 4 board in ClickUp: 19 cards complete, 2 in review and 6 defense tasks open. Every task has an owner, a priority and a due date. To be honest, in Sprints 1 to 3 we entered cards after the work; in Sprint 4 the board was live. Code goes through GitHub pull requests, and since 30 November every merge needs a teammate's approval.",
  demo: "[Makhambet Y.] Now the live demo, on the same freelance agreement. Step one, we analyse it and see eight flagged clauses. Step two, we open one flag and its highlight. Step three, we switch to Russian. Step four, we compare it with a newer version: the payment term moved from 30 to 90 days and a non-compete was added. Step five, plans and upgrade. If the network fails, we play the backup video.",
  results: "[Makhambet Y.] These are our four key results. First, 100 percent recall on contracts the model had never seen: 28 of 28 risky clauses, with no false alarms. Second, about 4 seconds per analysis. Third, 455 backend and 42 frontend automated tests. Fourth, when the live site failed on 30 November, we restored it the same day and then fixed the cause.",
  testing: "[Altynbek M.] We have 33 test cases; 17 passed on the live site on 1 December, and the two that failed, recall and the Low level, now pass. Testing found real defects and we fixed them: unstable levels, solved with temperature zero; a cut quote, now the full clause; a 45-second comparison, now 2.5 seconds; and the live outage, fixed with a model fallback. The chart shows how our automated tests grew.",
  risk: "[Altynbek M.] We registered 16 risks, and one happened: R3, the AI provider. On 30 November every analysis failed. We found a model timeout and a retired fallback model, applied a same-day configuration fix, then the permanent fix S4-06. A 502 error became a 4-second answer. We logged 23 issues and 19 technical-debt items, and repaid five debt items.",
  money: "[Altynbek M.] We spent 0 tenge in cash; time was the real resource, about 156 team hours in Sprints 1 to 3. The 1.2 million tenge budget was not spent before launch, because we use free tiers. The AI cost is 4 tenge per analysis, measured, against 40 assumed. The chart shows Sprint 2: the Product Owner was at 106 percent, so we put all course work on the board as cards.",
  burndown: "[Dinmukhamed Z.] Here is our performance. In Sprint 1 we were behind on the critical path, because one prompt task was a day late and eight tasks waited for it. In Sprint 2 the board finished three days early, which left idle days. The Sprint 2 chart was reconstructed afterwards; Sprint 4 was tracked live. These charts led directly to our retrospective actions.",
  wrong: "[Dinmukhamed Z.] Three things went wrong, and each made us better. First, two pull requests were merged without review. We reverted them, submitted them again for review, and turned on branch protection. Second, the live outage: same-day fix, permanent fallback, an incident report and a smoke test after every deploy. Third, a bug that only appeared on Linux, caught before release; now we test on Linux too.",
  mvp: "[Dinmukhamed Z.] The MVP is delivered: all Must and Should stories are done, the product is live, in three languages, with plans, OCR and version comparison. We are honest about limitations: recall is measured on seven contracts, the answer key still needs the team's final confirmation, free-tier limits apply, and data resets on restart. Next: a paid AI tier, real payments and persistent data.",
  team: "[Dinmukhamed Z.] This table shows each member's role and main contributions; the shares for Sprints 1 to 3 come from our hours, and the final shares are agreed together. Our references are the SIS reports, ClickUp, GitHub, Render and the Gemini documentation. We used Claude for code drafting, code review and document drafting, and Gemini inside the product. We reviewed everything and can explain it.",
  thanks: "[Dinmukhamed Z.] Thank you for listening. The product is live at the address on the slide, and the code is on GitHub. We are happy to answer your questions.",
  b1: "Backup. Contribution: planned or actual hours per member for Sprints 1 to 3, from SIS 8-9 and SIS 12. Sprint 4 hours and the final shares are agreed by the whole team.",
  b2: "Backup. How we used AI tools: Claude drafted code and documents and reviewed code; Gemini runs inside the product. Rules: every change through a reviewed pull request with tests; numbers checked against the repository and ClickUp; each member can explain their part.",
  b3: "Backup. A-4 timeline, the honest version. The rule was agreed on 17 November, but until 30 November code still went through one laptop. On 30 November two PRs were merged without approval, so we reverted them and turned on branch protection. Since PR #5, merges are approved by a teammate.",
  b4: "Backup. How recall was measured: reference set v2 with an answer key fixed before testing. We tuned on c1 to c3. The c4 to c5 run is not independent, because we saw those contracts. The true test used c6 and c7, written after the prompt was frozen, and was run once.",
};

// =====================================================================
async function main() {
  for (const t of [...SECTIONS.map((a) => a[0]), "Backup"]) pres.addSection({ title: t });
  // ---------- 1 TITLE ----------
  {
    const s = slide("TITLE_DARK", 0, null, NOTES.title, { noTracker: true });
    s.addText("ClauseCheck", { placeholder: "title" });
    s.addText("AI contract risk review", { placeholder: "body" });
    tx(s, [{ text: "IT Project Management · Final Exam · Team " }, { text: "[to fill: №]", options: { color: SKY, italic: true } }],
      0.5, 2.95, 6.2, 0.4, { color: WHITE, fontSize: 18 });
    const team = [["Makhambet Y.", ""], ["Kopbergen A.", " (Product Owner)"], ["Dinmukhamed Z.", ""], ["Altynbek M.", ""], ["Manarbekuly A.", " (Scrum Master)"]];
    const runs = [];
    team.forEach((m, i) => {
      runs.push({ text: m[0], options: { color: WHITE, bold: true, breakLine: !m[1] && i < 4, paraSpaceAfter: 3 } });
      if (m[1]) runs.push({ text: m[1], options: { color: SKY, breakLine: i < 4, paraSpaceAfter: 3 } });
    });
    tx(s, runs, 0.5, 3.6, 6.2, 1.9, { color: WHITE, fontSize: 16 });
    tx(s, [{ text: "clausecheck-d6d5.onrender.com", options: { breakLine: true } }, { text: "github.com/Ind1v1D/RISK-analyzer" }],
      0.5, 5.6, 6.2, 0.8, { color: SKY, fontSize: 16 });
    await framed(s, SH + "02-landing-dark.png", 7.0, 1.93, 5.83, null, { dark: true, name: "Landing page screenshot", alt: "ClauseCheck landing page, dark theme" });
  }

  // ---------- 2 AGENDA ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 0, "Five parts, five presenters", NOTES.agenda);
    const what = ["Problem and product on one real contract", "Plan: objectives, stories, roadmap, sprints", "Product: board, live demo, key results", "Quality: tests, risks, resources", "Results: performance, lessons, team"];
    const slides = ["1–5", "6–9", "10–12", "13–15", "16–20"];
    for (let i = 0; i < 5; i++) {
      const y = CY + 0.05 + i * 0.95;
      s.addShape(pres.ShapeType.ellipse, { x: LM, y, w: 0.75, h: 0.75, fill: { color: PETROL }, line: { color: PETROL, width: 0 }, objectName: "Part " + (i + 1) });
      tx(s, String(i + 1), LM, y, 0.75, 0.75, { fontSize: 24, bold: true, color: WHITE, align: "center", valign: "middle" });
      tx(s, SECTIONS[i][0], LM + 1.05, y, 2.2, 0.75, { fontSize: 24, bold: true, valign: "middle" });
      tx(s, what[i], LM + 3.3, y, 5.6, 0.75, { fontSize: 18, valign: "middle" });
      tx(s, SECTIONS[i][1], LM + 9.0, y, 2.2, 0.75, { fontSize: 18, bold: true, color: PETROL, valign: "middle" });
      tx(s, "slides " + slides[i], LM + 11.1, y, 1.25, 0.75, { fontSize: 16, color: MUTED, valign: "middle", align: "right" });
    }
  }

  // ---------- 3 PROBLEM ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 0, "People sign contracts they cannot fully evaluate", NOTES.problem);
    panel(s, LM, CY, 6.0, 1.55, TINT, "Stat panel cost");
    stat(s, "15,000–30,000 KZT", "one lawyer review (assumption, SIS 6–7)", LM + 0.3, CY + 0.2, 5.5, 40);
    panel(s, 6.833, CY, 6.0, 1.55, TINT, "Stat panel time");
    stat(s, "Days", "waiting for a lawyer", 7.133, CY + 0.2, 5.4, 40);
    await icon(s, "AlertTriangle", LM, 3.6, 0.55, HIGH);
    tx(s, "The clauses people miss", LM + 0.75, 3.6, 8, 0.55, { fontSize: 22, bold: true, valign: "middle" });
    const chips = ["one-sided termination", "90-day payment", "unlimited liability", "automatic renewal", "hidden fees", "non-compete"];
    chips.forEach((c, i) => {
      const x = LM + (i % 3) * (3.911 + 0.3), y = 4.35 + Math.floor(i / 3) * 0.8;
      s.addShape(pres.ShapeType.roundRect, { x, y, w: 3.911, h: 0.62, rectRadius: 0.31, fill: { color: WHITE }, line: { color: LINE, width: 1 }, objectName: "Chip " + c });
      tx(s, c, x + 0.3, y, 3.4, 0.62, { fontSize: 18, valign: "middle" });
    });
    tx(s, [{ text: "Who: ", options: { bold: true } }, { text: "small businesses · freelancers · students" }], LM, 6.1, CW, 0.5, { fontSize: 18, valign: "middle" });
  }

  // ---------- 4 PRODUCT ON ONE CONTRACT ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 0, "One real contract: ClauseCheck flags the clause that hurts you", NOTES.product);
    const crop = { left: 240, top: 180, width: 2400, height: 780 };
    const w = CW, h = await framed(s, SH + "04-results-highlight-light.png", LM, CY, w, null, { crop, name: "Analysis of the freelance agreement", alt: "ClauseCheck analysis of a freelance agreement: clause 2 highlighted, rated High risk, with a plain-language explanation" });
    const k = w / 1200; // inches per pixel of the 1200-px-wide crop (half resolution)
    marker(s, 1, LM - 0.25, CY + 330 * k - 0.25);
    marker(s, 2, LM + 712 * k - 0.1, CY + 100 * k - 0.25);
    marker(s, 3, LM + w - 0.25, CY + 240 * k - 0.25);
    const leg = [["The risky clause, quoted and highlighted in your contract"], ["A risk level: High, Medium or Low"], ["Why it matters, in plain words (EN / RU / KK)"]];
    const y = CY + h + 0.2, lw = CW / 3;
    leg.forEach((a, i) => {
      marker(s, i + 1, LM + i * lw, y, 0.45);
      tx(s, a[0], LM + i * lw + 0.6, y - 0.05, lw - 0.75, 0.6, { fontSize: 16, valign: "middle" });
    });
    tx(s, EXAMPLE + " · our running example", LM, 6.55, CW, 0.35, { fontSize: 14, color: MUTED, italic: true });
  }

  // ---------- 5 BUSINESS CASE ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 0, "Profitable from Month 6, payback in Month 11", NOTES.business);
    chart(s, "profit-forecast", LM, CY, 8.3, "Profit forecast: revenue vs costs and cumulative profit");
    const st = [["13.09M KZT", "revenue, Year 1"], ["+1.39M KZT", "net after the 1.2M investment"], ["≈ 193", "paying users to break even"], ["4 vs 40 KZT", "AI cost per analysis: measured vs assumed"]];
    st.forEach((a, i) => stat(s, a[0], a[1], 9.1, CY + i * 1.22, 3.733, 36, PETROL, 0.6));
  }

  // ---------- 6 VISION ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 1, "Vision: nobody should sign a contract without understanding its risks", NOTES.vision);
    const ok = (t) => cell(t, { color: LOW, bold: true });
    const rows = [
      [hdrCell("Objective"), hdrCell("Target"), hdrCell("Status")],
      [cell("Find the risky clauses (recall)"), cell("≥ 80 %"), ok("100 % on unseen contracts ✓")],
      [cell("Clear explanations"), cell("≥ 80 %"), cell("usability test", { color: MED, bold: true })],
      [cell("Time per analysis"), cell("< 60 s"), ok("≈ 4 s ✓")],
      [cell("Privacy"), cell("no file kept"), ok("✓")],
      [cell("Languages"), cell("3 languages"), ok("✓")],
    ];
    s.addTable(rows, { x: LM, y: CY + 0.05, w: 8.6, colW: [3.4, 1.7, 3.5], rowH: 0.7, objectName: "Objectives table" });
    panel(s, 9.5, CY + 0.05, 3.333, 4.2, TINT, "Stat panel objectives");
    await icon(s, "Target", 9.8, CY + 0.35, 0.7);
    stat(s, "4 of 5", "objectives met; clarity is checked in the usability test", 9.8, CY + 1.3, 2.8, 54, PETROL, 0.95);
  }

  // ---------- 7 USER STORIES + MOSCOW ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 1, "12 user stories, prioritised with MoSCoW, each with testable criteria", NOTES.stories);
    const us = [["US1", "Contract upload", "Must"], ["US2", "Risky clause detection", "Must"], ["US3", "Plain-language explanation", "Must"], ["US4", "Risk level", "Must"],
      ["US5", "Highlight clauses", "Must"], ["US6", "Contract summary", "Should"], ["US7", "PDF report", "Could"], ["US8", "Version comparison", "Must"]];
    us.forEach((u, i) => {
      const y = CY + i * 0.56;
      tx(s, u[0], LM, y, 0.75, 0.45, { fontSize: 18, bold: true, color: PETROL, valign: "middle" });
      tx(s, u[1], LM + 0.8, y, 3.5, 0.45, { fontSize: 18, valign: "middle" });
      const f = u[2] === "Must" ? PETROL : u[2] === "Should" ? SKY : TINT;
      s.addShape(pres.ShapeType.roundRect, { x: LM + 4.4, y: y + 0.03, w: 1.05, h: 0.4, rectRadius: 0.2, fill: { color: f }, line: { color: f, width: 0 }, objectName: "Tag " + u[0] });
      tx(s, u[2], LM + 4.4, y + 0.03, 1.05, 0.4, { fontSize: 14, bold: true, valign: "middle", align: "center", color: u[2] === "Must" ? WHITE : INK });
    });
    tx(s, [{ text: "Won't (this release): ", options: { bold: true } }, { text: "real payments, email verification" }], LM, CY + 4.65, 6.0, 0.5, { fontSize: 16, color: MUTED, valign: "middle" });
    const bx = 6.6, bw = 6.233;
    panel(s, bx, CY, bw, 4.95, TINT, "Example story box");
    await icon(s, "ClipboardList", bx + 0.3, CY + 0.3, 0.55);
    tx(s, "US2 · Risky clause detection", bx + 1.05, CY + 0.3, 5.0, 0.55, { fontSize: 22, bold: true, valign: "middle" });
    tx(s, "“As a small-business owner, I want risky clauses found automatically…”", bx + 0.3, CY + 1.05, bw - 0.6, 0.8, { fontSize: 18, italic: true });
    const ac = ["Original text shown with each flagged clause", "Recall ≥ 80 % (100 % on unseen contracts)", "< 60 s per analysis (≈ 4 s)", "Same contract, same risk levels"];
    ac.forEach((a, i) => {
      const y = CY + 2.05 + i * 0.68;
      tx(s, "✓", bx + 0.3, y, 0.4, 0.5, { fontSize: 24, bold: true, color: LOW, valign: "middle" });
      tx(s, a, bx + 0.8, y, bw - 1.1, 0.5, { fontSize: 18, valign: "middle" });
    });
  }

  // ---------- 8 ROADMAP + CR-01 ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 1, "Six stages from idea to launch; one change request handled the same day", NOTES.roadmap);
    const st = [["SIS 1–7", "Idea & plan"], ["19–30.10", "S1 · MVP core"], ["02–13.11", "S2 · Improvements + CR-01"], ["16–27.11", "S3 · Complete MVP"], ["30.11–06.12", "S4 · Release"], ["2027", "Launch"]];
    const cw = CW / 6, ly = 3.05;
    s.addShape(pres.ShapeType.line, { x: LM + 0.3, y: ly, w: CW - 0.6, h: 0, line: { color: LINE, width: 3 }, objectName: "Timeline line" });
    st.forEach((a, i) => {
      const x = LM + i * cw;
      tx(s, a[0], x, 1.95, cw - 0.1, 0.5, { fontSize: 20, bold: true, color: PETROL, valign: "bottom" });
      const f = i === 5 ? MUTED : PETROL;
      s.addShape(pres.ShapeType.ellipse, { x, y: ly - 0.3, w: 0.6, h: 0.6, fill: { color: f }, line: { color: WHITE, width: 3 }, objectName: "Milestone " + (i + 1) });
      tx(s, String(i + 1), x, ly - 0.3, 0.6, 0.6, { fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
      tx(s, a[1], x, 3.6, cw - 0.2, 0.9, { fontSize: 18, bold: true });
    });
    panel(s, LM, 4.7, 7.2, 1.85, TINT, "CR-01 band");
    await icon(s, "GitCompare", LM + 0.3, 4.95, 0.7);
    tx(s, "21 → 37 SP", LM + 1.25, 4.85, 4.5, 0.85, { fontSize: 40, bold: true, color: PETROL, valign: "middle" });
    tx(s, "CR-01 version comparison (09.11): impact table, decided the same day", LM + 0.3, 5.75, 6.7, 0.7, { fontSize: 16 });
    panel(s, 8.0, 4.7, 4.833, 1.85, TINT, "Defense band");
    await icon(s, "Flag", 8.3, 4.95, 0.7);
    tx(s, "Defense", 9.25, 4.85, 3.4, 0.85, { fontSize: 22, bold: true, valign: "middle" });
    tx(s, "20 December 2026", 8.3, 5.75, 4.3, 0.7, { fontSize: 20, bold: true, color: PETROL });
  }

  // ---------- 9 SPRINTS ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 1, "Every sprint goal met; estimate error fell from 28 % to 9 %", NOTES.sprints);
    const g = [["S1", "Upload a contract, get risky clauses explained in under a minute"], ["S2", "Fix test findings; deliver version comparison (CR-01)"],
      ["S3", "Summary, PDF report; app runs on every laptop"], ["S4", "Public, reliable release: OCR, comparison, plans"]];
    g.forEach((a, i) => {
      const y = CY + i * 1.2;
      s.addShape(pres.ShapeType.ellipse, { x: LM, y: y + 0.1, w: 0.7, h: 0.7, fill: { color: PETROL }, line: { color: PETROL, width: 0 }, objectName: "Sprint badge " + a[0] });
      tx(s, a[0], LM, y + 0.1, 0.7, 0.7, { fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
      tx(s, a[1], LM + 0.95, y, 4.3, 0.9, { fontSize: 18, valign: "middle" });
    });
    chart(s, "velocity", 5.9, CY, 6.933, "Velocity per sprint and estimate error");
  }

  // ---------- 10 TOOLS: CLICKUP BOARD + GITHUB ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 2, "A live ClickUp board and reviewed pull requests", NOTES.tools);
    const cols = [
      ["To do", 6, MUTED, ["Review PR #9 and #10", "Final presentation", "Backup demo video", "Submit via LMS", "Rehearsals"]],
      ["In review", 2, MED, ["S4-04 Recall ≥ 80 % (PR #10)", "S4-06b Clock fix (PR #9)"]],
      ["Complete", 19, LOW, ["S4-01 Version comparison", "S4-02 Deploy to Render", "S4-03 OCR", "S4-05 Plans and quotas", "S4-06 Model fallback", "S4-07 / S4-08 Compare, visuals"]],
    ];
    const bw = 2.75, gap = 0.18;
    cols.forEach((c, i) => {
      const x = LM + i * (bw + gap);
      panel(s, x, CY, bw, 4.65, "F3F5F8", "Board column " + c[0], { line: { color: LINE, width: 1 } });
      tx(s, [{ text: c[0].toUpperCase() + "  ", options: { bold: true, color: c[2] } }, { text: String(c[1]), options: { bold: true, color: INK } }], x + 0.15, CY + 0.12, bw - 0.3, 0.4, { fontSize: 14, valign: "middle" });
      c[3].forEach((t, j) => {
        const y = CY + 0.62 + j * 0.62;
        s.addShape(pres.ShapeType.roundRect, { x: x + 0.12, y, w: bw - 0.24, h: 0.52, rectRadius: 0.06, fill: { color: WHITE }, line: { color: LINE, width: 1 }, objectName: "Card " + t });
        tx(s, t, x + 0.22, y, bw - 0.44, 0.52, { fontSize: 13, valign: "middle" });
      });
      if (c[1] > c[3].length) tx(s, "+" + (c[1] - c[3].length) + " more", x + 0.15, CY + 4.2, bw - 0.3, 0.35, { fontSize: 13, color: MUTED });
    });
    tx(s, "Sprint 4 list in ClickUp on 06.12, redrawn from the board data", LM, CY + 4.75, 8.6, 0.35, { fontSize: 13, color: MUTED, italic: true });
    const x = 9.2, w = 3.633;
    panel(s, x, CY, w, 2.2, TINT, "Callout GitHub");
    await icon(s, "GitPullRequest", x + 0.25, CY + 0.25, 0.55);
    tx(s, "GitHub", x + 1.0, CY + 0.25, 2.4, 0.55, { fontSize: 22, bold: true, valign: "middle" });
    tx(s, "Every change is a pull request; since 30.11 a teammate must approve it.", x + 0.25, CY + 0.95, w - 0.5, 1.2, { fontSize: 16 });
    panel(s, x, CY + 2.45, w, 2.2, TINT, "Callout honest note");
    await icon(s, "ListChecks", x + 0.25, CY + 2.7, 0.55);
    tx(s, "Honest note", x + 1.0, CY + 2.7, 2.4, 0.55, { fontSize: 22, bold: true, valign: "middle" });
    tx(s, "Sprints 1–3: cards entered after the work. Sprint 4: board updated live.", x + 0.25, CY + 3.4, w - 0.5, 1.2, { fontSize: 16 });
  }

  // ---------- 11 DEMO ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 2, "Live demo on the same contract", NOTES.demo);
    const h = await framed(s, SH + "08-compare-result-light.png", LM, CY, 7.2, null, { crop: { left: 220, top: 160, width: 1580, height: 880 }, name: "Version comparison of the freelance agreement", alt: "Version comparison: payment 30 to 90 days, new non-compete, liability cap removed" });
    const steps = [["FileSearch", "Analyse it: 8 clauses flagged"], ["Highlighter", "Open a flag and its highlight"], ["Languages", "Switch to Russian or Kazakh"], ["GitCompare", "Compare with the new version"], ["CreditCard", "Plans and upgrade"]];
    for (let i = 0; i < 5; i++) {
      const y = CY + i * 0.86;
      await icon(s, steps[i][0], 8.25, y + 0.05, 0.6, i === 3 ? HIGH : PETROL);
      tx(s, [{ text: (i + 1) + "  ", options: { bold: true, color: PETROL } }, { text: steps[i][1] }], 9.05, y, 3.8, 0.7, { fontSize: 18, valign: "middle" });
    }
    tx(s, [{ text: "Step 4 on screen: ", options: { bold: true } }, { text: "payment 30 → 90 days, a new non-compete, liability cap removed" }], LM, CY + h + 0.15, 7.4, 0.7, { fontSize: 16 });
    tx(s, [{ text: "clausecheck-d6d5.onrender.com", options: { bold: true, color: PETROL, breakLine: true } }, { text: "backup video: [to fill: link] ☐", options: { italic: true, color: MUTED } }], 8.25, 6.05, 4.6, 0.8, { fontSize: 16 });
  }

  // ---------- 12 RESULTS IN NUMBERS ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 2, "Four results to remember", NOTES.results);
    const R = [["100 %", "recall on unseen contracts", "28 of 28 risky clauses found, 0 false alarms (06.12)"],
      ["≈ 4 s", "per analysis", "target was under 60 s"],
      ["455 + 42", "automated tests", "backend + frontend, all passing with PRs #9–#10"],
      ["Same day", "live outage fixed", "INC-01 on 30.11; permanent fix S4-06"]];
    const w = 6.0, hh = 2.35;
    R.forEach((r, i) => {
      const x = LM + (i % 2) * (w + 0.333), y = CY + Math.floor(i / 2) * (hh + 0.2);
      panel(s, x, y, w, hh, i === 0 ? PETROL : TINT, "Result " + (i + 1));
      const on = i === 0;
      tx(s, r[0], x + 0.35, y + 0.2, w - 0.7, 1.05, { fontSize: 60, bold: true, color: on ? WHITE : PETROL, valign: "middle" });
      tx(s, r[1], x + 0.35, y + 1.25, w - 0.7, 0.5, { fontSize: 22, bold: true, color: on ? WHITE : INK });
      tx(s, r[2], x + 0.35, y + 1.75, w - 0.7, 0.45, { fontSize: 16, color: on ? "DCE7F2" : MUTED });
    });
  }

  // ---------- 13 TESTING ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 3, "33 test cases; testing found real defects that we fixed", NOTES.testing);
    stat(s, "33", "test cases (17 passed on the live site 01.12)", LM, CY, 4.0, 54, PETROL, 0.95);
    const rows = [[hdrCell("Found"), hdrCell("Fixed")],
      [cell("Unstable risk levels"), cell("Temperature 0")], [cell("Quote cut off"), cell("Full clause shown")],
      [cell("45 s comparison"), cell("2.5 s")], [cell("Live outage (INC-01)"), cell("Model fallback")], [cell("Linux-only timing bug"), cell("Clock slack (PR #9)")]];
    s.addTable(rows, { x: LM, y: CY + 1.75, w: 5.4, colW: [2.9, 2.5], rowH: 0.5, objectName: "Found and fixed table" });
    chart(s, "tests-growth", 6.3, CY, 6.533, "Automated tests per sprint: 29, 172 + 7, 455 + 42");
    tx(s, "Automated tests per sprint", 6.3, CY + 3.75, 6.5, 0.4, { fontSize: 16, color: MUTED });
  }

  // ---------- 14 RISK ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 3, "We registered 16 risks; one happened, and we were ready", NOTES.risk);
    chart(s, "risk-matrix", LM, CY, 6.6, "Risk matrix: probability by impact, R3 occurred");
    const x = 7.4;
    await icon(s, "Siren", x, CY, 0.55, HIGH);
    tx(s, "INC-01 · live outage", x + 0.75, CY, 4.6, 0.55, { fontSize: 22, bold: true, valign: "middle" });
    const steps = ["30.11: every analysis failed", "Cause: model timeout + retired fallback", "Same-day configuration fix", "Permanent fix S4-06: 502 → 4 s"];
    const y0 = CY + 0.85, dy = 0.75;
    s.addShape(pres.ShapeType.line, { x: x + 0.15, y: y0 + 0.15, w: 0, h: dy * 3, line: { color: LINE, width: 3 }, objectName: "INC-01 line" });
    steps.forEach((t, i) => {
      const y = y0 + i * dy;
      s.addShape(pres.ShapeType.ellipse, { x, y, w: 0.3, h: 0.3, fill: { color: i === 3 ? LOW : PETROL }, line: { color: WHITE, width: 2 }, objectName: "INC-01 step " + (i + 1) });
      tx(s, t, x + 0.6, y - 0.07, 4.8, 0.6, { fontSize: 18 });
    });
    stat(s, "23", "issues logged (16 closed)", x, 5.4, 2.6, 40, PETROL, 0.65);
    stat(s, "19", "tech-debt items (5 repaid)", x + 2.8, 5.4, 2.6, 40, PETROL, 0.65);
  }

  // ---------- 15 RESOURCES ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 3, "0 KZT cash spent; time was the real resource", NOTES.money);
    chart(s, "workload-s2", LM, CY, 7.6, "Sprint 2 workload per member: plan vs actual");
    const st = [["≈ 156 h", "team hours in Sprints 1–3"], ["1.2M KZT", "budget, not spent before launch"], ["4 vs 40 KZT", "AI cost per analysis: measured vs assumed"]];
    st.forEach((a, i) => stat(s, a[0], a[1], 8.6, CY + i * 1.45, 4.2, 40, PETROL, 0.7));
    tx(s, "Free tiers: Gemini · Render · ClickUp · GitHub", LM, 6.3, 7.6, 0.45, { fontSize: 16, color: MUTED, valign: "middle" });
  }

  // ---------- 16 BURNDOWN ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "Burndown: late in Sprint 1, idle days in Sprint 2", NOTES.burndown);
    chart(s, "burndown-s1", LM, CY + 0.35, 6.0, "Burndown, Sprint 1");
    chart(s, "burndown-s2", 6.833, CY + 0.35, 6.0, "Burndown, Sprint 2 (reconstructed)");
    tx(s, "Sprint 1", LM, CY - 0.1, 6.0, 0.4, { fontSize: 18, bold: true });
    tx(s, "Sprint 2 (reconstructed)", 6.833, CY - 0.1, 6.0, 0.4, { fontSize: 18, bold: true });
    tx(s, "Sprint 4 was tracked live on the board (slide 10).", LM, 5.75, CW, 0.5, { fontSize: 16, color: MUTED });
  }

  // ---------- 17 WHAT WENT WRONG ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "What went wrong, and how we fixed it", NOTES.wrong);
    const S = [
      ["GitMerge", "Unreviewed merges", "30.11: PRs #1 and #2 merged without approval", "Reverted (PR #3), re-submitted for review", "Branch protection: a teammate must approve"],
      ["Siren", "Live outage INC-01", "30.11: every analysis on the live site failed", "Same-day config fix; model fallback S4-06", "Incident report + smoke test after each deploy"],
      ["Terminal", "Linux-only bug", "06.12: a test passed on Windows, failed on Linux", "Found before release; fix in PR #9", "Run the tests on Linux before every merge"],
    ];
    const w = 3.911, gap = 0.3;
    for (let i = 0; i < 3; i++) {
      const x = LM + i * (w + gap), c = S[i];
      await icon(s, c[0], x, CY, 0.6, i === 1 ? HIGH : PETROL);
      tx(s, c[1], x + 0.75, CY, w - 0.75, 0.6, { fontSize: 22, bold: true, valign: "middle" });
      const lab = [["What happened", "F6E9E7"], ["What we did", TINT], ["What prevents it now", "E3F0E3"]];
      for (let j = 0; j < 3; j++) {
        const y = CY + 0.85 + j * 1.45;
        panel(s, x, y, w, 1.25, lab[j][1], c[1] + " " + lab[j][0]);
        tx(s, lab[j][0].toUpperCase(), x + 0.2, y + 0.1, w - 0.4, 0.3, { fontSize: 12, bold: true, color: MUTED, charSpacing: 1 });
        tx(s, c[2 + j], x + 0.2, y + 0.42, w - 0.4, 0.78, { fontSize: 16 });
      }
    }
  }

  // ---------- 18 MVP / LIMITATIONS / NEXT ----------
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "MVP delivered; next: paid AI tier, payments, persistent data", NOTES.mvp);
    const cols = [["Achieved", "Check", PETROL, ["All Must/Should stories", "Live product", "3 languages", "Plans", "OCR", "Comparison"]],
      ["Limitations", "AlertTriangle", MED, ["Recall tested on 7 contracts", "Answer key still a draft", "Free-tier limits", "Data reset on restart"]],
      ["Next · stage 5", "Rocket", PETROL, ["Paid AI tier", "Payments", "Persistent data"]]];
    const w = 3.911, gap = 0.3;
    for (let i = 0; i < 3; i++) {
      const x = LM + i * (w + gap), c = cols[i];
      await icon(s, c[1], x, CY, 0.6, c[2]);
      tx(s, c[0], x + 0.8, CY, w - 0.8, 0.6, { fontSize: 24, bold: true, valign: "middle" });
      for (let j = 0; j < c[3].length; j++) {
        const y = CY + 0.95 + j * 0.66;
        await icon(s, i === 0 ? "Check" : i === 1 ? "X" : "ArrowRight", x, y + 0.05, 0.4, c[2]);
        tx(s, c[3][j], x + 0.6, y, w - 0.6, 0.5, { fontSize: 18, valign: "middle" });
      }
    }
  }

  // ---------- 19 TEAM & REFERENCES ----------
  {
    const s = slide("CLOSING_DARK", 4, "Team contributions and references", NOTES.team);
    const dc = (t, o = {}) => cell(t, Object.assign({ color: WHITE, fontSize: 15, fill: { color: SURFACE }, border: bdr(DLINE) }, o));
    const hc = (t) => hdrCell(t, { fontSize: 15, border: bdr(DLINE) });
    const rows = [
      [hc("Member"), hc("Role"), hc("Main contributions"), hc("S1–S3 share")],
      [dc("Makhambet Y.", { bold: true }), dc("Requirements & backend"), dc("Backend, comparison, OCR, plans, deploy"), dc("18 %")],
      [dc("Kopbergen A.", { bold: true }), dc("AI lead, Product Owner"), dc("Prompts, comparison core, CR-01"), dc("22 %")],
      [dc("Dinmukhamed Z.", { bold: true }), dc("UI/UX & frontend"), dc("Upload, results, comparison pages, slides"), dc("18 %")],
      [dc("Altynbek M.", { bold: true }), dc("Risk & security, QA, deploy"), dc("Storage, pipeline, tests, request queue"), dc("21 %")],
      [dc("Manarbekuly A.", { bold: true }), dc("Research lead, Scrum Master"), dc("Reference list, recall tests, reports"), dc("21 %")],
    ];
    s.addTable(rows, { x: LM, y: CY - 0.05, w: CW, colW: [2.3, 3.4, 4.733, 1.9], rowH: 0.45, objectName: "Team contributions table" });
    tx(s, "Final shares, including Sprint 4: [to fill] ☐", LM, CY + 2.75, CW, 0.35, { fontSize: 14, italic: true, color: SKY });
    const y = 5.0;
    await icon(s, "BookOpen", LM, y, 0.5);
    tx(s, "References", LM + 0.7, y, 4.5, 0.5, { fontSize: 20, bold: true, color: WHITE, valign: "middle" });
    tx(s, "SIS 1–13 reports · ClickUp · GitHub · Render · Google Gemini API docs", LM + 0.7, y + 0.6, 5.3, 1.0, { color: WHITE, fontSize: 16 });
    const x2 = 6.6;
    await icon(s, "Bot", x2, y, 0.5);
    tx(s, "AI tools", x2 + 0.7, y, 5, 0.5, { fontSize: 20, bold: true, color: WHITE, valign: "middle" });
    tx(s, "Claude: code drafting, code review, documents. Gemini: inside the product. We reviewed and can explain all content.", x2 + 0.7, y + 0.6, 5.5, 1.1, { color: WHITE, fontSize: 16 });
  }

  // ---------- 20 THANK YOU ----------
  {
    const s = slide("CLOSING_DARK", 4, "Thank you. Questions?", NOTES.thanks);
    await framed(s, SH + "04-results-highlight-light.png", 6.9, CY, 5.933, null, { crop: { left: 240, top: 180, width: 2400, height: 1400 }, name: "Running example screenshot", alt: "ClauseCheck analysis of the freelance agreement" });
    const L = [["Globe", "clausecheck-d6d5.onrender.com"], ["Github", "github.com/Ind1v1D/RISK-analyzer"], ["KanbanSquare", "ClickUp board: view link in the Portfolio"]];
    for (let i = 0; i < 3; i++) {
      const y = CY + 0.2 + i * 0.9;
      await icon(s, L[i][0], LM, y, 0.6);
      tx(s, L[i][1], LM + 0.85, y, 5.6, 0.6, { fontSize: 20, color: WHITE, valign: "middle" });
    }
    tx(s, "Backup slides with details follow (hidden).", LM, 5.6, 6, 0.4, { fontSize: 14, color: "9AA0A8", italic: true });
  }

  // ======== HIDDEN BACKUP SLIDES ========
  // B1 contribution detail
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "Backup: contribution by hours, Sprints 1–3", NOTES.b1, { hidden: true });
    const rows = [[hdrCell("Member"), hdrCell("Sprint 1"), hdrCell("Sprint 2"), hdrCell("Sprint 3"), hdrCell("S1–S3"), hdrCell("Share")],
      [cell("Makhambet Y."), cell("10 h"), cell("8.5 h"), cell("11 h"), cell("29.5 h"), cell("18 %")],
      [cell("Kopbergen A."), cell("11 h"), cell("14 h"), cell("10 h"), cell("35 h"), cell("22 %")],
      [cell("Dinmukhamed Z."), cell("10 h"), cell("9 h"), cell("10 h"), cell("29 h"), cell("18 %")],
      [cell("Altynbek M."), cell("10 h"), cell("12 h"), cell("12 h"), cell("34 h"), cell("21 %")],
      [cell("Manarbekuly A."), cell("11 h"), cell("10.5 h"), cell("12 h"), cell("33.5 h"), cell("21 %")],
      [cell("Team", { bold: true }), cell("52 h", { bold: true }), cell("54 h", { bold: true }), cell("55 h", { bold: true }), cell("161 h", { bold: true }), cell("100 %", { bold: true })]];
    s.addTable(rows, { x: LM, y: CY, w: CW, colW: [3.0, 1.8, 1.8, 1.8, 2.0, 1.933], rowH: 0.55, objectName: "Hours table" });
    tx(s, "Sprint 1: planned task hours (SIS 8–9) · Sprint 2: actual hours incl. course work (SIS 12) · Sprint 3: planned hours (SIS 12). Sprint 4 and the final shares: agreed by the team [to fill] ☐",
      LM, 5.85, CW, 0.8, { fontSize: 14, color: MUTED });
  }
  // B2 AI tools
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "Backup: how we used AI tools", NOTES.b2, { hidden: true });
    const rows = [[hdrCell("Tool"), hdrCell("Used for"), hdrCell("Our responsibility")],
      [cell("Claude (Anthropic)"), cell("Drafting code for Sprint 4 cards; code reviews (performance, security); drafting Portfolio documents and charts"), cell("Every change reviewed in a PR and tested; every number checked against GitHub and ClickUp; each member can explain their part")],
      [cell("Google Gemini (in the product)"), cell("Clause detection, explanations, summary, OCR"), cell("Risk rubric, JSON schema validation, tests, recall evaluation, “not legal advice” notice")],
      [cell("Other tools"), cell("[to fill] ☐"), cell("[to fill] ☐")]];
    s.addTable(rows, { x: LM, y: CY, w: CW, colW: [2.6, 4.9, 4.833], rowH: 0.9, objectName: "AI tools table" });
  }
  // B3 A-4 timeline
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "Backup: the review rule (A-4), honestly", NOTES.b3, { hidden: true });
    const T = [["17.11", "Rule agreed; all 5 members added to GitHub"], ["17.11–29.11", "Code still went through one laptop: files sent to Makhambet, checked with the author, committed"],
      ["30.11", "PRs #1 and #2 merged without a GitHub approval (reviewed in person only)"], ["30.11", "Reverted (PR #3), re-submitted (PR #4); branch protection turned on"],
      ["01.12–06.12", "PRs #5, #6, #7 approved by a teammate before merge"], ["06.12", "PRs #9 and #10 waiting for approval"]];
    T.forEach((t, i) => {
      const y = CY + i * 0.78;
      s.addShape(pres.ShapeType.ellipse, { x: LM + 2.2, y: y + 0.17, w: 0.3, h: 0.3, fill: { color: i === 2 ? HIGH : i === 4 ? LOW : PETROL }, line: { color: WHITE, width: 2 }, objectName: "A-4 step " + (i + 1) });
      tx(s, t[0], LM, y, 2.0, 0.65, { fontSize: 18, bold: true, color: PETROL, valign: "middle" });
      tx(s, t[1], LM + 2.8, y, 9.5, 0.65, { fontSize: 18, valign: "middle" });
    });
  }
  // B4 recall evaluation method
  {
    const s = slide("CONTENT_TITLE_ONLY", 4, "Backup: how we measured recall", NOTES.b4, { hidden: true });
    const rows = [[hdrCell("Run"), hdrCell("Contracts"), hdrCell("Independent?"), hdrCell("Recall"), hdrCell("Low items found")],
      [cell("Baseline (02.12)"), cell("c1–c5"), cell("—"), cell("65 % (52/80)"), cell("7 %")],
      [cell("Post-calibration (02.12)"), cell("c4–c5"), cell("No: seen during tuning"), cell("100 % (32/32)"), cell("100 %")],
      [cell("Held-out (06.12)", { bold: true }), cell("c6–c7, written after the prompt was frozen", { bold: true }), cell("Yes, run once", { bold: true, color: LOW }), cell("100 % (28/28)", { bold: true, color: LOW }), cell("100 % (8/8)", { bold: true })]];
    s.addTable(rows, { x: LM, y: CY, w: CW, colW: [2.8, 3.6, 2.4, 1.9, 1.633], rowH: 0.75, objectName: "Recall runs table" });
    tx(s, "Answer key fixed before testing; still a draft until the team confirms it. 0 fair clauses flagged in every run. Model: gemini-3.5-flash-lite.", LM, 5.4, CW, 0.8, { fontSize: 16, color: MUTED });
  }

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT, n, "visible slides +", hiddenCount, "hidden");
}
main().catch((e) => { console.error(e); process.exit(1); });
