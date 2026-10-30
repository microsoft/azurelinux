ARG BASE_IMAGE
ARG AZL_ARCH
FROM ${BASE_IMAGE}
ARG AZL_ARCH

COPY comps/tests/container/requirements.txt /opt/azl-rmdepcheck-requirements.txt

RUN dnf5 install --assumeyes --nogpgcheck --setopt=install_weak_deps=False \
    --repofrompath=azl-sdk,https://packages.microsoft.com/azurelinux/4.0/beta/sdk/${AZL_ARCH} \
    clamav-data createrepo_c curl python3-pip python3-pytest zstd \
    rpmlint rpminspect rpminspect-data-azurelinux rpmdeplint \
    && dnf5 clean all \
    && python3 -m venv /opt/azl-rmdepcheck \
    && /opt/azl-rmdepcheck/bin/python -m pip install --no-cache-dir --only-binary=:all: \
        --require-hashes --requirement /opt/azl-rmdepcheck-requirements.txt \
    && ln -s /opt/azl-rmdepcheck/bin/rmdepcheck /usr/local/bin/rmdepcheck \
    && /opt/azl-rmdepcheck/bin/rmdepcheck --help > /dev/null

COPY comps/tests /opt/azl-component-tests
COPY pyproject.toml /opt/azl-component-tests/pyproject.toml
WORKDIR /opt/azl-component-tests
ENTRYPOINT ["python3", "-m", "pytest", "-p", "azl_component_tests.pytest_plugin"]
