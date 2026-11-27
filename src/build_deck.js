// Build reports/presentation.pptx (12 slides) from reports/deck_data.json.   node src/build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "reports", "deck_data.json"), "utf8"));
const FIG = (f) => path.join(ROOT, "reports", "figures", f);
const fmt = (n) => Number(n).toLocaleString("en-US");

const THEME = {
  name: "EduNile",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: { dk1: "1B2A33", lt1: "FFFFFF", dk2: "0B3C49", lt2: "EEF4F6", accent1: "1C7293", accent2: "F2A541", accent3: "C0392B",
            accent4: "3E8E7E", accent5: "7A8B94", accent6: "0B3C49", hlink: "1C7293", folHlink: "7A8B94" },
};
const HEX = { dark: "0B3C49", teal: "1C7293", amber: "F2A541", red: "C0392B", green: "3E8E7E", grey: "7A8B94", light: "EEF4F6", text: "1B2A33" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "P05 EduNile - Student Learning & Assessment Analytics";
pres.author = "P05 Team";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dark },
  objects: [],
  slideNumber: undefined,
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  objects: [
    { text: { text: "P05 | EduNile Student Learning & Assessment Analytics", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: HEX.grey, isTextBox: true, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: HEX.grey },
});

const TITLE_OPTS = { x: 0.6, y: 0.4, w: 12.1, h: 0.9, fontSize: 28, bold: true, color: C.text2, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "top" };
const notes = (s, t) => s.addNotes(t);

function card(slide, x, y, w, h, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.12, objectName: "card" });
}
function stat(slide, x, y, w, big, label, color) {
  card(slide, x, y, w, 1.55, HEX.light);
  slide.addText(big, { x: x + 0.15, y: y + 0.12, w: w - 0.3, h: 0.85, fontSize: 40, bold: true, color: color || HEX.teal, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "middle" });
  slide.addText(label, { x: x + 0.15, y: y + 0.98, w: w - 0.3, h: 0.5, fontSize: 14, color: HEX.text, isTextBox: true, margin: 0, valign: "top" });
}
function insightBar(slide, text) {
  card(slide, 0.6, 6.2, 12.13, 0.7, "FDF3E1");
  slide.addText([{ text: "Insight: ", options: { bold: true, color: HEX.red } }, { text, options: { color: HEX.text } }],
    { x: 0.8, y: 6.2, w: 11.75, h: 0.7, fontSize: 14, isTextBox: true, margin: 0, valign: "middle" });
}
function newContent(title) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  s.addText(title, TITLE_OPTS);
  return s;
}
const K = D.kpi, F = D.figures;

// ---------------------------------------------------------------- 1 Title
{
  const s = pres.addSlide({ masterName: "TITLE_DARK" });
  s.addShape(pres.shapes.OVAL, { x: 9.6, y: 1.2, w: 4.6, h: 4.6, fill: { color: HEX.teal, transparency: 55 }, line: { color: HEX.teal, transparency: 55 }, objectName: "motif circle" });
  s.addShape(pres.shapes.OVAL, { x: 10.9, y: 3.7, w: 3.2, h: 3.2, fill: { color: HEX.amber, transparency: 40 }, line: { color: HEX.amber, transparency: 40 }, objectName: "motif circle 2" });
  s.addText("EduNile Online Academy", { x: 0.8, y: 1.3, w: 9, h: 0.5, fontSize: 20, color: HEX.amber, bold: true, isTextBox: true, margin: 0 });
  s.addText("Student Learning & Assessment Analytics", { x: 0.8, y: 1.9, w: 9, h: 1.8, fontSize: 48, bold: true, color: "FFFFFF", fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "top" });
  s.addText("From a messy LMS export to an early-warning list of at-risk students", { x: 0.8, y: 3.9, w: 8.5, h: 0.9, fontSize: 22, color: "CFE3EA", isTextBox: true, margin: 0, valign: "top" });
  s.addText("Project P05  |  Group assessment  |  Python + SQL", { x: 0.8, y: 6.3, w: 9, h: 0.4, fontSize: 14, color: "CFE3EA", isTextBox: true, margin: 0 });
  notes(s, "Open with the business problem: the academic board cannot trust grade reports and finds at-risk students too late. We cleaned the data, built a database, answered 15 questions with SQL and produced an early-warning list.");
}

// ---------------------------------------------------------------- 2 Executive summary
{
  const s = newContent("Summary: lateness and individual students drive risk");
  stat(s, 0.6, 1.5, 2.9, fmt(D.rows.assessment_attempts.rows_clean), "clean attempts (from 100,000 raw rows)");
  stat(s, 3.7, 1.5, 2.9, K.avg_score_pct.toFixed(1) + "%", "average score, " + K.pass_rate_pct.toFixed(1) + "% pass rate");
  stat(s, 6.8, 1.5, 2.9, "-" + F.late_gap.toFixed(1) + " pts", "score gap of late vs on-time work", HEX.red);
  stat(s, 9.9, 1.5, 2.83, fmt(F.at_risk), "at-risk students (" + K.at_risk_rate_pct.toFixed(1) + "% of " + fmt(F.students) + ")", HEX.red);
  s.addText([
    { text: "Programmes, courses, instructors and study modes perform almost the same (programme averages within 1 point).", options: { bullet: true, breakLine: true } },
    { text: `Late submissions (${F.late_rate.toFixed(1)}% of all) score ${F.late_gap.toFixed(1)} points lower and pass ${F.pass_late.toFixed(0)}% vs ${F.pass_on.toFixed(0)}%.`, options: { bullet: true, breakLine: true } },
    { text: `Risk is a student-level problem: ${fmt(F.only_low)} students fail on average score, ${F.only_late + F.only_missing} on lateness or missing work only, ${F.multi} on several reasons.`, options: { bullet: true, breakLine: true } },
    { text: "Action: weekly early-warning list for the Student Success Office plus deadline reminders before the 22:00 submission peak.", options: { bullet: true } },
  ], { x: 0.6, y: 3.4, w: 12.1, h: 3.0, fontSize: 18, color: HEX.text, paraSpaceAfter: 10, isTextBox: true, margin: 0, valign: "top" });
  notes(s, "Four numbers to remember: clean rows, average score, the late penalty and the at-risk count.");
}

// ---------------------------------------------------------------- 3 Approach
{
  const s = newContent("Approach: a reproducible pipeline, raw files to decisions");
  const steps = [
    ["1", "Profile", "3 raw CSV files, every spelling and date format listed"],
    ["2", "Clean (Python)", "One function per rule, rejected rows kept with a reason"],
    ["3", "Load (SQL)", "Star schema with keys and CHECK constraints"],
    ["4", "Analyse (SQL)", "15 business questions, CTEs and window functions"],
    ["5", "Visualise (Python)", "8 charts, each with a one-sentence insight"],
  ];
  steps.forEach((st, i) => {
    const x = 0.6 + i * 2.45;
    s.addShape(pres.shapes.OVAL, { x: x + 0.7, y: 1.7, w: 0.8, h: 0.8, fill: { color: HEX.teal }, line: { color: HEX.teal }, objectName: "step circle" });
    s.addText(st[0], { x: x + 0.7, y: 1.7, w: 0.8, h: 0.8, fontSize: 24, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
    s.addText(st[1], { x, y: 2.65, w: 2.2, h: 0.45, fontSize: 18, bold: true, color: HEX.dark, align: "center", isTextBox: true, margin: 0 });
    s.addText(st[2], { x, y: 3.15, w: 2.2, h: 1.1, fontSize: 14, color: HEX.text, align: "center", valign: "top", isTextBox: true, margin: 0 });
  });
  card(s, 0.6, 4.7, 12.13, 1.3, HEX.light);
  s.addText([
    { text: "Rules applied: ", options: { bold: true } },
    { text: "BR-01 to BR-09 from the BRD, each logged with the rows it affected. " },
    { text: "Nothing is edited by hand: ", options: { bold: true } },
    { text: "run the notebook top to bottom and the same clean files, database and report are produced." },
  ], { x: 0.85, y: 4.7, w: 11.6, h: 1.3, fontSize: 16, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  notes(s, "Reproducibility is a non-functional requirement: all steps are code. Python used sqlite3 and pandas because SQLAlchemy was not installable offline; the loader shows the one-line change for other databases.");
}

// ---------------------------------------------------------------- 4 Data quality
{
  const s = newContent("Data quality: the export needed real repair");
  const labels = D.dq.map((r) => r[0]), vals = D.dq.map((r) => r[1]);
  s.addChart(pres.charts.BAR, [{ name: "Rows affected", labels, values: vals }], {
    x: 0.6, y: 1.4, w: 8.4, h: 4.7, barDir: "bar", chartColors: [HEX.teal], showValue: true, dataLabelFontSize: 11, dataLabelFormatCode: "#,##0",
    catAxisLabelFontSize: 11, catAxisLabelColor: HEX.text, catAxisOrientation: "maxMin", valAxisLabelFontSize: 10, valAxisLabelColor: HEX.grey,
    valGridLine: { color: "E3E9EC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, valAxisLabelFormatCode: "#,##0",
    showTitle: true, title: "Rows affected per issue (fact table)", titleFontSize: 14, titleColor: HEX.dark,
    showValAxisTitle: true, valAxisTitle: "Rows", valAxisTitleFontSize: 11, showCatAxisTitle: false,
  });
  stat(s, 9.3, 1.5, 3.43, fmt(D.rows.assessment_attempts.rows_rejected), "rows rejected (" + (D.rows.assessment_attempts.rows_rejected / 1000).toFixed(1) + "% of raw), all saved with a reason", HEX.red);
  stat(s, 9.3, 3.25, 3.43, "100%", "of raw rows accounted for: clean + rejected = raw", HEX.green);
  card(s, 9.3, 5.0, 3.43, 1.1, HEX.light);
  s.addText("Empty values that are correct by design (Missing / Submitted) were NOT imputed.", { x: 9.45, y: 5.0, w: 3.15, h: 1.1, fontSize: 13, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  notes(s, "Highlight the BR-04 decision: Missing attempts have empty submission and score by design, so they stay empty. Impossible time-spent values were set to NULL, not deleted, because the score is still valid.");
}

// ---------------------------------------------------------------- 5 Database
{
  const s = newContent("Database: star schema, rules enforced as constraints");
  s.addImage({ path: path.join(ROOT, "sql", "erd.png"), x: 0.6, y: 1.35, w: 7.9, h: 5.1, sizing: { type: "contain", w: 7.9, h: 5.1 }, altText: "Star schema ERD: assessment_attempts fact table with students, courses and dim_date" });
  const items = [
    ["Fact + 3 dimensions", "assessment_attempts, students, courses and a generated dim_date (731 days)."],
    ["Rules as CHECKs", "max score per type, score 0..max, Missing = no score, time 0..2,880 min."],
    ["Proven load", "Row counts match the clean files; 0 foreign-key violations; 0 rule violations."],
    ["Fast queries", "Indexes on dates, foreign keys, status and assessment type."],
  ];
  items.forEach((it, i) => {
    const y = 1.4 + i * 1.2;
    card(s, 8.8, y, 3.93, 1.08, HEX.light);
    s.addText([{ text: it[0], options: { bold: true, color: HEX.dark, breakLine: true } }, { text: it[1], options: { color: HEX.text } }],
      { x: 8.95, y, w: 3.65, h: 1.08, fontSize: 12, isTextBox: true, margin: 0, valign: "middle" });
  });
  notes(s, "Show the ERD: the fact table links to students and courses, and to dim_date twice (due date and submission date).");
}

// ---------------------------------------------------------------- 6 KPIs
{
  const s = newContent("Six KPIs, using the exact BRD definitions");
  const k = [[K.avg_score_pct.toFixed(1) + "%", "Average score %"], [K.pass_rate_pct.toFixed(1) + "%", "Pass rate (score >= 50%)"], [K.late_submission_rate_pct.toFixed(1) + "%", "Late submission rate"],
             [K.missing_rate_pct.toFixed(1) + "%", "Missing rate"], [K.at_risk_rate_pct.toFixed(1) + "%", "At-risk rate"], [K.avg_lead_time_hours.toFixed(1) + " h", "Average lead time before deadline"]];
  k.forEach((v, i) => stat(s, 0.6 + (i % 3) * 2.5, 1.4 + Math.floor(i / 3) * 1.8, 2.3, v[0], v[1], i === 2 || i === 4 ? HEX.red : HEX.teal));
  const hdr = ["Programme", "Avg score", "Pass rate", "Late", "Missing", "At-risk"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dark }, fontSize: 12 } }));
  const rows = D.programmes.map((p) => [p.program, p.avg_score_pct.toFixed(1) + "%", p.pass_rate_pct.toFixed(1) + "%", p.late_submission_rate_pct.toFixed(1) + "%", p.missing_rate_pct.toFixed(1) + "%", p.at_risk_rate_pct.toFixed(1) + "%"]
    .map((t) => ({ text: t, options: { fontSize: 12, color: HEX.text } })));
  s.addTable([hdr, ...rows], { x: 8.2, y: 1.4, w: 4.55, colW: [1.35, 0.65, 0.65, 0.6, 0.65, 0.65], border: { type: "solid", color: "D5DEE2", pt: 0.5 }, rowH: 0.42, valign: "middle", margin: 0.05 });
  s.addText("KPIs by programme", { x: 8.2, y: 4.7, w: 4.5, h: 0.4, fontSize: 12, italic: true, color: HEX.grey, isTextBox: true, margin: 0 });
  insightBar(s, "Every KPI is almost identical across programmes, so improvement must come from individual students, not from programme-level changes.");
  notes(s, "All six KPIs are computed in SQL (KPI-01 to KPI-04) with the definitions from Section 11 of the BRD.");
}

// ---------------------------------------------------------------- 7 Uniform performance
{
  const s = newContent("Performance is uniform: no outlier programme or course");
  const progs = D.programmes;
  s.addChart(pres.charts.BAR, [{ name: "Average score %", labels: progs.map((p) => p.program), values: progs.map((p) => p.avg_score_pct) }], {
    x: 0.6, y: 1.4, w: 6.8, h: 4.6, barDir: "col", chartColors: [HEX.teal], showValue: true, dataLabelFormatCode: "0.0", dataLabelFontSize: 12,
    catAxisLabelFontSize: 11, catAxisLabelColor: HEX.text, valAxisLabelFontSize: 10, valAxisLabelColor: HEX.grey, valAxisMinVal: 60, valAxisMaxVal: 75,
    valGridLine: { color: "E3E9EC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Average score % by programme", titleFontSize: 14, titleColor: HEX.dark,
    showValAxisTitle: true, valAxisTitle: "Average score (% of maximum)", valAxisTitleFontSize: 11, showCatAxisTitle: true, catAxisTitle: "Programme", catAxisTitleFontSize: 11,
  });
  const facts = [
    ["0.8 pts", "spread between best and worst programme"],
    ["81.6-82.4%", "pass rate of the 10 hardest courses (overall 83.5%)"],
    ["2.2 pts", "spread between best and worst instructor"],
    ["< 1 pt", "effect of study mode or scholarship"],
  ];
  facts.forEach((f, i) => {
    const y = 1.4 + i * 1.15;
    card(s, 7.8, y, 4.93, 1.0, HEX.light);
    s.addText(f[0], { x: 7.95, y, w: 1.95, h: 1.0, fontSize: 22, bold: true, color: HEX.teal, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "middle" });
    s.addText(f[1], { x: 9.95, y, w: 2.65, h: 1.0, fontSize: 13, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  });
  insightBar(s, "With such small gaps, blanket programme-level interventions would not help: target the individual students who are struggling.");
  notes(s, "BQ-02, BQ-03, BQ-08 and BQ-09. Statistical tests confirm that small differences are detectable only because we have 85,000 graded rows; they are too small to act on.");
}

// ---------------------------------------------------------------- 8 Lateness
{
  const s = newContent("Lateness is the strongest performance signal in the data");
  const late = D.late.find((r) => r.submission_timing === "Late"), on = D.late.find((r) => r.submission_timing === "On time");
  s.addChart(pres.charts.BAR, [{ name: "Average score %", labels: ["On time", "Late"], values: [on.avg_score_pct, late.avg_score_pct] },
                               { name: "Pass rate %", labels: ["On time", "Late"], values: [on.pass_rate_pct, late.pass_rate_pct] }], {
    x: 0.6, y: 1.4, w: 7.0, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [HEX.teal, HEX.amber], showValue: true, dataLabelFormatCode: "0.0", dataLabelFontSize: 12,
    catAxisLabelFontSize: 12, catAxisLabelColor: HEX.text, valAxisLabelFontSize: 10, valAxisLabelColor: HEX.grey, valAxisMinVal: 0, valAxisMaxVal: 100,
    valGridLine: { color: "E3E9EC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: true, legendPos: "b", legendFontSize: 12,
    showTitle: true, title: "Late vs on-time submissions (graded attempts)", titleFontSize: 14, titleColor: HEX.dark,
    showValAxisTitle: true, valAxisTitle: "Percent", valAxisTitleFontSize: 11, showCatAxisTitle: true, catAxisTitle: "Submission timing", catAxisTitleFontSize: 11,
  });
  stat(s, 8.0, 1.5, 4.73, "13.9%", "of " + fmt(91624) + " submissions are late (flat across programmes, types, devices)", HEX.red);
  stat(s, 8.0, 3.25, 4.73, "-" + F.late_gap.toFixed(1) + " pts", "average score of late work (p < 0.001)", HEX.red);
  card(s, 8.0, 5.0, 4.73, 1.0, HEX.light);
  s.addText("Submitting 24 h early scores the same as 1 h early: the penalty is about missing the deadline.", { x: 8.15, y: 5.0, w: 4.45, h: 1.0, fontSize: 13, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  insightBar(s, `Late work passes ${F.pass_late.toFixed(0)}% of the time versus ${F.pass_on.toFixed(0)}% on time, in every assessment type.`);
  notes(s, "BQ-05. Late = submission datetime after due datetime (BR-05), after combining submission date and time. This is an association, not proof of causation.");
}

// ---------------------------------------------------------------- 9 Submission behaviour
{
  const s = newContent("Students submit in the evening, strong and weak alike");
  s.addChart(pres.charts.BAR, [{ name: "Submissions", labels: D.hours.map((h) => String(h.hour_of_day)), values: D.hours.map((h) => h.submissions) }], {
    x: 0.6, y: 1.4, w: 8.2, h: 4.6, barDir: "col", chartColors: [HEX.teal], showValue: false, catAxisLabelFontSize: 11, catAxisLabelColor: HEX.text,
    valAxisLabelFontSize: 10, valAxisLabelColor: HEX.grey, valAxisLabelFormatCode: "#,##0", valGridLine: { color: "E3E9EC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Submissions by hour of day", titleFontSize: 14, titleColor: HEX.dark,
    showValAxisTitle: true, valAxisTitle: "Number of submissions", valAxisTitleFontSize: 11, showCatAxisTitle: true, catAxisTitle: "Hour of day (0-23)", catAxisTitleFontSize: 11,
  });
  stat(s, 9.1, 1.5, 3.63, F.peak_hour + ":00", "busiest hour of the day", HEX.amber);
  stat(s, 9.1, 3.25, 3.63, F.evening_share.toFixed(0) + "%", "of submissions between 18:00 and 23:59");
  card(s, 9.1, 5.0, 3.63, 1.0, HEX.light);
  s.addText("Average lead time: " + K.avg_lead_time_hours.toFixed(1) + " hours before the deadline.", { x: 9.25, y: 5.0, w: 3.35, h: 1.0, fontSize: 13, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  insightBar(s, "Students above and below the 50% average show the same hourly pattern (max gap 0.5 points), so hour of day does not identify weak students.");
  notes(s, "BQ-06 and BQ-07. Reminders should go out before the evening peak. Hour of day is useful for timing messages, not for selecting students.");
}

// ---------------------------------------------------------------- 10 At risk
{
  const s = newContent(`Early-warning list: ${fmt(F.at_risk)} students meet the at-risk rule`);
  const r = D.reasons;
  s.addChart(pres.charts.BAR, [{ name: "Students", labels: ["Average score < 50% only", "40%+ late only", "3+ missing only", "Two or more reasons"], values: [r.low_only, r.late_only, r.missing_only, r.multi] }], {
    x: 0.6, y: 1.4, w: 6.6, h: 4.6, barDir: "bar", chartColors: [HEX.red], showValue: true, dataLabelFormatCode: "#,##0", dataLabelFontSize: 12,
    catAxisLabelFontSize: 12, catAxisLabelColor: HEX.text, catAxisOrientation: "maxMin", valAxisLabelFontSize: 10, valAxisLabelColor: HEX.grey,
    valGridLine: { color: "E3E9EC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Why students are flagged (BQ-14 rule)", titleFontSize: 14, titleColor: HEX.dark,
    showValAxisTitle: true, valAxisTitle: "Number of students", valAxisTitleFontSize: 11, showCatAxisTitle: false,
  });
  const hdr = ["Programme", "At-risk students"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dark }, fontSize: 13 } }));
  const rows = Object.entries(D.risk_by_program).map(([p, n]) => [p, fmt(n)].map((t) => ({ text: t, options: { fontSize: 13, color: HEX.text } })));
  s.addTable([hdr, ...rows], { x: 7.6, y: 1.5, w: 5.13, colW: [3.0, 2.13], border: { type: "solid", color: "D5DEE2", pt: 0.5 }, rowH: 0.42, valign: "middle", margin: 0.06 });
  card(s, 7.6, 4.55, 5.13, 1.45, HEX.light);
  s.addText([{ text: "vw_student_summary ", options: { bold: true, color: HEX.dark } },
             { text: "gives the Student Success Office one row per student: attempts, average score, pass rate, late %, missing count, risk flag and reasons." }],
    { x: 7.75, y: 4.55, w: 4.85, h: 1.45, fontSize: 13, color: HEX.text, isTextBox: true, margin: 0, valign: "middle" });
  insightBar(s, "The three reasons flag almost different students, so all three are needed; " + fmt(D.trend.Declining) + " more students show a falling score trend.");
  notes(s, "BQ-14, BQ-15 and BQ-12. The rule follows the BRD exactly. Start with the students flagged for several reasons, then lateness/missing work, then low average.");
}

// ---------------------------------------------------------------- 11 Recommendations
{
  const s = newContent("Recommendations: four actions for named stakeholders");
  D.recs.forEach((r, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 6.15, y = 1.4 + row * 2.75;
    card(s, x, y, 5.95, 2.55, HEX.light);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.2, w: 0.55, h: 0.55, fill: { color: HEX.teal }, line: { color: HEX.teal }, objectName: "rec number" });
    s.addText(String(i + 1), { x: x + 0.2, y: y + 0.2, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
    s.addText(r[0], { x: x + 0.9, y: y + 0.2, w: 4.9, h: 0.55, fontSize: 16, bold: true, color: HEX.dark, valign: "middle", isTextBox: true, margin: 0 });
    const short = [
      `Work the weekly list from vw_student_summary: ${F.multi} multi-reason students first, then late/missing-work students, then low-average students; watch ${fmt(F.declining)} declining students.`,
      `Send reminders at 12:00 and 18:00 on due days and allow one 24-hour grace request per term; lateness costs ${F.late_gap.toFixed(1)} points.`,
      `Validate at the source: dropdowns, numeric-only scores, foreign keys, mandatory submission time. Prevents ${fmt(F.rows_rejected)} rejected rows.`,
      `Adopt the six KPIs as a monthly dashboard with targets for late rate and at-risk rate; focus on students, not programmes.`,
    ][i];
    s.addText(short, { x: x + 0.2, y: y + 0.85, w: 5.55, h: 1.6, fontSize: 14, color: HEX.text, isTextBox: true, margin: 0, valign: "top" });
  });
  notes(s, "Each recommendation is addressed to a stakeholder from Section 5 of the BRD and backed by a number from the analysis.");
}

// ---------------------------------------------------------------- 12 Limitations and next steps
{
  const s = pres.addSlide({ masterName: "TITLE_DARK" });
  s.addText("Limitations and what the data owner should fix", { x: 0.6, y: 0.4, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: "FFFFFF", fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  s.addText("Limitations", { x: 0.6, y: 1.5, w: 5.9, h: 0.45, fontSize: 20, bold: true, color: HEX.amber, isTextBox: true, margin: 0 });
  s.addText([
    { text: "Synthetic, near-uniform data: re-test 'no difference' findings on real data.", options: { bullet: true, breakLine: true } },
    { text: "Associations only: lateness may not cause lower scores.", options: { bullet: true, breakLine: true } },
    { text: `${fmt(F.rows_rejected)} rows rejected; 713 submitted attempts lack a submission time.`, options: { bullet: true, breakLine: true } },
    { text: "No drop-out field, so the at-risk rule cannot be validated; students with 2-4 attempts can be flagged by one bad result.", options: { bullet: true } },
  ], { x: 0.6, y: 2.05, w: 5.9, h: 4.3, fontSize: 15, color: "FFFFFF", paraSpaceAfter: 9, isTextBox: true, margin: 0, valign: "top" });
  s.addText("Fix at the source (LMS Administration)", { x: 6.9, y: 1.5, w: 5.9, h: 0.45, fontSize: 20, bold: true, color: HEX.amber, isTextBox: true, margin: 0 });
  s.addText([
    { text: "Controlled lists for type, device, programme, governorate.", options: { bullet: true, breakLine: true } },
    { text: "Numeric-only score; 'absent' and 'pending' belong in status.", options: { bullet: true, breakLine: true } },
    { text: "One ISO 8601 date/time format; submission date and time in one column.", options: { bullet: true, breakLine: true } },
    { text: "Unique attempt_id and enforced student/course keys.", options: { bullet: true, breakLine: true } },
    { text: "No 9999 placeholders in time spent; always log submission time.", options: { bullet: true } },
  ], { x: 6.9, y: 2.05, w: 5.9, h: 4.3, fontSize: 15, color: "FFFFFF", paraSpaceAfter: 9, isTextBox: true, margin: 0, valign: "top" });
  s.addText("Thank you - questions?", { x: 0.6, y: 6.5, w: 8, h: 0.5, fontSize: 18, italic: true, color: "CFE3EA", isTextBox: true, margin: 0 });
  notes(s, "Be honest about the limits: the data is synthetic and very uniform. The at-risk rule is the BRD's; a minimum-attempts condition would make it more stable.");
}

(async () => {
  const out = path.join(ROOT, "reports", "presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("written", out);
})();
