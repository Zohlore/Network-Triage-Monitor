import os
import csv
import json
import time
import logging
import datetime
import requests
import schedule
from ping3 import ping
from dotenv import load_dotenv
from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

# Load environment variables
load_dotenv()

# Configuration
SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK_URL")
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK_URL")

# Load config file
with open('config.json', 'r') as f:
    CONFIG = json.load(f)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('network_monitor.log'),
        logging.StreamHandler()
    ]
)

# Data structures
@dataclass
class Target:
    name: str
    ip_address: str
    type: str
    expected_latency_ms: float

@dataclass
class PingResult:
    target_name: str
    ip_address: str
    timestamp: str
    latency_ms: Optional[float]
    status: str  # 'success', 'failure', 'timeout'
    message: str

@dataclass
class Incident:
    target_name: str
    ip_address: str
    timestamp: str
    status: str
    latency_ms: Optional[float]
    alert_sent: bool
    resolution: Optional[str] = None

# ---------- Helper Functions ----------

def load_targets(csv_file: str) -> List[Target]:
    """Load targets from CSV file."""
    targets = []
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            targets.append(Target(
                name=row['name'],
                ip_address=row['ip_address'],
                type=row['type'],
                expected_latency_ms=float(row['expected_latency_ms'])
            ))
    return targets

def check_target(target: Target, retries: int = 3) -> PingResult:
    """Ping a target and return results."""
    timestamp = datetime.datetime.now().isoformat()
    
    for attempt in range(retries):
        try:
            # Ping with timeout of 2 seconds
            latency = ping(target.ip_address, timeout=2, unit='ms')
            
            if latency is None:
                # No response (timeout)
                return PingResult(
                    target_name=target.name,
                    ip_address=target.ip_address,
                    timestamp=timestamp,
                    latency_ms=None,
                    status='timeout',
                    message=f'Request timed out after 2 seconds'
                )
            
            # Check if latency exceeds thresholds
            if latency > CONFIG['latency_critical_ms']:
                status = 'critical'
                message = f'High latency: {latency:.2f}ms (critical threshold: {CONFIG["latency_critical_ms"]}ms)'
            elif latency > CONFIG['latency_warning_ms']:
                status = 'warning'
                message = f'Latency: {latency:.2f}ms (warning threshold: {CONFIG["latency_warning_ms"]}ms)'
            else:
                status = 'success'
                message = f'Latency: {latency:.2f}ms (normal)'
            
            return PingResult(
                target_name=target.name,
                ip_address=target.ip_address,
                timestamp=timestamp,
                latency_ms=latency,
                status=status,
                message=message
            )
            
        except Exception as e:
            logging.error(f"Error pinging {target.ip_address}: {e}")
            if attempt == retries - 1:
                return PingResult(
                    target_name=target.name,
                    ip_address=target.ip_address,
                    timestamp=timestamp,
                    latency_ms=None,
                    status='error',
                    message=f'Error: {str(e)}'
                )
            time.sleep(1)  # Wait before retry
    
    return None  # Should never reach here

# ---------- Alerting Functions ----------

def send_slack_alert(incident: Incident) -> bool:
    """Send alert to Slack webhook."""
    if not SLACK_WEBHOOK:
        logging.warning("No Slack webhook configured")
        return False
    
    # Determine color based on severity
    if incident.status == 'critical':
        color = '#FF0000'  # Red
    elif incident.status == 'warning':
        color = '#FFA500'  # Orange
    else:
        color = '#FFFF00'  # Yellow
    
    payload = {
        "attachments": [
            {
                "color": color,
                "title": f"🚨 Network Alert: {incident.target_name}",
                "fields": [
                    {"title": "IP Address", "value": incident.ip_address, "short": True},
                    {"title": "Status", "value": incident.status.upper(), "short": True},
                    {"title": "Latency", "value": f"{incident.latency_ms:.2f}ms" if incident.latency_ms else "Timeout", "short": True},
                    {"title": "Time", "value": incident.timestamp, "short": False}
                ],
                "footer": "Network Triage Monitor",
                "ts": int(time.time())
            }
        ]
    }
    
    try:
        response = requests.post(SLACK_WEBHOOK, json=payload)
        if response.status_code == 200:
            logging.info(f"✅ Slack alert sent for {incident.target_name}")
            return True
        else:
            logging.error(f"Slack alert failed: {response.status_code}")
            return False
    except Exception as e:
        logging.error(f"Error sending Slack alert: {e}")
        return False

def send_discord_alert(incident: Incident) -> bool:
    """Send alert to Discord webhook."""
    if not DISCORD_WEBHOOK:
        logging.warning("No Discord webhook configured")
        return False
    
    # Determine color based on severity
    color_map = {'critical': 0xFF0000, 'warning': 0xFFA500, 'failure': 0xFF0000}
    color = color_map.get(incident.status, 0xFFFF00)
    
    payload = {
        "embeds": [
            {
                "title": f"🚨 Network Alert: {incident.target_name}",
                "color": color,
                "fields": [
                    {"name": "IP Address", "value": incident.ip_address, "inline": True},
                    {"name": "Status", "value": incident.status.upper(), "inline": True},
                    {"name": "Latency", "value": f"{incident.latency_ms:.2f}ms" if incident.latency_ms else "Timeout", "inline": True},
                    {"name": "Time", "value": incident.timestamp, "inline": False}
                ],
                "footer": {"text": "Network Triage Monitor"},
                "timestamp": incident.timestamp
            }
        ]
    }
    
    try:
        response = requests.post(DISCORD_WEBHOOK, json=payload)
        if response.status_code == 204:
            logging.info(f"✅ Discord alert sent for {incident.target_name}")
            return True
        else:
            logging.error(f"Discord alert failed: {response.status_code}")
            return False
    except Exception as e:
        logging.error(f"Error sending Discord alert: {e}")
        return False

def send_alerts(incident: Incident):
    """Send alerts to all configured webhooks."""
    if CONFIG['webhook_enabled']:
        sent = False
        if SLACK_WEBHOOK:
            sent = send_slack_alert(incident)
        if DISCORD_WEBHOOK:
            sent = send_discord_alert(incident) or sent
        incident.alert_sent = sent

# ---------- Monitoring Functions ----------

def monitor_targets():
    """Monitor all targets and log results."""
    logging.info("🔄 Starting monitoring cycle...")
    
    targets = load_targets('targets.csv')
    results = []
    incidents = []
    
    for target in targets:
        result = check_target(target)
        results.append(result)
        
        # Check if incident occurred
        if result.status in ['timeout', 'critical', 'error']:
            incident = Incident(
                target_name=result.target_name,
                ip_address=result.ip_address,
                timestamp=result.timestamp,
                status=result.status,
                latency_ms=result.latency_ms,
                alert_sent=False
            )
            incidents.append(incident)
            
            # Send alerts
            logging.warning(f"⚠️ Incident detected: {result.target_name} - {result.status}")
            send_alerts(incident)
            
        elif result.status == 'warning':
            # Log warning but don't send alert (unless you want to)
            logging.warning(f"⚠️ Warning: {result.target_name} - {result.message}")
        else:
            logging.info(f"✅ {result.target_name}: {result.message}")
    
    # Save results to CSV
    save_results(results)
    save_incidents(incidents)
    
    logging.info(f"✅ Monitoring cycle complete. {len(incidents)} incidents detected.")

def save_results(results: List[PingResult]):
    """Save ping results to CSV."""
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'ping_results_{timestamp}.csv'
    
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Target', 'IP Address', 'Timestamp', 'Latency (ms)', 'Status', 'Message'])
        for r in results:
            writer.writerow([
                r.target_name,
                r.ip_address,
                r.timestamp,
                f"{r.latency_ms:.2f}" if r.latency_ms else 'N/A',
                r.status,
                r.message
            ])
    logging.info(f"📊 Results saved to {filename}")

def save_incidents(incidents: List[Incident]):
    """Save incidents to CSV."""
    if not incidents:
        return
    
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'incidents_{timestamp}.csv'
    
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Target', 'IP Address', 'Timestamp', 'Status', 'Latency (ms)', 'Alert Sent'])
        for i in incidents:
            writer.writerow([
                i.target_name,
                i.ip_address,
                i.timestamp,
                i.status,
                f"{i.latency_ms:.2f}" if i.latency_ms else 'N/A',
                i.alert_sent
            ])
    logging.info(f"🚨 Incidents saved to {filename}")

def generate_sla_report():
    """Generate SLA compliance report."""
    logging.info("📊 Generating SLA report...")
    # This would analyze historical data and calculate uptime percentages
    # For now, we'll log a placeholder
    logging.info("📊 SLA Report generated (analysis would go here)")

# ---------- Schedule Setup ----------

def run_scheduled_monitoring():
    """Run monitoring on a schedule."""
    # Run immediately on startup
    monitor_targets()
    
    # Schedule regular monitoring
    interval = CONFIG['ping_interval_seconds']
    schedule.every(interval).seconds.do(monitor_targets)
    
    # Schedule SLA report generation
    report_interval = CONFIG['report_interval_minutes']
    schedule.every(report_interval).minutes.do(generate_sla_report)
    
    logging.info(f"🔄 Monitoring scheduled every {interval} seconds")
    logging.info(f"📊 SLA reports every {report_interval} minutes")
    
    # Run forever
    while True:
        schedule.run_pending()
        time.sleep(1)

# ---------- Main ----------

if __name__ == "__main__":
    try:
        logging.info("🚀 Starting Network Triage Monitor...")
        run_scheduled_monitoring()
    except KeyboardInterrupt:
        logging.info("👋 Shutting down Network Triage Monitor...")
    except Exception as e:
        logging.error(f"💥 Fatal error: {e}")
        raise