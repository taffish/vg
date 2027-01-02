# vg

vg builds and indexes genome variation graphs and maps sequencing reads to them.

vg is developed by the [vg project](https://github.com/vgteam/vg). [TAFFISH](https://taffish.com) maintains this package and its container images.

> If you find TAFFISH useful in your research, please [cite our paper](https://doi.org/10.1093/bioinformatics/btag825).

**TAFFISH Tool** · `vg` · `1.79.0-r1`

📖 **Documentation** — Find installation instructions and package help on [TAFFISH Hub](https://taffish.github.io/en/apps/vg/1.79.0-r1/).\
📦 **Container images** — Available on [Docker Hub](https://hub.docker.com/r/taffish/vg) and [GHCR](https://github.com/taffish/vg/pkgs/container/vg).

**[Installation](#installation) · [Data and Databases](#data-and-databases) · [Quick Start](#quick-start) · [Usage](#usage) · [Web Interface](#web-interface) · [Inputs and Outputs](#inputs-and-outputs) · [Citation](#license-and-citation)**

## What's Included

vg 1.79.0 includes the following entry points for working with variation graphs. Select one by name after the launcher.

- **Command line** — `vg` is the default. Choose operations as subcommands. This release removes the old `viz` subcommand.
- **Browser viewer** — `vg-tubemap` starts Sequence Tube Map with SVG export. Keep the service private because it has no login or TLS. Remote URL downloads are off by default.
- **Graph data** — `vg-resources` manages separate GFA downloads. The HPRC 1.0 catalog supplies raw graphs. Ready-made vg indexes are separate.
- **Commands and files** — `vg help` lists subcommands. `samtools`, `bgzip` and `tabix` are separate executables.
- **Benchmark scripts** — Scripts under `/vg/scripts` may require R, Julia or site-specific software that is absent from this image.

## Installation

New to TAFFISH? [Install TAFFISH](https://github.com/taffish/taffish-docs/blob/main/en/quick-start.en.md#install-taffish) and prepare a supported container backend first.

Container platforms: `linux/amd64`, `linux/arm64`.

```sh
taf update
taf install vg 1.79.0-r1
```

## Data and Databases

<details>
<summary>Resources, Databases and Shared Installation</summary>

VG has no mandatory pretrained model. Project graphs/reads/variants are explicit
inputs; large public pangenome graphs are reusable selectable resources.
The fixed catalog covers two portable **raw GFA.gz HPRC v1.0 minigraph-cactus**
members (GRCh38 or CHM13), approximately 11.95/12.13 GB. It deliberately does
not silently install old binary indexes, the whole family, or a newer scientific
reference chosen for the user. Catalog hashes come from upstream indexes at
`c9a487dc5745a7d26b64f8252fff4df4b45515db`. HPRC has newer releases;
these identities are reproducible legacy source graphs, not a "latest" alias.
Use a separately chosen, verified local-* compressed GFA import for another
reference; build compatible VG indexes in writable project storage.

```sh
taf-vg vg-resources list
base="$HOME/.local/share/taffish/resources/vg"
mkdir -p "$base"
TAFFISH_VG_RESOURCE_INSTALL_ROOT="$base" taf-vg vg-resources install \
  --resource hprc-v1.0-mc-grch38-gfa --resource-root /resource-install --dry-run
# Review the dry-run, then replace --dry-run with --allow-network to download.
export TAFFISH_VG_RESOURCE_ID=hprc-v1.0-mc-grch38-gfa
taf-vg vg-resources verify /vg-resource
taf-vg sh -c "'gzip -dc /vg-resource/graph.gfa.gz | vg convert -g -x -'" > graph.xg
```

The same commands use Docker, Podman or Apptainer via TAFFISH_CONTAINER_BACKEND.
An administrator can instead create /usr/local/share/taffish/resources/vg
(or /opt/taffish/resources/vg) and run the installer once with that install
root. No ordinary user needs root or a duplicate download afterward. This is an
administrator-once installation with read-only ordinary-user reuse; analysis
and verify are offline. Installation needs --source or explicit --allow-network;
without either it fails before creating a lock, cache or stage.
Do not change shared caches/permissions merely to run analysis.

Each member contains graph.gfa.gz, resource.json, SHA256SUMS and READY. The helper
requires explicit selection, rejects corrupt/extra/symlink members, checks
size/SHA and gzip/GFA type, keeps resumable .downloads partials, takes a kernel flock,
stages privately and promotes with Linux no-replace rename. Existing identical members are
verified without writes; conflicting content is never overwritten. The persistent .vg-resources.lock file is not a stale lock: the kernel releases
ownership when the process exits. Legacy per-member .ID.lock directories require
owner inspection before manual recovery; they are not silently deleted.
INT/TERM/HUP stop the owned download child and remove only the owned staging
identity, never an old staging directory or newly promoted member. Parent
replacement fails safely without traversing its replacement; inspect the error
and preserve the original directory for recovery. Interrupted partials are retained;
empty and nonempty partials are resumed on explicit retry. A completed but wrong
partial fails checksum verification and is retained for diagnosis. Quarantine
only that verified-bad partial before retrying; never delete installed members. Allow about twice the payload
size plus headroom during install. Direct Index smoke uses only unique /tmp;
a top-level /resource-install is writable only when an actual bind is supplied.

Installed member directories/files are 0755/0644. Administrators must also make
their parent directories traversable/readable, while preserving their own site
security policy. Analysis mounts are read-only and never chmod/chown resources.
The installer does not infer scientific suitability or validate complete
production graphs; the full HPRC payloads are not downloaded as packaging tests.

Discovery (only after an explicit ID) checks:
1. ${TAFFISH_USER_HOME:-$HOME/.local/share/taffish}/resources/vg/ID
2. /usr/local/share/taffish/resources/vg/ID
3. /opt/taffish/resources/vg/ID

TAFFISH_VG_RESOURCE_PATH selects a specific member and takes precedence;
if RESOURCE_ID is also set, the identities must match (unset it when selecting a
different path). An explicitly empty override is invalid, not a fallback.
TAFFISH_VG_RESOURCE_AUTO_MOUNT=0 disables analysis auto-mount. Install-root mode
is separate and higher priority. Selected members undergo full checksum/inventory
checks, including fixed-catalog SHA binding; large graphs incur hashing time.
Automatic validation uses host Python 3 and the exact same validator/catalog as
the in-image helper. Without host Python, disable automatic discovery, perform
in-image verify, then use the manual read-only bind below. Physical paths may
contain spaces; colon/comma are refused as backend bind delimiters.
An explicit root symlink may resolve to a physical directory; member symlinks
and corrupt inventories are refused. Missing/corrupt selected resources fail
closed instead of falling through to an unverified dataset.

For manual fallback, disable auto-mount and export one matching variable:

```sh
export TAFFISH_VG_RESOURCE_AUTO_MOUNT=0
export TAFFISH_DOCKER_RUN_ARGS='-v /physical/member:/vg-resource:ro'
# Podman: TAFFISH_PODMAN_RUN_ARGS='-v /physical/member:/vg-resource:ro'
# Apptainer: TAFFISH_APPTAINER_RUN_ARGS='--bind /physical/member:/vg-resource:ro'
taf-vg vg-resources verify /vg-resource
```

For another authorized compressed GFA:
`vg-resources install --resource local-NAME --resource-root /resource-install
--source FILE.gfa.gz --sha256 SHA256 --assembly ID --license-note TEXT`
through the same wrapper/install-root binding. Use a new immutable ID for changed
data. Project-specific binary indexes remain explicitly version-bound user inputs.

</details>

## Quick Start

Use an existing XG graph index named `graph.xg`.

```sh
taf-vg-v1.79.0-r1 vg stats -z graph.xg
```

Read the path names printed in the terminal.

## Usage

### Usage and Command Mode

```sh
taf-vg vg help
taf-vg vg version
taf-vg vg construct -r reference.fa -v variants.vcf.gz > graph.vg
taf-vg vg convert -g -x graph.gfa > graph.xg
taf-vg vg stats -z graph.xg
taf-vg vg paths -x graph.xg -L
taf-vg vg unitigs -k 31 -g unitigs.gaf graph.gbz > unitigs.fa
taf-vg samtools --version
```

Use the explicit executable form `taf-vg vg SUBCOMMAND ...`: a bare
`taf-vg SUBCOMMAND` can be interpreted as another container executable.
Wrapper `--help`, `--version` and `--compile` are TAFFISH-level operations.
Use matching coordinate systems and graph/index identities. Write derived
indexes, alignments, calls and visualizations to a writable project directory.

TAFFISH command mode reparses arguments. Preserve literal inner quotes for a
space-containing value or a `sh -c` program, for example
`taf-vg vg paths -x "'output graph.xg'" -L` and
`taf-vg sh -c "'gzip -dc /vg-resource/graph.gfa.gz | vg convert -g -x -'"`.
For these examples, paths must not themselves contain a single quote.

### TAFFISH help

```sh
taf-vg-v1.79.0-r1 --help
```

See [this release on TAFFISH Hub](https://taffish.github.io/en/apps/vg/1.79.0-r1/) for the original help and, where available, structured guides, parameters and command previews.

## Web Interface

### Browser GUI and Backend Usage

```sh
TAFFISH_CONTAINER_BACKEND=docker TAFFISH_VG_GUI=1 taf-vg vg-tubemap
TAFFISH_CONTAINER_BACKEND=podman TAFFISH_VG_GUI=1 taf-vg vg-tubemap
TAFFISH_CONTAINER_BACKEND=apptainer TAFFISH_VG_GUI=1 taf-vg vg-tubemap
```

Open http://127.0.0.1:3000 after the separate ready message. The default is an
artificial 12-base graph; startup never downloads human data. Add
`--data-dir "'$PWD/graphs'"` for your trusted physical graph/index directory.
Uploads are capped at the upstream 5 MB limit; large data should be mounted.
The built-in upstream example files are retained, but remote/real-data demos
are not automatically selected. A raw GFA resource must be converted/indexed
into your working directory before use by the GUI.

| Capability | Docker | Podman | Apptainer |
| --- | --- | --- | --- |
| Native platforms declared | Linux amd64/arm64 | Linux amd64/arm64 | Native Linux only |
| GUI activation | `TAFFISH_VG_GUI=1` | Same | Same |
| GUI transport | host 127.0.0.1:PORT -> container 3000 | Same | direct host 127.0.0.1:PORT |
| Output ownership | caller UID:GID | keep-id and caller UID:GID | caller UID:GID |
| Shared resource analysis | automatic read-only volume | automatic read-only volume | automatic read-only bind |
| Persistent resource installation | actual writable bind | actual writable bind | actual writable bind |
| GPU/X11/noVNC | N/A: CPU browser service | Same | Same |

Set `TAFFISH_VG_GUI_PORT=8300` together with GUI=1 for an alternate **host**
port. For Docker/Podman do not additionally change helper `--port`; its
container port remains 3000. The app-specific mapping and UID flags are encoded
in src/main.taf, not delegated to global per-user run-argument configuration.
Apptainer on macOS is unavailable; use a native Linux host, such as via SSH.

For a remote host: `ssh -N -L 3000:127.0.0.1:3000 USER@HOST`.
No authentication or TLS is supplied; never expose it publicly or use untrusted
clients/graph directories. Default host mapping/bind is loopback. The helper
prints starting, URL, SSH, Ctrl-C and its private log before launching Node;
ready requires upstream HTTP/WebSocket/watch initialization plus live HTTP/API.
A component exit is an error with a log tail. Ctrl-C returns 130; TERM returns
143 through the attached runtime-client path (Apptainer: the foreground process
group). If the output pipe is closed, Docker/Podman may instead return their own
broken-pipe error (observed 1/126); the independently observed helper still
returns 143 on TERM and cleans its session. Keep the foreground terminal open
for normal use. Terminal hangup is handled for cleanup; standalone HUP returns 129.
It cleans its owned process group and unique scratch directory with bounded waits.
Closed output pipes do not bypass cleanup. If process termination or directory
identity/removal cannot be confirmed, it fails and preserves the session for
diagnosis; it never reports successful removal in that case. Parent-directory
replacement and symlink traversal are refused. This is foreground use,
not a promise that killing only an outer launcher PID acts as a service manager.

Uploads, request chunks and URL cache live in a mode-0700 temporary session,
never /opt or the shared dataset. They disappear on stop. Downloads selected in
the browser are saved by the browser on the client. Symlinks inside --data-dir
are refused because upstream path authorization is lexical. Remote URL fetch is
disabled unless `--allow-remote` is explicitly requested for trusted URLs;
that opt-in is not an SSRF-safe public service or a guarantee of remote datasets.

## Inputs and Outputs

Keep indexes from the same graph together. Command-line outputs include graph files, indexes, path lists, FASTA and GAF. Files uploaded to the browser and temporary results disappear when the session stops.

## Technical Details

Release: [v1.79.0-r1](https://github.com/taffish/vg/tree/v1.79.0-r1) · [Package manifest](https://github.com/taffish/vg/blob/969e8efbfd678e2a64d4816fef0fe2b5d3d639b5/taffish.toml) · Image: `ghcr.io/taffish/vg:1.79.0-r1`

<details>
<summary>Package overview</summary>

`vg` packages **VG 1.79.0-r1** for TAFFISH, with the official optional
Sequence Tube Map browser service at a fixed, separately identified commit.

- Command: `taf-vg`; kind: `tool`.
- Packaging license: Apache-2.0. VG and Tube Map: MIT; dependencies retain their licenses.
- Upstream: [VG v1.79.0](https://github.com/vgteam/vg/releases/tag/v1.79.0).
- Install from TAFFISH Hub: `taf install vg 1.79.0-r1`.
- This version is listed in the TAFFISH Hub index.

</details>

<details>
<summary>What This App Packages</summary>

The unmodified official VG multiarch runtime is pinned to OCI index
`sha256:fb01faf2c4da8fa1c6a1098ee3223513057975df4dec8a00fad429003695f210`.
The VG tag resolves to `df30c430b40796af84176eed400fac4f481973e7`;
runtime reports `vg version v1.79.0 "Rooter"`. This is a stable release, not a prerelease.

[Sequence Tube Map](https://github.com/vgteam/sequenceTubeMap) is the official
optional companion, fixed at `33b7a7e5df9f8052974ef8e6c689a031dac6e2c9`.
Its package.json version is 0.1.0, not VG's version. Its source, npm lock,
upstream WASI patch, license and original configuration are retained.
The production browser bundle uses that lock; npm update is not used.
TAFFISH changes only deployment configuration/default demo and adds lifecycle,
private scratch and explicit remote-download control around upstream `start()`.
It does not change graph algorithms or scientific defaults.

</details>

<details>
<summary>Scope</summary>

Supported interfaces include VG construction, conversion, indexing, mapping,
genotyping/calling and visualization; explicit packaged helper commands remain
available through automatic command mode. Standard projects may use FASTA,
VCF, GFA/GFAz, PackedGraph, XG, GBZ, GBWT, GAM/GAF and related indexes.

The companion is a Node.js browser service, not a desktop/noVNC session.
It provides local graph/track selection, region navigation, small uploads,
display settings and SVG download. No GPU, X11, display manager or noVNC is needed.
This is a private single-user research viewer, not a public authenticated portal.
Developer benchmark scripts under /vg/scripts are retained, but their optional
R/Julia/site-specific benchmarking environments are not installed or validated.

</details>

<details>
<summary>Container Contents and Dependency Closure</summary>

- `vg`: original upstream static binary; `samtools 1.22.1`, `bgzip`, `tabix`
  and the official image's scripts/runtime packages are preserved.
- `vg-tubemap`: explicit GUI helper; Node 22, fixed frontend assets and the
  production server dependency closure. Browser build tools/npm caches stay
  in build stages, not the final runtime.
- `vg-resources`: Python/stdlib and curl based fixed-member downloader/importer.
- GUI API calls resolve VG, Python 3, chunkix.py, tabix and cat from the image;
  WASM/JS/CSS/fonts and SVG export code are bundled locally.
- Original notices and their inventories live under /opt/vg/share/licenses
  and /opt/vg/tubemap/licenses. Full VG release source (including submodules)
  and the Tube Map source archive are retained under /opt/vg/share/sources.
  Their compressed payload is intentional source/provenance
  material, not disposable download cache.
- Image size measurements and runtime provider checks are recorded in release.md.
  Official-base layers are retained; deleting files in a later layer would not
  reduce those earlier layers and is not claimed as slimming.

</details>

<details>
<summary>Testing and Publication Boundary</summary>

The 1.79.0-r1 candidate passed native root-context builds and final-image
validation: ARM64 Docker/Podman and xjp amd64 Docker/Podman/Apptainer.
The 312 exact checks, 160 real-wrapper checks, resource failure/recovery tests,
GUI lifecycle tests, ordinary-user permissions and browser SVG export passed.
Only receipts tied to the final image identities in release.md count toward
acceptance; results from an earlier candidate are not substituted.
Only synthetic engineering fixtures are used; tests do not validate scientific
accuracy, clinical use, complete HPRC datasets or production performance.
The existing canonical Action matches a fresh taf new --tool --docker template
byte-for-byte and is unchanged in this update. It builds from
app root on native amd64/arm64 runners. Full rendering is runtime-only.
The release is published and indexed. The checks above document local validation.

For a source checkout, build and run the generated wrapper:

```sh
taf build
TAFFISH_CONTAINER_BACKEND=docker TAFFISH_VG_GUI=1 TAFFISH_VG_GUI_PORT=8300 \
  ./target/taf-vg-v1.79.0-r1 vg-tubemap
```

Use `podman` or `apptainer` in the same backend selector on native Linux.
The supported GUI and binary-stdout paths are the generated wrapper or installed
`taf-vg`. A separate TAFFISH 0.12.0 developer-launcher audit reproduced binary
stdout decoding failure and buffered GUI startup output; Ctrl-C left its test
container running until explicitly stopped. Do not use `taf run` for these paths.
Installed users need no local build. These are developer-launcher limitations,
not failures of the verified installed/generated wrapper.

</details>

## Troubleshooting

### Version Migration and Troubleshooting

- 1.79.0 removes `vg viz`; use Tube Map for interactive viewing and SVG export.
- `vg unitigs` exports FASTA plus optional GAF from a GBZ graph; `vg dedup`
  deduplicates graph sequence. Use the upstream subcommand help for parameters.
- `vg giraffe-server` reads framed requests on stdin and emits GAF on stdout;
  it is an index-reusing CLI, not an HTTP service or an additional GUI.
- Giraffe replaces `--output-basename` with `--output-file`/`-O`; older uses of
  `-O` for `--no-dp` must use the long option. Check scripts before migration.
- SAM/BAM M5 checksums are no longer calculated or checked upstream; do not rely
  on the old M5 behavior for independent input identity verification.
- Since 1.77, surject requires explicit -i for paired reads or -U for forced unpaired.
- giraffe --min-chains is renamed --target-alignment-attempts; chain is removed.
  mcmc/genotype are deprecated; snarls --pathnames is removed.
- GBZ v4 and haplotype index v7 are introduced; output defaults and compatibility follow upstream.
  pack/call require the same graph representation, not just equivalent paths.
- Empty GUI: check the local ready/log output, graph format and selected region;
  use --data-dir for large files, not browser upload.
- A .gfa.gz is ordinary gzip, not GFAz. Decompress it before VG's GFA reader,
  as in the streaming example above; passing the gzip bytes directly can yield
  an empty graph instead of the intended graph.
- Port occupied: choose another TAFFISH_VG_GUI_PORT; the helper will not kill
  another process. If storage is read-only, bind a writable output/install root.
- Upstream-help commands may use nonzero help exit status; build-time checks
  assert stable markers without demanding terminal rendering or full GUI startup.

## License and Citation

TAFFISH packaging: `Apache-2.0`.

Upstream license information: MIT.

TAFFISH packaging is Apache-2.0; VG and Sequence Tube Map are MIT. Dependencies,
Node and the official Ubuntu runtime retain their respective notices/licenses.
The image preserves original available dependency notices plus full fixed VG
source with submodules and build recipes. The npm lock and notice inventory
identify frontend/server providers; this is not a fabricated full binary SBOM.
HPRC data are separate from software licensing: see the
[official data-use guidance](https://humanpangenome.org/data-use/), including
public-domain status, acknowledgement and ethical/privacy expectations.
No real human data are redistributed as a default demo.

Cite VG: Garrison et al. (2018), *Variation graph toolkit improves read mapping
by representing genetic variation in the reference*, Nature Biotechnology,
[doi:10.1038/nbt.4227](https://doi.org/10.1038/nbt.4227).
See the fixed Tube Map README and HPRC guidance for companion/resource attribution.

### Citing TAFFISH

Han K et al. [TAFFISH: shell-native command-level reproducibility for bioinformatics](https://doi.org/10.1093/bioinformatics/btag825). *Bioinformatics*. 2026;42(12):btag825.
