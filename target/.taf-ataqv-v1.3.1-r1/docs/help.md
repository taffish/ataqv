ataqv 1.3.1-r1

Purpose and modes:
  CLI/headless: calculate ATAC-seq alignment, peak, fragment-length, and QC.
  Static viewer: mkarv creates an offline HTML/JS/CSS result directory.
  Browser service: ataqv-viewer serves that directory over foreground HTTP.

Data needed:
  Production-scale data are not required for a functional test.
  ataqv requires a valid BAM; a small valid BAM is sufficient for testing.
  mkarv requires one or more ataqv metrics JSON or JSON.gz files.
  ataqv-viewer requires a nonempty directory already created by mkarv.
  If you already have ataqv metrics, start at Step 2.

Quick viewer self-test without a user dataset:
  taf-ataqv mkarv viewer-demo \
    /opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz
  Open viewer-demo/index.html, or use Step 3 with viewer-demo.

Step 1 - calculate metrics from a BAM:
  taf-ataqv -- --ignore-read-groups --name sample-1 \
    --metrics-file sample-1.ataqv.json.gz \
    human sample-1.markdup.bam > sample-1.ataqv.txt
  This creates a text summary and a metrics file for mkarv.

Step 2 - generate the viewer directory:
  taf-ataqv mkarv --description "'ATAC-seq QC'" \
    viewer sample-1.ataqv.json.gz sample-2.ataqv.json.gz
  Multiple metrics files produce a combined multi-sample viewer.
  Use mkarv --force only to replace an existing viewer directory.

Step 3 - view the result:
  Open viewer/index.html directly, or serve it over Docker:
  TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:8765:8000" \
    TAFFISH_CONTAINER_BACKEND=docker \
    taf-ataqv ataqv-viewer --port 8000 --host-port 8765 viewer
  Open http://127.0.0.1:8765/ and press Ctrl-C to stop.

Required ataqv inputs:
  organism        fly, human, mouse, rat, worm, yeast, or a custom label.
  alignment-file  BAM with duplicate flags and matching reference names.
  BAM index        Required when --tss-file enables TSS enrichment.

Optional ataqv inputs:
  --peak-file FILE               BED peaks; gzip accepted.
  --tss-file FILE                BED transcription starts; gzip accepted.
  --excluded-region-file FILE    Repeatable excluded-region BED.
  --autosomal-reference-file F   One exact BAM autosome name per line.
  --mitochondrial-reference-name NAME   Override the default chrM name.

Key outputs:
  standard output          Human-readable QC summary.
  --metrics-file FILE      Complete JSON; a .gz suffix enables compression.
  viewer/                  Local HTML, JS, CSS, fonts, tables, and data.
  *.problems               Optional sensitive read-level problem logs.

Packaged commands:
  ataqv          Default BAM QC command.
  mkarv          Generate a static viewer from metrics JSON.
  srvarv         Raw upstream HTTP helper.
  ataqv-viewer   Recommended service with host URL, readiness, and cleanup.

Argument handling:
  Put TAFFISH -- before option-leading arguments for the default ataqv command.
  Call helpers directly as taf-ataqv mkarv ... or taf-ataqv ataqv-viewer ....
  For a value containing spaces, pass literal inner quotes as shown above.

Remote access and security:
  Neither HTTP helper provides authentication or TLS; bind only to loopback.
  Remote tunnel: ssh -N -L 8765:127.0.0.1:8765 user@server
  Apptainer shares host networking; bind 127.0.0.1 and choose an available port.
  Viewer files may expose sample names and project metadata.

Boundaries:
  Upstream ataqv --help and --version print output but exit 1 in version 1.3.1.
  Reference names must match the BAM; mark duplicates before meaningful QC.
  The app does not align reads, mark duplicates, call peaks, or supply databases.
  Bundled test metrics prove functionality, not assay quality or thresholds.

Wrapper options:
  taf-ataqv --help       Show this TAFFISH help.
  taf-ataqv --version    Show TAFFISH wrapper version.
  taf-ataqv --compile    Print generated wrapper shell code.
  taf-ataqv -- ARGS      Pass option-leading ARGS to default ataqv.

Detailed documentation: https://github.com/taffish/ataqv
Upstream manual: https://github.com/ParkerLab/ataqv/blob/1.3.1/README.rst
