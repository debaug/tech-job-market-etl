import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict
import re

def run_job_pipeline():
    # 1. Configuration & Setup
    categories = ['devops', 'python', 'javascript', 'react', 'backend', 'data', 'aws', 'fullstack']
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    all_jobs = {}

    print("=== Starting Tech Market ETL Pipeline ===")
    print("Fetching data across categories...")

    # 2. Extract: Fetch data from multiple API endpoints
    for cat in categories:
        url = f"https://remoteok.com/api?tag={cat}"
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json()[1:]  # Skip API metadata entry
                for job in data:
                    job_id = job.get('id')
                    if job_id and job_id not in all_jobs:
                        all_jobs[job_id] = job
                print(f" -> Category '{cat}': Aggregated {len(all_jobs)} unique jobs total.")
        except Exception as e:
            print(f" -> Error fetching '{cat}': {e}")

    print(f"\n[Extraction Complete] Total unique jobs collected: {len(all_jobs)}")

    # 3. Transform: Parse, Clean, and Extract Metrics
    core_skills = [
        'python', 'javascript', 'typescript', 'react', 'node', 
        'aws', 'docker', 'sql', 'java', 'go', 'rust', 
        'kubernetes', 'c++', 'postgres', 'linux', 'git'
    ]

    skill_stats = defaultdict(lambda: {'count': 0, 'salaries': []})
    salary_pattern = re.compile(r'\$(\d{2,3})[,\.]?(\d{3})|\$(\d{2,3})k', re.IGNORECASE)

    for job in all_jobs.values():
        tags = [t.lower() for t in job.get("tags", [])]
        text_content = (job.get("position", "") + " " + job.get("description", "")).lower()
        
        # Base salary from structured fields
        sal_min = job.get("salary_min", 0)
        sal_max = job.get("salary_max", 0)
        base_sal = (sal_min + sal_max) / 2 if (sal_min or sal_max) else 0

        # Regex fallback for salary in description
        if base_sal == 0:
            matches = salary_pattern.findall(text_content)
            extracted_vals = []
            for match in matches:
                if match[0] and match[1]:
                    val = float(match[0] + match[1])
                elif match[2]:
                    val = float(match[2]) * 1000
                else:
                    continue
                if 40000 <= val <= 350000:
                    extracted_vals.append(val)
            if extracted_vals:
                base_sal = sum(extracted_vals) / len(extracted_vals)

        # Skill matching logic
        for skill in core_skills:
            if skill in tags or re.search(r'\b' + re.escape(skill) + r'\b', text_content):
                skill_stats[skill]['count'] += 1
                if base_sal > 0:
                    skill_stats[skill]['salaries'].append(base_sal)

    # Compile structured summary
    records = []
    for skill, data in skill_stats.items():
        if data['count'] > 0:
            avg_sal = sum(data['salaries']) / len(data['salaries']) if data['salaries'] else 0
            records.append({
                'Skill': skill,
                'Demand_Count': data['count'],
                'Avg_Salary_USD': round(avg_sal, 2)
            })

    df = pd.DataFrame(records).sort_values(by='Demand_Count', ascending=False)

    print("\n=== EXPANDED TECH MARKET MATRIX ===")
    print(df.to_string(index=False))

    # Save to CSV
    df.to_csv("tech_market_analysis.csv", index=False)
    print("\nDataset successfully saved to 'tech_market_analysis.csv'.")

    # 4. Load/Visualize: Generate Dashboard
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    sns.barplot(
        ax=axes[0], x='Demand_Count', y='Skill', data=df, 
        hue='Skill', palette='viridis', legend=False
    )
    axes[0].set_title(f'Skill Demand Across {len(all_jobs)} Unique Jobs', fontsize=12)
    axes[0].set_xlabel('Job Postings Count')

    sns.barplot(
        ax=axes[1], x='Avg_Salary_USD', y='Skill', 
        data=df[df['Avg_Salary_USD'] > 0], 
        hue='Skill', palette='magma', legend=False
    )
    axes[1].set_title('Average Estimated Salary (USD)', fontsize=12)
    axes[1].set_xlabel('Salary ($)')

    plt.tight_layout()
    plt.savefig('tech_market_dashboard.png')
    print("Dashboard visual saved as 'tech_market_dashboard.png'.")

if __name__ == "__main__":
    run_job_pipeline()
