#!/usr/bin/python3
"""Independent offline smoke modes; all scratch belongs to this invocation."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

DATA = Path('/opt/ataqv/share/testdata')
VERSION = '1.5.0'
SOURCE_SHA = '5debe8e6393dcafa760e2ae4e5d960926df13a9969a714c7b008e0029067f900'


def run(*args, expected=0):
    result = subprocess.run(list(args), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
    print(result.stdout, end='')
    assert result.returncode == expected, (args, result.returncode, expected)
    return result.stdout


def metrics(path):
    return json.loads(gzip.decompress(Path(path).read_bytes())) if str(path).endswith('.gz') else json.loads(Path(path).read_text())


def service(command, marker, expected_status):
    log = Path('server.log')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with log.open('wb') as stream:
        proc = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        try:
            ready = False
            deadline = time.monotonic() + 10
            while proc.poll() is None and time.monotonic() < deadline:
                try:
                    with opener.open('http://127.0.0.1:18765/', timeout=.3) as response:
                        ready = response.read() == Path('viewer/index.html').read_bytes()
                    if ready and (marker is None or marker in log.read_text()): break
                except OSError:
                    pass
                time.sleep(.05)
            assert ready and proc.poll() is None
            if marker:
                content = log.read_text()
                assert content.index('starting') < content.index(marker)
                assert 'http://127.0.0.1:28765/' in content
                assert '28765:127.0.0.1:28765' in content
            proc.send_signal(signal.SIGTERM)
            assert proc.wait(timeout=5) == expected_status
        finally:
            if proc.poll() is None:
                proc.kill(); proc.wait(timeout=5)
            print(log.read_text())


def test(mode):
    if mode == 'identity':
        assert run('ataqv', '--version', expected=1).strip() == VERSION
        assert 'QC metrics for ATAC-seq data' in run('ataqv', '--help', expected=1)
        assert run('mkarv', '--version').strip() == VERSION
        assert 'Given one or more ataqv metrics files' in run('mkarv', '--help')
        assert 'serve an instance of the ataqv web results viewer' in run('srvarv', '--help')
        assert 'foreground browser service' in run('ataqv-viewer', '--help')
        assert 'not found' not in run('ldd', '/opt/ataqv/bin/ataqv')
    elif mode in ('bulk', 'tss', 'custom', 'nucleus'):
        for path in DATA.iterdir():
            if path.is_file(): shutil.copyfile(path, path.name)
        if mode == 'bulk':
            run('ataqv', '--ignore-read-groups', '--name', 'smoke-core', '--peak-file', 'test.peaks.gz', '--metrics-file', 'metrics.json', 'human', 'test.bam')
            m = metrics('metrics.json')[0]['metrics']
            assert (m['total_reads'], m['hqaa'], m['total_peaks'], m['hqaa_in_peaks']) == (1040, 400, 37430, 120)
        elif mode == 'tss':
            run('ataqv', '--threads', '2', '--peak-file', 'test.peaks.gz', '--tss-file', 'hg19.tss.refseq.bed.gz', '--excluded-region-file', 'exclude.dac.bed.gz', '--excluded-region-file', 'exclude.duke.bed.gz', '--metrics-file', 'metrics.json.gz', 'human', 'test.bam')
            rows = metrics('metrics.json.gz')
            assert len(rows) == 2 and all(x['metrics']['tss_enrichment'] is not None for x in rows)
            assert any(abs(x['metrics']['tss_enrichment'] - 6.) < 1e-6 for x in rows)
        elif mode == 'custom':
            Path('autosomes.txt').write_text('chr1\nchr2\n')
            run('ataqv', '--ignore-read-groups', '--autosomal-reference-file', 'autosomes.txt', '--mitochondrial-reference-name', 'chrM', '--log-problematic-reads', '--less-redundant', '--metrics-file', 'metrics.json', 'human', 'test.bam')
            m = metrics('metrics.json')[0]['metrics']
            assert (m['total_autosomal_reads'], m['total_mitochondrial_reads']) == (435, 369)
            assert any(p.stat().st_size > 0 for p in Path('.').glob('*.problems'))
        else:
            # The tiny upstream BAM has RG string tags; exercise tag grouping without a new dataset.
            text = run('ataqv', '--nucleus-barcode-tag', 'RG', 'human', 'test.bam')
            assert 'Writing tabular metrics' in text and not Path('test.bam.ataqv.json').exists()
            with gzip.open('test.bam.ataqv.txt.gz', 'rt') as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            assert len(rows) >= 2 and sum(int(r['total_reads']) for r in rows) == 1040
    elif mode in ('report', 'viewer', 'srvarv'):
        run('mkarv', '--description', 'Offline smoke report', '--less-redundant', 'viewer', str(DATA / 'smoke-basic.ataqv.json.gz'))
        assert Path('viewer/js/configuration.js').stat().st_size > 0
        assert list(Path('viewer/data').glob('*.json.gz'))
        if mode == 'report':
            old = Path('viewer/js/configuration.js').read_bytes()
            run('mkarv', '--force', 'viewer', 'missing.json', expected=1)
            assert Path('viewer/js/configuration.js').read_bytes() == old
            run('mkarv', '--force', '--description', 'Offline smoke report', '--less-redundant', 'viewer', str(DATA / 'smoke-basic.ataqv.json.gz'))
            assert Path('viewer/js/configuration.js').read_bytes() == old
            assert len(list(Path('.').glob('.ataqv-previous-*'))) == 1
        elif mode == 'viewer':
            service(['ataqv-viewer', '--port', '18765', '--host-port', '28765', '--bind-address', '127.0.0.1', 'viewer'], 'ataqv viewer is ready.', 143)
        else:
            service(['srvarv', '-p', '18765', 'viewer'], None, -signal.SIGTERM)
    elif mode == 'negative':
        text = run('ataqv', '--metrics-file', 'missing-output.json', 'human', 'missing.bam', expected=1)
        assert 'ERROR' in text
        assert 'mkarv VIEWER_DIRECTORY' in run('ataqv-viewer', 'missing', expected=2)
        Path('empty').mkdir(); Path('empty/index.html').touch()
        assert 'nonempty' in run('ataqv-viewer', 'empty', expected=2)
    elif mode == 'provenance':
        source = Path('/opt/ataqv/share/source/ataqv')
        assert hashlib.sha256((source / ('ataqv-' + VERSION + '.tar.gz')).read_bytes()).hexdigest() == SOURCE_SHA
        for name in ('report-safety.patch', 'patch-reports.py', 'ataqv_report_io.py'):
            assert (source / name).stat().st_size > 0
        assert Path('/opt/ataqv/share/licenses/ataqv/LICENSE').stat().st_size > 0
    else:
        raise ValueError(mode)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='taf-ataqv-smoke-') as scratch:
        os.chdir(scratch)
        test(sys.argv[1])
    print('PASS', sys.argv[1])
