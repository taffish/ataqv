# Debian's versioned tag and APT repositories can change. Preserve verified old
# artifacts for recovery; a new base/package set requires the full release gates.
ARG DEBIAN_IMAGE=debian:12-slim

FROM ${DEBIAN_IMAGE} AS builder

ARG ATAQV_VERSION=1.5.0
ARG ATAQV_COMMIT=9ae28b8f89e2303caab8ad6d28ef2b1887d1e2b6
ARG ATAQV_SOURCE_SHA256=5debe8e6393dcafa760e2ae4e5d960926df13a9969a714c7b008e0029067f900

ENV DEBIAN_FRONTEND=noninteractive
ENV TERM=dumb

# APT is not an input lock. The final package inventory records what was installed.
RUN set -eux; \
    apt-get -o Acquire::Retries=5 update; \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
      build-essential \
      ca-certificates \
      curl \
      libboost-chrono-dev \
      libboost-filesystem-dev \
      libboost-iostreams-dev \
      libboost-system-dev \
      libhts-dev \
      libncurses-dev \
      python3 \
      zlib1g-dev; \
    rm -rf /var/lib/apt/lists/*

COPY docker/patch-reports.py docker/ataqv_report_io.py /tmp/taffish-report/

# A fixed tag plus SHA256 identifies these bytes but does not guarantee continued
# hosting. Retry transport failures; never bypass the checksum or silently retarget.
RUN set -eux; \
    curl --http1.1 -fSL --retry 5 --retry-delay 2 --retry-all-errors \
      "https://codeload.github.com/ParkerLab/ataqv/tar.gz/refs/tags/${ATAQV_VERSION}" \
      -o "/tmp/ataqv-${ATAQV_VERSION}.tar.gz"; \
    echo "${ATAQV_SOURCE_SHA256}  /tmp/ataqv-${ATAQV_VERSION}.tar.gz" \
      | sha256sum -c -; \
    mkdir -p /tmp/ataqv-source; \
    tar -xzf "/tmp/ataqv-${ATAQV_VERSION}.tar.gz" \
      -C /tmp/ataqv-source --strip-components=1; \
    test "$(sed -n 's/^VERSION = //p' /tmp/ataqv-source/Makefile)" = "${ATAQV_VERSION}"; \
    python3 /tmp/taffish-report/patch-reports.py /tmp/ataqv-source /tmp/report-safety.patch; \
    make -C /tmp/ataqv-source -j"$(nproc)"; \
    make -C /tmp/ataqv-source install DESTDIR=/tmp/stage prefix=/opt/ataqv; \
    install -m 0644 /tmp/taffish-report/ataqv_report_io.py /tmp/stage/opt/ataqv/bin/ataqv_report_io.py; \
    mkdir -p \
      /tmp/stage/opt/ataqv/share/doc/ataqv \
      /tmp/stage/opt/ataqv/share/licenses/ataqv \
      /tmp/stage/opt/ataqv/share/provenance \
      /tmp/stage/opt/ataqv/share/source/ataqv \
      /tmp/stage/opt/ataqv/share/testdata; \
    install -m 0644 /tmp/report-safety.patch /tmp/taffish-report/patch-reports.py \
      /tmp/taffish-report/ataqv_report_io.py /tmp/stage/opt/ataqv/share/source/ataqv/; \
    install -m 0644 \
      /tmp/ataqv-source/README.rst \
      /tmp/ataqv-source/MAINTENANCE.rst \
      /tmp/stage/opt/ataqv/share/doc/ataqv/; \
    install -m 0644 \
      /tmp/ataqv-source/LICENSE \
      /tmp/ataqv-source/COPYRIGHT \
      /tmp/stage/opt/ataqv/share/licenses/ataqv/; \
    sed -i '/js\/datatables\.buttons\.min\.js/d' \
      /tmp/stage/opt/ataqv/share/ataqv/web/index.html; \
    sed -i \
      -e 's#DataTables-1.10.12/images/sort_both.png#data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjEyIj48cGF0aCBmaWxsPSIjOTk5IiBkPSJNNCAwIDggNUgwek00IDEyIDAgN2g4eiIvPjwvc3ZnPg==#g' \
      -e 's#DataTables-1.10.12/images/sort_asc.png#data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjEyIj48cGF0aCBmaWxsPSIjMzMzIiBkPSJNNCAwIDggNUgweiIvPjxwYXRoIGZpbGw9IiNiYmIiIGQ9Ik00IDEyIDAgN2g4eiIvPjwvc3ZnPg==#g' \
      -e 's#DataTables-1.10.12/images/sort_desc.png#data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjEyIj48cGF0aCBmaWxsPSIjYmJiIiBkPSJNNCAwIDggNUgweiIvPjxwYXRoIGZpbGw9IiMzMzMiIGQ9Ik00IDEyIDAgN2g4eiIvPjwvc3ZnPg==#g' \
      -e 's#DataTables-1.10.12/images/sort_asc_disabled.png#data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjEyIj48cGF0aCBmaWxsPSIjZGRkIiBkPSJNNCAwIDggNUgweiIvPjxwYXRoIGZpbGw9IiNlZWUiIGQ9Ik00IDEyIDAgN2g4eiIvPjwvc3ZnPg==#g' \
      -e 's#DataTables-1.10.12/images/sort_desc_disabled.png#data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjEyIj48cGF0aCBmaWxsPSIjZWVlIiBkPSJNNCAwIDggNUgweiIvPjxwYXRoIGZpbGw9IiNkZGQiIGQ9Ik00IDEyIDAgN2g4eiIvPjwvc3ZnPg==#g' \
      /tmp/stage/opt/ataqv/share/ataqv/web/css/datatables.min.css; \
    sed -i '/<head>/a\        <link rel="icon" href="data:,">' \
      /tmp/stage/opt/ataqv/share/ataqv/web/index.html; \
    printf '%s\n' \
      'Removed the stale index.html reference to missing js/datatables.buttons.min.js.' \
      'The retained combined js/datatables.min.js already embeds DataTables Buttons 1.2.2.' \
      'Replaced five missing DataTables sorting-image references with equivalent inline SVG data URIs.' \
      'Added an inline empty favicon declaration to prevent an automatic missing /favicon.ico request.' \
      > /tmp/stage/opt/ataqv/share/provenance/packaging-adjustments.txt; \
    ! grep -F 'js/datatables.buttons.min.js' \
      /tmp/stage/opt/ataqv/share/ataqv/web/index.html; \
    grep -F 'Buttons 1.2.2' \
      /tmp/stage/opt/ataqv/share/ataqv/web/js/datatables.min.js >/dev/null; \
    ! grep -F 'DataTables-1.10.12/images/' \
      /tmp/stage/opt/ataqv/share/ataqv/web/css/datatables.min.css; \
    grep -F 'data:image/svg+xml;base64,' \
      /tmp/stage/opt/ataqv/share/ataqv/web/css/datatables.min.css >/dev/null; \
    grep -F '<link rel="icon" href="data:,">' \
      /tmp/stage/opt/ataqv/share/ataqv/web/index.html >/dev/null; \
    install -m 0644 \
      "/tmp/ataqv-${ATAQV_VERSION}.tar.gz" \
      "/tmp/stage/opt/ataqv/share/source/ataqv/ataqv-${ATAQV_VERSION}.tar.gz"; \
    install -m 0644 \
      /tmp/ataqv-source/testdata/test.bam \
      /tmp/ataqv-source/testdata/test.bam.bai \
      /tmp/ataqv-source/testdata/test.peaks.gz \
      /tmp/ataqv-source/testdata/hg19.tss.refseq.bed.gz \
      /tmp/ataqv-source/testdata/exclude.dac.bed.gz \
      /tmp/ataqv-source/testdata/exclude.duke.bed.gz \
      /tmp/stage/opt/ataqv/share/testdata/; \
    printf '%s\n' \
      "upstream_repo=https://github.com/ParkerLab/ataqv" \
      "upstream_tag=${ATAQV_VERSION}" \
      "upstream_commit=${ATAQV_COMMIT}" \
      "source_url=https://codeload.github.com/ParkerLab/ataqv/tar.gz/refs/tags/${ATAQV_VERSION}" \
      "source_sha256=${ATAQV_SOURCE_SHA256}" \
      > /tmp/stage/opt/ataqv/share/provenance/source.txt; \
    cd /tmp/ataqv-source/testdata; \
    /tmp/stage/opt/ataqv/bin/ataqv \
      --ignore-read-groups \
      --name ataqv-smoke \
      --metrics-file /tmp/stage/opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz \
      human test.bam \
      > /tmp/ataqv-smoke-summary.txt; \
    python3 -c 'import gzip,json; d=json.load(gzip.open("/tmp/stage/opt/ataqv/share/testdata/smoke-basic.ataqv.json.gz", "rt")); assert len(d) == 1; assert d[0]["metrics"]["total_reads"] == 1040'; \
    status=0; /tmp/stage/opt/ataqv/bin/ataqv --version > /tmp/version.txt 2>&1 || status=$?; \
    test "$status" = 1; grep -Fx "${ATAQV_VERSION}" /tmp/version.txt; \
    python3 /tmp/stage/opt/ataqv/bin/mkarv --version \
      | grep -Fx "${ATAQV_VERSION}" >/dev/null

FROM ${DEBIAN_IMAGE}

ARG ATAQV_VERSION=1.5.0
ARG ATAQV_SOURCE_SHA256=5debe8e6393dcafa760e2ae4e5d960926df13a9969a714c7b008e0029067f900

LABEL maintainer="taffish@163.com"

ENV DEBIAN_FRONTEND=noninteractive
ENV TERM=dumb

# Runtime APT packages remain architecture-specific; revalidate their real closure.
RUN set -eux; \
    apt-get -o Acquire::Retries=5 update; \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
      ca-certificates \
      libboost-chrono1.74.0 \
      libboost-filesystem1.74.0 \
      libboost-iostreams1.74.0 \
      libhts3 \
      libncurses6 \
      python3; \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /tmp/stage/opt/ataqv /opt/ataqv
COPY docker/ataqv-viewer /usr/local/bin/ataqv-viewer
COPY docker/ataqv-smoke.py /opt/ataqv/share/testdata/ataqv-smoke.py

RUN set -eux; \
    chmod 0755 /usr/local/bin/ataqv-viewer; \
    ln -s /opt/ataqv/bin/ataqv /usr/local/bin/ataqv; \
    ln -s /opt/ataqv/bin/mkarv /usr/local/bin/mkarv; \
    ln -s /opt/ataqv/bin/srvarv /usr/local/bin/srvarv; \
    ln -s /usr/bin/python3 /usr/local/bin/python; \
    rm -f \
      /opt/ataqv/bin/make_ataqv_pipeline \
      /opt/ataqv/bin/run_ataqv_example; \
    dpkg-query -W > /opt/ataqv/share/provenance/debian-packages.tsv; \
    command -v ataqv; \
    command -v mkarv; \
    command -v srvarv; \
    command -v ataqv-viewer; \
    command -v python; \
    status=0; ataqv --version > /tmp/version.txt 2>&1 || status=$?; \
    test "$status" = 1; grep -Fx "${ATAQV_VERSION}" /tmp/version.txt; rm /tmp/version.txt; \
    mkarv --version | grep -Fx "${ATAQV_VERSION}" >/dev/null; \
    mkarv --help | grep -F "Given one or more ataqv metrics files" >/dev/null; \
    srvarv --help | grep -F "serve an instance of the ataqv web results viewer" >/dev/null; \
    ataqv-viewer --help | grep -F "foreground browser service" >/dev/null; \
    python -c 'import argparse, collections, csv, decimal, functools, gzip, http.server, json, multiprocessing, shutil, socketserver'; \
    ! ldd /opt/ataqv/bin/ataqv | grep -F "not found"; \
    test -s /opt/ataqv/share/provenance/packaging-adjustments.txt; \
    ! grep -F 'js/datatables.buttons.min.js' \
      /opt/ataqv/share/ataqv/web/index.html; \
    grep -F 'Buttons 1.2.2' \
      /opt/ataqv/share/ataqv/web/js/datatables.min.js >/dev/null; \
    ! grep -F 'DataTables-1.10.12/images/' \
      /opt/ataqv/share/ataqv/web/css/datatables.min.css; \
    grep -F 'data:image/svg+xml;base64,' \
      /opt/ataqv/share/ataqv/web/css/datatables.min.css >/dev/null; \
    grep -F '<link rel="icon" href="data:,">' \
      /opt/ataqv/share/ataqv/web/index.html >/dev/null; \
    echo "${ATAQV_SOURCE_SHA256}  /opt/ataqv/share/source/ataqv/ataqv-${ATAQV_VERSION}.tar.gz" \
      | sha256sum -c -

ENV PATH=/opt/ataqv/bin:${PATH}

EXPOSE 8000

WORKDIR /root

ENV TAFFISH_ENV=TAFFISH
ENV TAFFISH_NAME=ataqv
