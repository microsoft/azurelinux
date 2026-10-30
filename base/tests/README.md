# Shared Validation Harness

Image and component tests share `base/pyproject.toml`, `base/uv.lock`, and the
local `base/.venv`. Test cases and fixtures remain in their original suite
directories. Run these commands from `base/`:

```bash
uv sync --locked
uv run pytest comps/tests/cases -m rpm_artifact \
	--container-image localhost/microsoft/azurelinux/base/core:4.0 \
	--rpm-path /path/to/package.rpm
uv run pytest images/tests/cases/static --image-ref localhost/my-image:latest
uv run pytest images/tests/cases/runtime --image-ref localhost/my-image:latest
uv run pytest tests
```

From the repository root, prefix pytest with `uv run --project base` and
test paths with `base/`, for example:

```bash
uv run --project base pytest base/tests
uv run --project base pytest base/comps/tests/cases -m rpm_artifact \
	--container-image localhost/microsoft/azurelinux/base/core:4.0 \
	--rpm-path /path/to/package.rpm
```

Existing `uv run` commands from `images/tests/` or `comps/tests/` also discover
the parent project. Old per-suite `.venv` directories are no longer used by
these commands.

The two pytest plugins have distinct package names: `azl_image_tests` and
`azl_component_tests`. Both register their options, but image prerequisites
are checked only when image inputs are provided. Selecting image tests without
an image input fails explicitly. Selecting only component tests requires no
image arguments. Always select the desired suite by path or marker.

Component `--container-image` runs remain separate invocations: only component
test paths are accepted, and the runner builds from the `base/` context using
`comps/tests/container/Dockerfile`. The container uses system pytest and the
component plugin; it does not need the image suite's Python dependencies.
The base image must provide RPM and DNF5, and the configured repositories must
provide the validation tools and Azure Linux policy packages installed by the
Dockerfile. Until those packages are published, use a local AZL validation
image that already contains them. RPM checks use Podman, not a Mock chroot.

Image test definitions point `azldev` at this shared project. Existing
`azldev` still manages one virtual environment per named suite and installs
with pip; it does not share the local uv environment or consume the uv lock.
Any component pytest definition using `install = "pyproject"` should likewise
use `base/` as its working directory and `comps/tests/cases/` as its test path,
relative to the definition file as appropriate. Sharing azldev-managed venvs
requires a separate tools change.
