#!/usr/bin/env bash
# The rules table, request by request: one curl per row of tests/rules.tsv, with the row's Host
# header, against a running container; then the status, headers and body the row expects.
#
#   check-rules.sh BASE_URL RULES_FILE CONTENT_ROOT
#   check-rules.sh --coverage RULES_FILE NGINX_DIR
#
# BASE_URL is the container's port published on loopback (http://127.0.0.1:PORT, nothing else).
# CONTENT_ROOT is the tree the image was built from: `body=@PATH` compares the response with the
# file at that path, so a release is always checked against its own content.
#
# --coverage needs no container. It fails if a server_name of NGINX_DIR/*.conf has no row, if
# the default server has no `closed` row, if a row names a host nginx does not serve, or if a
# `location = PATH { return CODE URL; }` of NGINX_DIR/arveil/*.conf has no row with that status
# and Location.
#
# The row format is described at the head of tests/rules.tsv.
set -euo pipefail

die() { echo "RULES_FAIL $*" >&2; exit 2; }

# Each line of the table, comments and blank lines dropped, as one tab-separated record.
records() {
  local line
  while IFS= read -r line || [[ -n $line ]]; do
    line=${line%$'\r'}
    [[ -z ${line//[[:space:]]/} || $line == \#* ]] && continue
    printf '%s\n' "$line"
  done < "$1"
}

coverage() {
  local rules=$1 dir=$2 missing=0 name names path code target served
  [[ -f $rules && -d $dir ]] || die "usage: check-rules.sh --coverage RULES_FILE NGINX_DIR"
  names=$(sed -n 's/^[[:space:]]*server_name[[:space:]]\{1,\}\([^;]*\);.*/\1/p' "$dir"/*.conf | tr -s ' \t' '\n\n')
  [[ -n $names ]] || die "no server_name in $dir"
  served=" $(printf '%s\n' "$names" | grep -vx '_' | tr '\n' ' ') "
  while IFS= read -r name; do
    [[ -z $name || $name == _ ]] && continue
    if ! records "$rules" | awk -F'\t' -v h="$name" '$1 == h { found = 1 } END { exit !found }'; then
      echo "no row for server_name $name"; missing=1
    fi
  done <<< "$names"
  if ! records "$rules" | awk -F'\t' '$3 == "closed" { found = 1 } END { exit !found }'; then
    echo "no row for the default server (status closed)"; missing=1
  fi
  while IFS=$'\t' read -r name code; do
    if [[ $code != closed && $served != *" $name "* ]]; then
      echo "row for $name, which no server_name serves"; missing=1
    fi
  done < <(records "$rules" | awk -F'\t' '$1 != "group" { print $1 "\t" $3 }')
  while read -r path code target; do
    if ! records "$rules" | awk -F'\t' -v p="$path" -v c="$code" -v l="header:Location=$target" \
        '$2 == p && $3 == c { for (i = 4; i <= NF; i++) if ($i == l) found = 1 } END { exit !found }'; then
      echo "no row for $path ($code $target)"; missing=1
    fi
  done < <(sed -n 's/^[[:space:]]*location[[:space:]]*=[[:space:]]*\([^[:space:]]*\)[[:space:]]*{[[:space:]]*return[[:space:]]\{1,\}\([0-9]\{3\}\)[[:space:]]\{1,\}\([^;[:space:]]*\);.*/\1 \2 \3/p' "$dir"/arveil/*.conf)
  [[ $missing == 0 ]] || die "the rules table does not cover the configuration"
  echo "RULES_COVERAGE_OK"
}

if [[ ${1:-} == --coverage ]]; then
  [[ $# == 3 ]] || die "usage: check-rules.sh --coverage RULES_FILE NGINX_DIR"
  coverage "$2" "$3"
  exit 0
fi

[[ $# == 3 ]] || die "usage: check-rules.sh BASE_URL RULES_FILE CONTENT_ROOT"
base=$1 rules=$2 root=$3
[[ $base =~ ^http://127\.0\.0\.1:[0-9]+$ ]] || die "BASE_URL must be http://127.0.0.1:PORT"
[[ -f $rules && -d $root ]] || die "missing rules file or content root"

tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

group_names=()
group_checks=()

# Prints the checks one per line, each +GROUP replaced by that group's checks.
expand() {
  local check i found
  for check in "$@"; do
    if [[ $check == +* ]]; then
      found=
      i=0
      while (( i < ${#group_names[@]} )); do
        if [[ ${group_names[i]} == "${check#+}" ]]; then
          printf '%s\n' "${group_checks[i]}"
          found=y
        fi
        i=$((i + 1))
      done
      [[ -n $found ]] || die "unknown group $check"
    else
      printf '%s\n' "$check"
    fi
  done
}

# The value of the first NAME header of the last response, or status 1 if there is none.
header() {
  awk -F'\t' -v n="$1" 'BEGIN { n = tolower(n) } $1 == n { print substr($0, length($1) + 2); found = 1; exit }
    END { exit !found }' "$tmp/headers"
}

# Checks one response; prints one reason per failed check.
evaluate() {
  local check name op value actual
  while IFS= read -r check; do
    if [[ $check =~ ^header:([A-Za-z0-9-]+)([=~])(.*)$ ]]; then
      name=${BASH_REMATCH[1]} op=${BASH_REMATCH[2]} value=${BASH_REMATCH[3]}
      if ! actual=$(header "$name"); then
        echo "no $name header"
      elif [[ $op == = && $actual != "$value" ]]; then
        echo "$name is '$actual', expected '$value'"
      elif [[ $op == '~' && $actual != *"$value"* ]]; then
        echo "$name is '$actual', expected it to contain '$value'"
      fi
    elif [[ $check =~ ^noheader:([A-Za-z0-9-]+)$ ]]; then
      if actual=$(header "${BASH_REMATCH[1]}"); then echo "unexpected ${BASH_REMATCH[1]}: $actual"; fi
    elif [[ $check == body~* ]]; then
      grep -qF -- "${check#body~}" "$tmp/body" || echo "body does not contain '${check#body~}'"
    elif [[ $check == body=@* ]]; then
      value=${check#body=@}
      [[ $value != /* && $value != *..* && -f $root/$value ]] || die "body file $value is not in the content root"
      cmp -s -- "$root/$value" "$tmp/body" || echo "body differs from $value"
    else
      die "unknown check '$check'"
    fi
  done
}

rows=0 failed=0
while IFS=$'\t' read -r -a field; do
  if [[ ${field[0]} == group ]]; then
    [[ ${#field[@]} -ge 3 && ${field[1]} =~ ^[a-z0-9-]+$ ]] || die "malformed group line: ${field[*]}"
    group_names+=("${field[1]}")
    group_checks+=("$(expand "${field[@]:2}")")
    continue
  fi
  [[ ${#field[@]} -ge 3 ]] || die "malformed row: ${field[*]}"
  host=${field[0]} path=${field[1]} want=${field[2]}
  [[ $host =~ ^[a-z0-9.-]+$ && $path == /* && $want =~ ^([1-5][0-9][0-9]|closed)$ ]] || die "malformed row: ${field[*]}"
  checks=""
  if [[ ${#field[@]} -gt 3 ]]; then checks=$(expand "${field[@]:3}"); fi
  rows=$((rows + 1))

  : > "$tmp/headers.raw"; : > "$tmp/body"
  rc=0
  code=$(curl -sS -g --http1.1 --max-time 10 -H "Host: $host" -o "$tmp/body" -D "$tmp/headers.raw" \
    -w '%{http_code}' -- "$base$path" 2>"$tmp/error") || rc=$?
  # Header names lower-cased, values trimmed: "name<TAB>value", one per line.
  awk 'NR > 1 { sub(/\r$/, ""); i = index($0, ":"); if (i > 1) { v = substr($0, i + 1)
       sub(/^[ \t]+/, "", v); sub(/[ \t]+$/, "", v); print tolower(substr($0, 1, i - 1)) "\t" v } }' \
    "$tmp/headers.raw" > "$tmp/headers"

  reasons=""
  if [[ $want == closed ]]; then
    # 52: "Empty reply from server", the connection closed without a response.
    [[ $rc == 52 ]] || reasons="expected the connection closed without a response, got curl $rc and HTTP $code"
  elif [[ $rc != 0 ]]; then
    reasons="curl $rc: $(tr -d '\n' < "$tmp/error")"
  elif [[ $code != "$want" ]]; then
    reasons="HTTP $code, expected $want"
  fi
  if [[ -z $reasons && -n $checks ]]; then
    reasons=$(evaluate <<< "$checks")
  fi
  if [[ -z $reasons ]]; then
    printf 'ok    %-26s %-34s %s\n' "$host" "$path" "$want"
  else
    failed=$((failed + 1))
    printf 'FAIL  %-26s %-34s %s\n' "$host" "$path" "$want"
    printf '%s\n' "$reasons" | sed 's/^/        /'
  fi
done < <(records "$rules")

[[ $rows -gt 0 ]] || die "no rows in $rules"
[[ $failed == 0 ]] || die "$failed of $rows rows failed"
echo "RULES_OK $rows rows"
