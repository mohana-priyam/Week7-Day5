
#!/usr/bin/env bash
set -Eeuo pipefail

AWS_REGION="us-east-1"

THRESHOLD="${1:-10}"

SNS_TOPIC_ARN="${SNS_TOPIC_ARN:-}"

if [[ -z "$SNS_TOPIC_ARN" ]]; then
    echo "ERROR: SNS_TOPIC_ARN is required."
    echo "Set it to an existing, email-confirmed SNS topic ARN."
    exit 1
fi

echo "Checking AWS identity..."

aws sts get-caller-identity

echo "Creating billing alarm..."

aws cloudwatch put-metric-alarm \
    --alarm-name "Day5-RAG-Billing-Alarm" \
    --alarm-description "Estimated AWS billing threshold alert" \
    --namespace "AWS/Billing" \
    --metric-name "EstimatedCharges" \
    --dimensions Name=Currency,Value=USD \
    --statistic Maximum \
    --period 21600 \
    --evaluation-periods 1 \
    --threshold "$THRESHOLD" \
    --comparison-operator GreaterThanOrEqualToThreshold \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --region "$AWS_REGION"

echo
echo "Billing alarm command completed."
echo "Threshold: USD $THRESHOLD"
echo "Region: $AWS_REGION"