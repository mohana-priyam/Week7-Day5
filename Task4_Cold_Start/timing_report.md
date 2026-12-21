Cold-Start Deployment Timing Report
Objective
Deploy the RAG application from a fresh EC2 server and verify that the public health endpoint works in under 10 minutes.

Timing Breakdown
Phase	Target	Actual
Server ready	2 min	Pending
Git update	30 sec	Pending
Images built and stack started	4 min	Pending
Health verification	1 min	Pending
Other setup	30 sec	Pending
Total	Under 10 min	Pending
Deployment Evidence
EC2 instance ID:

Instance type:

AWS region:

Git commit:

Docker version:

Deployment date:

Public URL:

Health response:

Timing report file:

Optimisation Activities
Use smaller base images.

Pin and pre-install Python dependencies.

Reuse Docker build cache when available.

Avoid unnecessary package installation.

Pre-bake dependencies into an AMI for repeat deployments, if permitted.

Result
Cold-start deployment time: Pending

Under 10 minutes: Pending

Notes
Do not enter estimated times as measured results. Record the actual deployment timings and retain terminal output and screenshots as evidence.