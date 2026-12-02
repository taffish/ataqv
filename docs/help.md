ataqv 1.5.0-r1

Purpose:
  Calculate ATAC-seq BAM QC; generate and view offline interactive reports.
  No alignment, duplicate marking, peak calling or reference download is done.

Inputs:
  A coordinate-sorted BAM with matching references and meaningful duplicate flags.
  Optional BED peaks, TSS and exclusions; TSS requires the adjacent BAM index.
  mkarv needs bulk/read-group JSON, not single-nucleus tables.

Quick functional demo (no user dataset required):
  taf-ataqv mkarv viewer-demo \
    /opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz
  Open viewer-demo/index.html, or serve viewer-demo below.
  This tiny fixture demonstrates operation, not assay quality.

1. Calculate bulk metrics:
  taf-ataqv -- --ignore-read-groups --name sample-1 \
    --metrics-file sample-1.ataqv.json.gz human sample-1.markdup.bam \
    > sample-1.ataqv.txt

2. Generate a multi-sample report:
  taf-ataqv mkarv --description "'ATAC-seq QC'" viewer \
    sample-1.ataqv.json.gz sample-2.ataqv.json.gz
  Open viewer/index.html for plots, tables, CSV/Excel and metrics downloads.
  --force replaces the report but retains a .ataqv-previous-* backup.
  Invalid input leaves the old report intact. Inspect backups before removal.

3. Optional foreground HTTP service (Docker):
  TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:8765:8000" \
    TAFFISH_CONTAINER_BACKEND=docker \
    taf-ataqv ataqv-viewer --port 8000 --host-port 8765 viewer
  Open http://127.0.0.1:8765/; press Ctrl-C to stop.
  For Podman, use TAFFISH_PODMAN_RUN_ARGS and backend=podman instead.
  For Apptainer (host networking):
  TAFFISH_CONTAINER_BACKEND=apptainer taf-ataqv ataqv-viewer \
    --bind-address 127.0.0.1 --port 8765 --host-port 8765 viewer
  Remote tunnel: ssh -N -L 8765:127.0.0.1:8765 user@server
  No authentication or TLS: keep host listeners on loopback, use SSH remotely.
  The report must already exist; symlink assets are not served.
  --log-file FILE creates a new private log; existing paths are refused.

Single-nucleus mode:
  taf-ataqv -- --nucleus-barcode-tag CB human nuclei.markdup.bam
  Use the actual barcode tag. Version 1.5 writes nuclei.markdup.bam.ataqv.txt.gz
  automatically. It is TSV, not JSON, and cannot be passed to mkarv.

Useful QC options:
  --peak-file FILE                    BED peaks; gzip accepted.
  --tss-file FILE                     BED TSS annotations; requires BAM index.
  --excluded-region-file FILE         Repeatable BED exclusions.
  --autosomal-reference-file FILE     One exact autosome name per line.
  --mitochondrial-reference-name NAME  Mitochondrial reference override.
  --threads N                        TSS enrichment workers.
  --log-problematic-reads             Sensitive read-level .problems logs.
  organism: fly, human, mouse, rat, worm, yeast, or a custom label.

Report resources and recovery:
  --reference / --peak-reference accept bundled defaults, calculate, or local
  JSON/UTF-8 CSV/TSV. No database is downloaded. Metric names must be unique.
  Use writable real directories, not symlink destinations or symlink parents.
  A busy parent means another generator is active; wait or use another parent.
  Hard termination may leave .ataqv-stage-* recovery files; inspect before removal.
  Keep shared BAM/BAI/BED/reference inputs read-only and output paths writable.

Argument handling:
  Put TAFFISH -- before default-command options. Invoke helpers by command name.
  For spaces, pass literal inner quotes: "'viewer directory'".
  This example assumes no single quotes inside the value. Keep arbitrary names
  in metadata rather than interpolating them into shell commands.

Commands:
  taf-ataqv --help / --version         Successful wrapper introspection.
  taf-ataqv -- --help                 Upstream QC help (upstream exits 1).
  taf-ataqv mkarv --help              Static report options.
  taf-ataqv ataqv-viewer --help        Foreground service options.
  taf-ataqv srvarv --help             Raw upstream server options.

Detailed documentation: https://github.com/taffish/ataqv
Upstream manual: https://github.com/ParkerLab/ataqv/blob/1.5.0/README.rst
