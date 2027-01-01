#!/usr/bin/bash
set -euo pipefail

# Check the actual RPM headers and payload paths. Both files say noarch,
# but each requires the system Python of the Fedora release it was built on.
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
output="${ARSS_RPM_OUTPUT:-${project}/dist/rpm}"
args=()
if [[ -n "${ARSS_RPM_RELEASE:-}" ]]; then
    [[ "$ARSS_RPM_RELEASE" =~ ^[1-9][0-9]*$ ]] || {
        echo "ARSS_RPM_RELEASE must be a positive integer." >&2
        exit 2
    }
    args=(--define "arss_release $ARSS_RPM_RELEASE")
fi
build="$(rpmspec -q --srpm --define 'dist %{nil}' "${args[@]}" \
    --qf '%{NAME}-%{VERSION}-%{RELEASE}' "$project/packaging/arss.spec")"

check_fedora() {
    local fedora="$1" python="$2"
    local expected="$build.fc$fedora.noarch"
    local file="$output/$expected.rpm"
    if [[ ! -f "$file" ]]; then
        echo "Missing Fedora $fedora build: $file" >&2
        exit 1
    fi
    if [[ "$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}' "$file")" != "$expected" ]] ||
       ! rpm -qpR "$file" | grep -Fx "python(abi) = $python" >/dev/null ||
       ! rpm -qpl "$file" | grep -Fx "/usr/lib/python$python/site-packages/arss/__init__.py" >/dev/null; then
        echo "Expected Fedora $fedora and Python $python in $file" >&2
        exit 1
    fi
    sha256sum -- "$file"
}

check_fedora 44 3.14
check_fedora 45 3.15
