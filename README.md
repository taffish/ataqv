# ataqv

TAFFISH packages [ParkerLab/ataqv 1.5.0](https://github.com/ParkerLab/ataqv/releases/tag/1.5.0)
as `ataqv 1.5.0-r1`, command `taf-ataqv`, image
`ghcr.io/taffish/ataqv:1.5.0-r1`, for native Linux amd64 and arm64.

## Scope

The default upstream `ataqv` command calculates mapping, duplication,
mitochondrial, fragment-length, peak-overlap and optional TSS-enrichment metrics
from ATAC-seq BAM alignments. It does not align reads, mark duplicates, call
peaks or choose scientific thresholds.

- `ataqv`: bulk/read-group JSON or single-nucleus tabular QC metrics.
- `mkarv`: generate an offline interactive report from bulk metrics JSON.
- `ataqv-viewer`: foreground HTTP service for an existing report.
- `srvarv`: raw upstream HTTP helper, retained for compatibility.

In **1.5.0, single-nucleus mode writes compressed TSV automatically**, not JSON.
These tables cannot be passed to `mkarv`. Bulk/read-group JSON remains supported.
The image contains Python 3.11, Boost 1.74, HTSlib 1.16, local web assets,
licenses, exact source and small upstream test fixtures. It has no compiler,
Java or browser. Upstream preprocessing/download pipeline generators remain
excluded: Picard, samtools, MACS2 and their large downloads are separate
workflow steps, not dependencies of the packaged QC/report commands.

## Quick start

After this version is published and indexed:

```sh
taf update
taf install ataqv 1.5.0-r1
```

```sh
taf-ataqv --help
taf-ataqv --version

# A functional demo without a user dataset:
taf-ataqv mkarv viewer-demo /opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz
```

Open `viewer-demo/index.html`. The tiny fixture verifies packaging, not assay
quality or production performance. For your coordinate-sorted BAM:

```sh
taf-ataqv -- --ignore-read-groups --name sample-1 \
  --peak-file sample-1.peaks.bed.gz --tss-file genes.tss.bed.gz \
  --excluded-region-file blacklist.bed.gz \
  --metrics-file sample-1.ataqv.json.gz human sample-1.markdup.bam \
  > sample-1.ataqv.txt

taf-ataqv mkarv --description "'ATAC-seq QC'" viewer \
  sample-1.ataqv.json.gz sample-2.ataqv.json.gz

# Use the actual nucleus barcode tag in your BAM:
taf-ataqv -- --nucleus-barcode-tag CB human nuclei.markdup.bam
```

Remove optional BED arguments when not needed. TSS enrichment requires the BAM
index beside the BAM. The last command writes
`nuclei.markdup.bam.ataqv.txt.gz`. Use a table reader, not `mkarv`.
In nucleus mode, even a JSON-looking `--metrics-file` filename contains a table.

## Arguments and local resources

Put TAFFISH `--` before default-command options. Invoke helpers by name.
Current TAFFISH command mode reconstructs delegated arguments as a shell
command: for values containing spaces, pass literal inner quotes, e.g.
`"'viewer directory'"` or `--description "'ATAC-seq QC'"`. This example assumes
no single quotes inside the value. Keep arbitrary names in input metadata
rather than interpolating them into shell commands. Direct commands inside the
image use normal shell quoting.

| Input | Meaning |
| --- | --- |
| organism | fly, human, mouse, rat, worm, yeast, or a custom label |
| BAM | matching reference names and meaningful duplicate flags |
| --peak-file FILE | BED peaks; gzip accepted |
| --tss-file FILE | BED TSS annotations; requires indexed BAM |
| --excluded-region-file FILE | repeatable BED exclusions |
| --autosomal-reference-file FILE | one exact autosome name per line |
| --mitochondrial-reference-name NAME | override mitochondrial reference name |

Without `--ignore-read-groups`, bulk metrics are separated by read group.
Bulk `--metrics-file FILE` produces JSON, compressed for a `.gz` suffix.
Standard output is a readable summary. `--log-problematic-reads` produces
sensitive read-level `.problems` files; provide space and protect identifiers.
Use matching `--less-redundant` options for QC and report generation.

`mkarv --reference` and `--peak-reference` accept bundled defaults, `calculate`,
or local JSON/UTF-8 CSV/TSV files in upstream formats. These are report comparison
distributions, not a downloaded database. Names must be unique within a report.
Display names stay unchanged; downloaded metrics use SHA256-derived filenames.

No external model/database installer is needed: small fixed distributions are
already bundled, and no helper downloads inputs silently. Share BAM/BAI/BED and
reference inputs read-only; use writable metrics/report/log output paths.
For inputs outside the project directory, use an explicit read-only backend
bind at the same container path. HTSlib network-backed inputs are outside the
tested local-file contract.

## Report replacement and recovery

`mkarv` refuses an existing destination without `--force`. It generates in a
new private sibling staging directory before publication. With `--force`, the
old report is renamed to the printed `.ataqv-previous-<unique-id>` path and
**retained**, not deleted. Failed generation leaves the old report intact.
Failed promotion restores the old name when unoccupied; otherwise the backup
remains and the command fails with a diagnostic. This is not an atomic exchange:
consumers may briefly see the destination absent during promotion.

Only this invocation's identifiable staging directory is cleaned. SIGKILL or
power loss may leave `.ataqv-stage-*` recovery directories; later runs never
delete them automatically. Inspect backups/recovery directories before manual
removal. Concurrent generators in one parent fail with a busy error; wait or
choose a different parent.

Destination parents and destinations must not be symbolic links. Linux directory
locking and no-replace rename are required; unsupported shared filesystems fail
explicitly. Generate in a suitable local directory and copy the completed
report if necessary. Cleanup does not follow symlinks outside the transaction.

## Offline report and HTTP service

Reports contain local D3, DataTables, JSZip, fonts and export code. Open
`viewer/index.html` directly for plots, sample controls, CSV/Excel exports and
compressed metrics downloads. Citation links are optional external links;
rendering does not require a CDN. If local-file browser policy blocks access,
serve the report. The service does not generate it.

```sh
TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:8765:8000" \
  TAFFISH_CONTAINER_BACKEND=docker \
  taf-ataqv ataqv-viewer --port 8000 --host-port 8765 viewer

# Alternatively:
TAFFISH_PODMAN_RUN_ARGS="-p 127.0.0.1:8765:8000" \
  TAFFISH_CONTAINER_BACKEND=podman \
  taf-ataqv ataqv-viewer --port 8000 --host-port 8765 viewer
```

Visit `http://127.0.0.1:8765/`; stop with Ctrl-C. Startup prints the host URL,
SSH and stop instructions, then confirms real HTTP readiness. No port is
published by default. The container binds `0.0.0.0` for port publication,
while the recommended host mapping stays on loopback.

Apptainer shares host networking and does not use Docker `-p`:

```sh
TAFFISH_CONTAINER_BACKEND=apptainer \
  taf-ataqv ataqv-viewer --bind-address 127.0.0.1 \
  --port 8765 --host-port 8765 viewer

# On your workstation, for access to a remote server:
ssh -N -L 8765:127.0.0.1:8765 user@server
```

Open the same workstation URL. **There is no authentication or TLS.** Keep the
server listener/mapping on loopback; use SSH or authenticated HTTPS for remote
access. Reports may contain sensitive project metadata. This helper serves
regular files only, rejecting symlink assets and directory listings.

Request logs normally stay in a bounded memory buffer; failures print diagnostic
tails. `--log-file FILE` creates a new private file and refuses existing paths.
Explicit logs are retained, never automatically removed. There is no temporary
directory or child process. INT exits 130, TERM exits 143; startup/cleanup
failures are nonzero, including output-channel failures. Raw `srvarv` retains
upstream terminal request logs and container-port messages; prefer
`ataqv-viewer` for the lifecycle above.

## Development and limitations

From this checkout, `taf check` validates the manifest; `taf build` generates
`target/taf-ataqv-v1.5.0-r1`. Use it like the installed wrapper, without a formal
installation. Finite `taf run -b docker mkarv ...` is also supported. Use the
generated or installed wrapper for long-running services. In TAFFISH 0.12.0,
the development `taf run` frontend buffers service output and terminal Ctrl-C
can leave the container running; do not use it for this service. This frontend
boundary does not affect the generated wrapper's tested signal handling.

```sh
# From this app checkout, without installing it:
taf check
taf build
./target/taf-ataqv-v1.5.0-r1 mkarv viewer-demo \
  /opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz
TAFFISH_CONTAINER_BACKEND=docker \
  TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:8765:8000" \
  ./target/taf-ataqv-v1.5.0-r1 ataqv-viewer \
  --port 8000 --host-port 8765 viewer-demo
# Open http://127.0.0.1:8765/ and stop the foreground process with Ctrl-C.
```

Upstream `ataqv --help` and `--version` print valid output but exit 1. Wrapper
help/version exit successfully. Memory/runtime scale with BAM size; `--threads`
affects TSS enrichment and `mkarv --concurrency` controls report workers.
Incorrect reference names can give biologically wrong counts even when the
command succeeds. Functional smoke does not establish biological validity.

## Patches, provenance and license

The QC executable is built from unchanged official 1.5.0 C++ sources.
Authorized report-only fixes escape text/JSON, use safe output filenames, read
CSV/TSV as text and protect existing reports. Statistical calculations remain
unchanged. PNG/SVG exports also correct upstream canvas aspect ratios and
legend height/wrapping; names remain literal, and plotted values are unchanged.
The deterministic script is `docker/patch-reports.py`; the report
transaction helper is `docker/ataqv_report_io.py`. The generated
`report-safety.patch`, script, helper and exact archive are retained under
`/opt/ataqv/share/source/ataqv/`.

Existing offline asset fixes remove one missing duplicate DataTables script,
replace five missing sorting PNGs with inline SVG, and add an inline favicon.
Licenses and the Debian inventory are preserved. Base tags and APT indexes may
drift independently of the fixed source archive; future rebuilds are not
guaranteed bit-identical.

Packaging is Apache-2.0; upstream/report modifications are GPL-3.0-or-later.
Bundled-component notices are retained. Cite Orchard P et al., *Cell Systems*
10(3), 2020, [doi:10.1016/j.cels.2020.02.009](https://doi.org/10.1016/j.cels.2020.02.009).

## Candidate validation

Native amd64 Docker, Podman and Apptainer on the Linux validation host, and
native arm64 Docker and Podman, passed the current exact offline smoke and
real generated-wrapper checks. Docker/Podman also passed read-only-root,
ordinary-user checks; Apptainer used the verified candidate SIF. Tests cover
bulk/TSS/custom references/nucleus tables, read-only inputs, report recovery,
literal names, HTTP readiness, terminal Ctrl-C, TERM and port cleanup.
The final offline report and corrected PNG/SVG exports were manually checked.

Uncompressed image sizes: amd64 147,550,615 bytes; arm64 172,304,966 bytes.
The amd64 SIF is 59,314,176 bytes. Runtime libraries/Python dominate the image;
small exact source, notices and functional fixtures are intentionally retained.
Build tools and package-download caches stay out of the final stage.
Dockerfile gates remain lightweight; report/browser/lifecycle regressions run
after building, not as architecture-sensitive rendering gates.

This is local candidate acceptance, not a public CI/GHCR/Index result or a
production-scale scientific validation. This README follows the tool-document
roles while retaining the app's existing task-oriented section structure.
