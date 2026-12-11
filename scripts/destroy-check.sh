#!/usr/bin/env bash
set -euo pipefail

REGION="${1:-ap-south-1}"
echo "Checking remaining CloudWatchdog-tagged AWS resources in $REGION..."

aws resourcegroupstaggingapi get-resources \
  --region "$REGION" \
  --tag-filters Key=Project,Values=CloudWatchdog \
  --query 'ResourceTagMappingList[].ResourceARN' \
  --output table
