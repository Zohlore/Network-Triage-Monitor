# Network Triage & SLA Monitor

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Network Monitor](https://img.shields.io/badge/Network-Monitoring-green)](https://github.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> Automated network latency monitoring with webhook alerting and SLA reporting

## 🚀 What This Does

- 📡 Continuously pings network devices (gateways, DNS, cloud apps)
- ⚡ Tracks latency against SLA thresholds
- 🚨 Sends automated alerts to Slack/Discord when failures occur
- 📊 Generates SLA compliance reports
- 📝 Maintains comprehensive incident logs

## 🛠️ Tech Stack

- **Python** 3.8+ – Core logic
- **ping3** – ICMP ping utility
- **requests** – Webhook integration
- **schedule** – Scheduled monitoring
- **pandas** – Data analysis
- **Slack/Discord Webhooks** – Alerting

## 📊 Architecture

┌─────────┐ ┌─────────────┐ ┌──────────────┐
│ Targets │────▶│ Monitor │────▶│ Webhook │
│ (CSV) │ │ Script │ │ Alerts │
└─────────┘ └─────────────┘ └──────────────┘
│
▼
┌─────────────┐
│ Logs & │
│ Reports │
└─────────────┘


## 🔧 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/network-triage-monitor.git
cd network-triage-monitor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Configure settings
cp .env.example .env
# Edit .env with your webhook URLs


Usage
# Run the monitor
python network_monitor.py

# Run in background (Linux/Mac)
nohup python network_monitor.py &

# Analyze historical data
python analyzer.py

Sample Alert
When a failure is detected, you'll receive:
🚨 Network Alert: Google
IP Address: 8.8.8.8
Status: TIMEOUT
Latency: N/A
Time: 2026-07-04 14:31:02

Features
   
   Continuous monitoring

   Configurable thresholds

   Multi-retry logic

   SLA reporting

   Webhook integration (Slack/Discord)

   Detailed logging
  
   Historical analysis
   
   
##License
MIT – Feel free to use for your own projects!