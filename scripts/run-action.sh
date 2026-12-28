#!/usr/bin/env bash
# Turns the inputs of action.yml into a fhir-sense command.
set -euo pipefail

options=(--sarif "$SARIF" --fail-on "$FAIL_ON" --audit-log "${RUNNER_TEMP:-.}/fhir-sense-audit.jsonl")
if [[ -n "$AS_OF" ]]; then
  options+=(--as-of "$AS_OF")
fi
while IFS= read -r rule; do
  if [[ -n "$rule" ]]; then options+=(--skip-rule "$rule"); fi
done <<< "$SKIP_RULES"

targets=()
while IFS= read -r path; do
  if [[ -n "$path" ]]; then targets+=("$path"); fi
done <<< "$PATHS"

status=0
report=$(uv run --quiet --project "$GITHUB_ACTION_PATH" --locked --no-dev \
  fhir-sense check "${options[@]}" -- "${targets[@]}") || status=$?
echo "$report"
printf '```\n%s\n```\n' "$report" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
exit "$status"
