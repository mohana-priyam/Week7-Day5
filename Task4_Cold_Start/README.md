Task4 – Cold-Start Deployment
Objective
Automate RAG application deployment and measure cold-start time from a fresh EC2 server.

Files
deploy.sh – Main deployment automation.

scripts/setup_server.sh – Ubuntu and Docker setup.

scripts/setup_billing_alarm.sh – CloudWatch billing alarm.

scripts/record_timing.sh – Manual timing recorder.

.github/workflows/deploy.yml – GitHub Actions deployment.

timing_report.md – Timing evidence.

outputs/ – Deployment logs and timing reports.

Deployment
Run on a fresh Ubuntu EC2 instance after cloning the repository:

bash Day5/Task4_Cold_Start/scripts/setup_server.sh
Reconnect to SSH, then run:

cd YOUR_REPOSITORY
bash Day5/Task4_Cold_Start/deploy.sh
Validation
Confirm the public /health endpoint returns HTTP 200.

Submission
Submit deployment script, timing breakdown, CloudWatch evidence, billing alarm evidence and demo screenshots.