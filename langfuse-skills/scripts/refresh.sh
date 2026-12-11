#!/usr/bin/env bash
# Refresh the copies on disk of skills kept in Langfuse, and list what each now is.
#
#   refresh.sh [--directory <dir>] [--label <label>] [name ...]
#
# With names, it installs those skills and records them in <dir>/.langfuse-skills. With no name, it
# refreshes the skills recorded there, and no other: a folder is never replaced only because a skill
# of the Langfuse project has its name. A folder that is a symbolic link belongs to another source
# and is never replaced.
#
# For each skill it runs the plain command
#   langfuse [--env <file>] skills install <name> --label <label> --directory <dir> --force --no-lockfile
# and prints its name, its version, its file and its description. A skill it could not fetch is
# listed with the reason, and its copy on disk stays as it was. Exit status: 0 when every skill was
# refreshed, 1 when one was not.
#
# Settings, all optional:
#   LANGFUSE_SKILLS_ENV    a file of Langfuse settings, passed as --env. Default:
#                          ${XDG_CONFIG_HOME:-~/.config}/langfuse-skills/env when it exists;
#                          otherwise the langfuse command reads its own environment variables.
#   LANGFUSE_SKILLS_DIR    the directory (default ~/.claude/skills); --directory wins.
#   LANGFUSE_SKILLS_LABEL  the label (default latest); --label wins.
set -uo pipefail

die() {
  printf 'refresh.sh: %s\n' "$1" >&2
  exit "${2:-2}"
}

dir=${LANGFUSE_SKILLS_DIR:-$HOME/.claude/skills}
label=${LANGFUSE_SKILLS_LABEL:-latest}
names=()
while (($#)); do
  case $1 in
    --directory | --label)
      (($# >= 2)) || die "$1 needs a value"
      if [[ $1 == --directory ]]; then dir=$2; else label=$2; fi
      shift 2
      ;;
    -h | --help)
      awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"
      exit 0
      ;;
    -*) die "unknown option $1" ;;
    *)
      [[ $1 =~ ^[a-z0-9][a-z0-9._-]*$ ]] || die "not a skill name: $1"
      names+=("$1")
      shift
      ;;
  esac
done

command -v langfuse >/dev/null || die "the langfuse command is not on PATH" 3
command -v jq >/dev/null || die "the jq command is not on PATH" 3
[[ -d $dir ]] || die "no directory $dir" 6

env_file=${LANGFUSE_SKILLS_ENV-}
default_env=${XDG_CONFIG_HOME:-$HOME/.config}/langfuse-skills/env
[[ -n $env_file || ! -r $default_env ]] || env_file=$default_env
lf=(langfuse)
[[ -z $env_file ]] || lf+=(--env "$env_file")

record=$dir/.langfuse-skills
named=${#names[@]}
if ((named == 0)); then
  if [[ -r $record ]]; then
    while IFS= read -r name; do
      [[ $name =~ ^[a-z0-9][a-z0-9._-]*$ && -d $dir/$name ]] && names+=("$name")
    done <"$record"
  fi
  if ((${#names[@]} == 0)); then
    echo "No skill in $dir is recorded as installed from Langfuse: name the skills to refresh."
    exit 0
  fi
fi

failed=0
for name in "${names[@]}"; do
  file=$dir/$name/SKILL.md
  if [[ -L $dir/$name ]]; then
    printf '%s  NOT REFRESHED\n  why:  %s is a link to another source\n' "$name" "$dir/$name"
    failed=1
    continue
  fi
  if out=$("${lf[@]}" skills install "$name" --label "$label" --directory "$dir" --force \
    --no-lockfile --json 2>&1); then
    version=$(jq -r '.version // "unknown"' <<<"$out" 2>/dev/null) || version=unknown
    if ((named > 0)) && ! grep -qxF -- "$name" "$record" 2>/dev/null; then
      echo "$name" >>"$record"
    fi
    printf '%s  version %s (%s)\n' "$name" "$version" "$label"
  else
    failed=1
    printf '%s  NOT REFRESHED\n  why:  %s\n' "$name" "${out##*$'\n'}"
    [[ -r $file ]] || continue
    echo "  The file below is the copy fetched earlier."
  fi
  printf '  file: %s\n' "$file"
  what=$(awk '/^description:/ { sub(/^description: */, ""); print; exit }' "$file" 2>/dev/null)
  [[ -z $what ]] || printf '  what: %s\n' "$what"
done
exit "$failed"
