import csv
from datetime import datetime

CSV_PATH = "/Users/shochen/Downloads/group_membership_20260605053706.csv"
OUTPUT_PATH = "/Users/shochen/Downloads/engoo_hr_report.html"

def load_data(filepath):
    rows = []
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row["email"].strip().strip('"')
            if not email:
                continue
            total   = int(row["lessons_total"])
            booked  = int(row["lessons_total_booked"])
            completed  = int(row["lessons_total_completed"])
            cancelled  = int(row["lessons_total_cancelled"])
            s_noshow   = int(row["lessons_total_student_no_show"])
            t_noshow   = int(row["lessons_total_teacher_no_show"])

            attendance = completed / booked if booked > 0 else None
            remaining  = total - completed

            rows.append({
                "email":      email,
                "total":      total,
                "booked":     booked,
                "completed":  completed,
                "cancelled":  cancelled,
                "s_noshow":   s_noshow,
                "t_noshow":   t_noshow,
                "attendance": attendance,
                "remaining":  remaining,
            })
    rows.sort(key=lambda r: (r["attendance"] is None, r["attendance"] if r["attendance"] is not None else 0))
    return rows

def attendance_class(rate):
    if rate is None: return "na"
    if rate >= 0.90: return "green"
    if rate >= 0.75: return "yellow"
    return "red"

def fmt_pct(rate):
    if rate is None: return "—"
    return f"{rate*100:.1f}%"

def build_html(rows):
    total_students = len(rows)
    active = [r for r in rows if r["booked"] > 0]
    inactive = [r for r in rows if r["booked"] == 0]
    avg_att = sum(r["attendance"] for r in active) / len(active) if active else 0
    at_risk = [r for r in active if r["attendance"] is not None and r["attendance"] < 0.75]
    total_completed_sum = sum(r["completed"] for r in rows)
    total_booked_sum    = sum(r["booked"]    for r in rows)
    overall_att = total_completed_sum / total_booked_sum if total_booked_sum > 0 else 0

    def row_html(r, idx):
        cls = attendance_class(r["attendance"])
        risk_icon = "🔴" if cls == "red" else ("🟡" if cls == "yellow" else ("✅" if cls == "green" else "⚪"))
        name = r["email"].split("@")[0]
        return f"""
        <tr>
          <td class="center">{idx}</td>
          <td class="name">{name}<br><small>{r['email']}</small></td>
          <td class="center">{r['total']}</td>
          <td class="center">{r['booked']}</td>
          <td class="center">{r['completed']}</td>
          <td class="center">{r['cancelled']}</td>
          <td class="center warn-red">{r['s_noshow'] if r['s_noshow']>0 else '—'}</td>
          <td class="center warn-orange">{r['t_noshow'] if r['t_noshow']>0 else '—'}</td>
          <td class="center badge-{cls}">{fmt_pct(r['attendance'])} {risk_icon}</td>
          <td class="center">{r['remaining']}</td>
        </tr>"""

    rows_html = "\n".join(row_html(r, i+1) for i, r in enumerate(rows))

    inactive_html = ""
    if inactive:
        inactive_html = "<tr><td colspan='10' class='inactive-header'>以下學員尚未預約課程</td></tr>"
        for r in inactive:
            name = r["email"].split("@")[0]
            inactive_html += f"""
        <tr class='inactive-row'>
          <td class='center'>—</td>
          <td class='name'>{name}<br><small>{r['email']}</small></td>
          <td class='center'>{r['total']}</td>
          <td colspan='7' class='center' style='color:#999'>尚未預約</td>
        </tr>"""

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Engoo HR 出席報表</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f0f2f5; color: #1a1a2e; }}
  .container {{ max-width: 1200px; margin: 0 auto; padding: 24px 16px; }}

  header {{ background: linear-gradient(135deg, #2c3e7a, #1a9eb5); color: white; border-radius: 12px; padding: 28px 32px; margin-bottom: 24px; }}
  header h1 {{ font-size: 1.6rem; margin-bottom: 4px; }}
  header p  {{ opacity: 0.8; font-size: 0.9rem; }}

  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 28px; }}
  .kpi-card {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); border-left: 4px solid #ccc; }}
  .kpi-card.blue   {{ border-color: #2c7be5; }}
  .kpi-card.green  {{ border-color: #00c97e; }}
  .kpi-card.yellow {{ border-color: #f0a500; }}
  .kpi-card.red    {{ border-color: #e53e3e; }}
  .kpi-card .label {{ font-size: 0.78rem; color: #666; text-transform: uppercase; letter-spacing: .5px; margin-bottom: 6px; }}
  .kpi-card .value {{ font-size: 1.9rem; font-weight: 700; }}
  .kpi-card.red .value {{ color: #e53e3e; }}
  .kpi-card.green .value {{ color: #00a86b; }}
  .kpi-card.yellow .value {{ color: #c47f00; }}

  .legend {{ display:flex; gap:16px; margin-bottom:16px; font-size:0.82rem; }}
  .legend-item {{ display:flex; align-items:center; gap:6px; }}
  .dot {{ width:12px; height:12px; border-radius:3px; }}

  table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,.08); font-size: 0.88rem; }}
  thead tr {{ background: #2c3e7a; color: white; }}
  th {{ padding: 12px 10px; text-align: center; font-weight: 600; font-size: 0.8rem; }}
  th.left {{ text-align: left; }}
  td {{ padding: 11px 10px; border-bottom: 1px solid #f0f0f0; vertical-align: middle; }}
  td.center {{ text-align: center; }}
  td.name {{ font-size: 0.84rem; line-height: 1.4; }}
  td.name small {{ color: #888; font-size: 0.75rem; }}
  tr:hover td {{ background: #fafbff; }}

  .badge-green  {{ background: #d4f5e9; color: #1a7a4a; border-radius: 20px; font-weight: 700; padding: 3px 8px; }}
  .badge-yellow {{ background: #fff3cd; color: #856404; border-radius: 20px; font-weight: 700; padding: 3px 8px; }}
  .badge-red    {{ background: #fde8e8; color: #c0392b; border-radius: 20px; font-weight: 700; padding: 3px 8px; }}
  .badge-na     {{ background: #f0f0f0; color: #999; border-radius: 20px; padding: 3px 8px; }}

  .warn-red    {{ color: #c0392b; font-weight: 600; }}
  .warn-orange {{ color: #e67e22; font-weight: 600; }}

  .inactive-header {{ background: #f8f8f8; color: #999; font-size: 0.8rem; padding: 10px; text-align: center; }}
  .inactive-row td {{ opacity: 0.5; background: #fafafa; }}

  .note {{ font-size: 0.78rem; color: #888; margin-top: 16px; text-align: right; }}
</style>
</head>
<body>
<div class="container">

  <header>
    <h1>📊 Engoo 學員出席分析報表</h1>
    <p>報表產生時間：{generated} ｜ 合約期間：2025-11-01 ～ 2026-10-27</p>
  </header>

  <div class="kpi-grid">
    <div class="kpi-card blue">
      <div class="label">總學員數</div>
      <div class="value">{total_students}</div>
    </div>
    <div class="kpi-card blue">
      <div class="label">已啟動學員</div>
      <div class="value">{len(active)}</div>
    </div>
    <div class="kpi-card green">
      <div class="label">整體出席率</div>
      <div class="value">{overall_att*100:.1f}%</div>
    </div>
    <div class="kpi-card yellow">
      <div class="label">平均出席率（已上課）</div>
      <div class="value">{avg_att*100:.1f}%</div>
    </div>
    <div class="kpi-card red">
      <div class="label">需關注學員（＜75%）</div>
      <div class="value">{len(at_risk)}</div>
    </div>
    <div class="kpi-card blue">
      <div class="label">總完成堂數</div>
      <div class="value">{total_completed_sum}</div>
    </div>
  </div>

  <div class="legend">
    <strong>出席率：</strong>
    <span class="legend-item"><span class="dot" style="background:#d4f5e9;border:1px solid #1a7a4a"></span>✅ 優良 ≥ 90%</span>
    <span class="legend-item"><span class="dot" style="background:#fff3cd;border:1px solid #856404"></span>🟡 留意 75–89%</span>
    <span class="legend-item"><span class="dot" style="background:#fde8e8;border:1px solid #c0392b"></span>🔴 需關注 ＜ 75%</span>
  </div>

  <table>
    <thead>
      <tr>
        <th>#</th>
        <th class="left">學員帳號</th>
        <th>方案堂數</th>
        <th>預約堂數</th>
        <th>完成堂數</th>
        <th>取消堂數</th>
        <th>學生爽約</th>
        <th>老師爽約</th>
        <th>出席率</th>
        <th>剩餘堂數</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
      {inactive_html}
    </tbody>
  </table>

  <p class="note">出席率 ＝ 完成堂數 ÷ 預約堂數 ｜ 資料來源：group_membership report ｜ 自動產生，請勿手動修改</p>
</div>
</body>
</html>"""

if __name__ == "__main__":
    rows = load_data(CSV_PATH)
    html = build_html(rows)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ 報表已產生：{OUTPUT_PATH}")
    print(f"   共 {len(rows)} 位學員（含未啟動）")
