import pandas as pd
import glob
from datetime import datetime

def analyze_results():
    """Analyze historical ping results."""
    files = glob.glob('ping_results_*.csv')
    if not files:
        print("No results found")
        return
    
    # Load all results
    dfs = []
    for f in files:
        df = pd.read_csv(f)
        dfs.append(df)
    
    all_results = pd.concat(dfs)
    
    # Calculate uptime per target
    uptime = all_results.groupby('Target')['Status'].apply(
        lambda x: (x == 'success').sum() / len(x) * 100
    )
    
    # Calculate average latency
    avg_latency = all_results[all_results['Status'] == 'success'].groupby('Target')['Latency (ms)'].mean()
    
    # Generate report
    report = pd.DataFrame({
        'Uptime %': uptime,
        'Avg Latency (ms)': avg_latency
    })
    
    report.to_csv('sla_report.csv')
    print("📊 SLA Report generated: sla_report.csv")
    print(report)

if __name__ == "__main__":
    analyze_results()