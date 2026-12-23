f() {
  # View only: a partial clone must not fetch objects to answer a lookup.
  export GIT_NO_LAZY_FETCH=1
  locals=$(git for-each-ref --format='%(refname)' refs/heads/)
  remotes=$(git for-each-ref --format='%(refname)' refs/remotes/origin/ | LC_ALL=C grep -vx 'refs/remotes/origin/HEAD')
  args=""
  quote() {
    args="$args '$(printf '%s' "$1" | LC_ALL=C sed "s/'/'\\\\''/g")'"
  }
  # pick <^ or empty> <revision> <glob> <refs the glob may match>
  pick() {
    if git rev-parse --quiet --verify "$2^{commit}" >/dev/null 2>&1; then
      quote "$1$2"
      return 0
    fi
    found=1
    for ref in $4; do
      name=${ref#refs/heads/}
      name=${name#refs/remotes/}
      case "$name" in
        $3) quote "$1$ref"; found=0 ;;
      esac
    done
    return $found
  }
  for arg in "$@"; do
    not=""
    b=$arg
    case "$b" in
      '^'*) not='^'; b=${b#?} ;;
    esac
    matched=1
    case "$b" in
      origin/*) pick "$not" "$b" "$b" "$locals $remotes" && matched=0 ;;
      HEAD|HEAD[~^:@]*) pick "$not" "$b" "$b" "$locals" && matched=0 ;;
      *)
        pick "$not" "refs/remotes/origin/$b" "origin/$b" "$remotes" && matched=0
        pick "$not" "$b" "$b" "$locals" && matched=0
        ;;
    esac
    if [ "$matched" -ne 0 ]; then
      echo "git lolf: no branch/ref matches: $arg" >&2
      return 1
    fi
  done
  eval "git log --graph --decorate --pretty=oneline --abbrev-commit $args --"
}
f "$@"
