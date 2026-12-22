# Probe network access from inside the Koji/Mock RPM build environment.
#
# The probes run in %%build and %%check, the phases Mock is expected to isolate
# (rpmbuild_networking=False). Every output line is prefixed with "NETTEST" so
# the Koji build.log can be filtered with: grep NETTEST build.log
#
# By default the build always succeeds and only reports. Build with
# "--with enforce_isolation" to make the build fail when any external endpoint
# is reachable (useful as a regression test once isolation is expected).
#
# Note: '%' must be written as '%%' anywhere in this file, including inside
# the embedded probe script, because rpm expands macros in all sections.

%bcond_with enforce_isolation

Name:           test-network-access
Version:        1.0
Release:        1%{?dist}
Summary:        Probe network access from inside the RPM build environment
License:        MIT
BuildArch:      noarch

BuildRequires:  bash
BuildRequires:  coreutils
BuildRequires:  curl
BuildRequires:  glibc-common
BuildRequires:  iproute

%description
Test-only package. During %%build and %%check it reports whether the build
environment can resolve and reach external hosts (microsoft.com by name and by
IP address, plus well-known public resolvers), along with diagnostics about
the isolation mode (nspawn or plain chroot), network namespace, interfaces,
routes, resolver configuration and proxy settings.

%prep
%setup -q -c -T

cat > probe.sh <<'EOF'
#!/bin/bash
# Usage: probe.sh <phase> <results-file> <enforce 0|1>
PHASE="${1:-unknown}"
OUT="${2:-/dev/null}"
ENFORCE="${3:-0}"

TARGET_HOST="microsoft.com"
# microsoft.com A records; used so the IP tests do not depend on DNS.
TARGET_IPS="20.70.246.20 20.76.201.171 20.112.250.133 20.231.239.246 20.236.44.162"
# Well-known public endpoints as a control (host:port).
PUBLIC_ENDPOINTS="1.1.1.1:443 8.8.8.8:53 [2606:4700:4700::1111]:443"
TIMEOUT=5
REACHABLE=0

: > "$OUT"

log() { echo "NETTEST[$PHASE]: $*" | tee -a "$OUT"; }
section() { log ""; log "===== $* ====="; }

# Run a command with a timeout and log its output and exit code.
run() {
    log "\$ $*"
    local output rc
    output=$(timeout "$TIMEOUT" "$@" 2>&1)
    rc=$?
    if [ -n "$output" ]; then
        while IFS= read -r line; do log "    $line"; done <<< "$output"
    fi
    log "    (rc=$rc)"
    return $rc
}

show_file() {
    if [ -r "$1" ]; then
        log "--- $1 ---"
        while IFS= read -r line; do log "    $line"; done < "$1"
    else
        log "--- $1: not present or not readable ---"
    fi
}

result() {
    local name="$1" rc="$2"
    if [ "$rc" -eq 0 ]; then
        log "RESULT $name: REACHABLE"
        REACHABLE=1
    else
        log "RESULT $name: BLOCKED (rc=$rc)"
    fi
}

tcp_probe() {
    local host="$1" port="$2"
    timeout "$TIMEOUT" bash -c "exec 3<>/dev/tcp/$host/$port" 2>&1
}

section "Environment"
run date -u
run uname -a
run id
run hostname
log "pwd=$(pwd)"
log "container=${container:-<unset>}"
show_file /run/systemd/container
show_file /run/host/container-manager
show_file /proc/1/comm
run cat /proc/1/cmdline
show_file /proc/self/cgroup
run grep -E '^(Cap|NoNewPrivs|Seccomp)' /proc/self/status

section "Network namespace"
run readlink /proc/self/ns/net
run readlink /proc/1/ns/net
run ls -1 /sys/class/net
show_file /proc/net/dev
show_file /proc/net/route
show_file /proc/net/if_inet6
if command -v ip >/dev/null 2>&1; then
    run ip -brief address
    run ip route
    run ip -6 route
else
    log "ip command not available"
fi

section "Resolver configuration"
show_file /etc/resolv.conf
show_file /etc/hosts
show_file /etc/nsswitch.conf

section "Proxy environment"
proxies=$(env | grep -i -E '^(http|https|ftp|no|all)_proxy=' || true)
if [ -n "$proxies" ]; then
    while IFS= read -r line; do log "    $line"; done <<< "$proxies"
else
    log "    no proxy variables set"
fi

section "DNS resolution by name"
run getent ahosts "$TARGET_HOST"
result "dns:$TARGET_HOST" $?

section "TCP connect by name"
log "\$ tcp connect $TARGET_HOST:443"
out=$(tcp_probe "$TARGET_HOST" 443); rc=$?
[ -n "$out" ] && log "    $out"
result "tcp-name:$TARGET_HOST:443" $rc

section "TCP connect by IP address (no DNS needed)"
any_ip=1
for ip in $TARGET_IPS; do
    log "\$ tcp connect $ip:443"
    out=$(tcp_probe "$ip" 443); rc=$?
    [ -n "$out" ] && log "    $out"
    result "tcp-ip:$ip:443" $rc
    [ "$rc" -eq 0 ] && any_ip=0
done

section "TCP connect to public control endpoints"
for endpoint in $PUBLIC_ENDPOINTS; do
    host="${endpoint%%:*}"
    port="${endpoint##*:}"
    case "$endpoint" in
        \[*) host="${endpoint#[}"; host="${host%%]*}" ;;
    esac
    log "\$ tcp connect $host:$port"
    out=$(tcp_probe "$host" "$port"); rc=$?
    [ -n "$out" ] && log "    $out"
    result "tcp-public:$endpoint" $rc
done

section "HTTPS requests"
if command -v curl >/dev/null 2>&1; then
    run curl -sS -o /dev/null --max-time "$TIMEOUT" \
        -w 'http_code=%%{http_code} remote_ip=%%{remote_ip}\n' \
        "https://$TARGET_HOST/"
    result "https-name:$TARGET_HOST" $?

    first_ip="${TARGET_IPS%%%% *}"
    # Valid TLS to the real host name while bypassing DNS.
    run curl -sS -o /dev/null --max-time "$TIMEOUT" \
        --resolve "$TARGET_HOST:443:$first_ip" \
        -w 'http_code=%%{http_code} remote_ip=%%{remote_ip}\n' \
        "https://$TARGET_HOST/"
    result "https-ip:$first_ip" $?

    run curl -sS -o /dev/null --max-time "$TIMEOUT" \
        -w 'http_code=%%{http_code} remote_ip=%%{remote_ip}\n' \
        "http://$first_ip/"
    result "http-ip:$first_ip" $?
else
    log "curl not available; skipping HTTPS requests"
fi

section "Summary"
if [ "$REACHABLE" -eq 1 ]; then
    log "SUMMARY: build environment HAS external network access"
else
    log "SUMMARY: build environment has NO external network access (isolated)"
fi
[ "$any_ip" -eq 0 ] && log "NOTE: at least one external IP was reachable without DNS"

if [ "$ENFORCE" = "1" ] && [ "$REACHABLE" -eq 1 ]; then
    log "FAIL: enforce_isolation is set and external access succeeded"
    exit 1
fi
exit 0
EOF
chmod 0755 probe.sh

%build
./probe.sh build "$PWD/results-build.txt" %{?with_enforce_isolation:1}%{!?with_enforce_isolation:0}

%install
install -Dm0644 results-build.txt %{buildroot}%{_datadir}/%{name}/results-build.txt
install -Dm0755 probe.sh %{buildroot}%{_datadir}/%{name}/probe.sh

%check
./probe.sh check "$PWD/results-check.txt" %{?with_enforce_isolation:1}%{!?with_enforce_isolation:0}

%files
%{_datadir}/%{name}/

%changelog
* Tue Dec 22 2026 Koji Infra <koji-infra@example.com> - 1.0-1
- Initial test package to probe network access during RPM builds
