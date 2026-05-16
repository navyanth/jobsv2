import sqlite3
import os
from config import DB_PATH

def generate_html_report():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM seen_jobs ORDER BY seen_at DESC")
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            print("Database is empty.")
            return

        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Naukri Job Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --accent: #38bdf8;
            --border: #334155;
        }}
        
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-primary);
            margin: 0;
            padding: 2rem;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        
        .container {{
            width: 100%;
            max-width: 1200px;
        }}
        
        h1 {{
            font-weight: 600;
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
            background: linear-gradient(to right, #38bdf8, #818cf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        
        .stats {{
            color: var(--text-secondary);
            margin-bottom: 2rem;
            font-size: 1.1rem;
        }}
        
        .job-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 1.5rem;
        }}
        
        .job-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            transition: transform 0.2s, box-shadow 0.2s;
            cursor: pointer;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        
        .job-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
            border-color: var(--accent);
        }}
        
        .job-title {{
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--accent);
            margin-bottom: 0.5rem;
        }}
        
        .company {{
            font-size: 1rem;
            font-weight: 400;
            color: var(--text-primary);
            margin-bottom: 0.25rem;
        }}
        
        .location {{
            font-size: 0.875rem;
            color: var(--text-secondary);
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        
        .footer {{
            margin-top: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-top: 1px solid var(--border);
            padding-top: 1rem;
        }}
        
        .date {{
            font-size: 0.75rem;
            color: var(--text-secondary);
        }}
        
        .view-btn {{
            background: transparent;
            border: 1px solid var(--accent);
            color: var(--accent);
            padding: 0.4rem 0.8rem;
            border-radius: 6px;
            text-decoration: none;
            font-size: 0.875rem;
            transition: 0.2s;
        }}
        
        .view-btn:hover {{
            background: var(--accent);
            color: var(--bg-color);
        }}
        
        @media (max-width: 640px) {{
            .job-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Scraped Jobs Dashboard</h1>
        <p class="stats">Found {len(rows)} jobs in database.</p>
        
        <div class="job-grid">
"""
        
        for row in rows:
            html_content += f"""
            <div class="job-card">
                <div>
                    <div class="job-title">{row['title']}</div>
                    <div class="company">{row['company']}</div>
                    <div class="location">📍 {row['location']}</div>
                </div>
                <div class="footer">
                    <span class="date">📅 {row['seen_at']}</span>
                    <a href="{row['url']}" target="_blank" class="view-btn">View Job</a>
                </div>
            </div>
"""
            
        html_content += """
        </div>
    </div>
</body>
</html>
"""
        
        report_path = os.path.join(os.getcwd(), "job_report.html")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html_content)
            
        print(f"\nHTML Report generated: {report_path}")
        return report_path

    except Exception as e:
        print(f"Error generating report: {e}")
        return None

if __name__ == "__main__":
    report_file = generate_html_report()
    if report_file:
        import webbrowser
        webbrowser.open(f"file://{report_file}")
