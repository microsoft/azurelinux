ARG BASE_IMAGE
FROM ${BASE_IMAGE}

ARG AZL_TEST_REPO_REVISION
RUN if [ -n "${AZL_TEST_REPO_REVISION}" ]; then \
        test ! -e /etc/yum.repos.d/azl-test.repo && \
        printf '%s\n' '[azl-test]' 'name=Azure Linux test packages' \
            'baseurl=file:///run/azl-test-repo' 'enabled=1' 'gpgcheck=0' 'priority=1' \
            > /etc/yum.repos.d/azl-test.repo; \
    fi && \
    dnf install -y openssl crypto-policies-scripts python3 python3-scapy && \
    dnf clean all && \
    if [ -n "${AZL_TEST_REPO_REVISION}" ]; then rm /etc/yum.repos.d/azl-test.repo; fi

COPY tls_probe.py /opt/azl-tls-tests/tls_probe.py
