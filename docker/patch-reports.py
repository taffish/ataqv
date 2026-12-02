#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply the approved, version-bound report boundary patch and publish its diff."""
import difflib
from pathlib import Path
import sys

root = Path(sys.argv[1])
destination = Path(sys.argv[2])
diffs = []


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise SystemExit('Patch context count changed: {!r}'.format(old[:100]))
    return text.replace(old, new)


path = root / 'src/scripts/mkarv'
original = text = path.read_text()
text = replace(text, 'import functools\n', 'import functools\nimport hashlib\nfrom ataqv_report_io import run\n')
text = replace(text, "with open(reference, 'rb') as f:", "with open(reference, 'r', encoding='utf-8', newline='') as f:", 2)
text = replace(text, "metrics_filename = os.path.join(data_directory, '{}.json.gz'.format(metrics['name']))", "# Keep the original display name; never interpret it as a pathname.\n            digest = hashlib.sha256(metrics['name'].encode('utf-8')).hexdigest()\n            metrics_filename = os.path.join(data_directory, digest + '.json.gz')")
text = replace(text, "            print('Could not write file {}: {}'.format(output_filename, e), file=sys.stderr)", "            raise RuntimeError('Could not write file {}: {}'.format(output_filename, e)) from e")
text = replace(text, "if __name__ == '__main__':\n    args = parse_arguments()", "def generate_report(pool):\n    global logger")
start = text.index('    pool = None\n', text.index('def generate_report'))
end = text.index('    for metrics_filename in args.metrics:', start)
text = text[:start] + text[end:]
text = replace(text, 'shutil.copytree(args.template_directory, args.directory)', 'shutil.copytree(args.template_directory, args.directory, dirs_exist_ok=True)\n    os.chmod(args.directory, 0o700)')
text = replace(text, "            configuration['metrics'][metrics['name']] = metrics", "            if metrics['name'] in configuration['metrics']:\n                raise ValueError('Duplicate metric name: {!r}'.format(metrics['name']))\n            configuration['metrics'][metrics['name']] = metrics")
text = replace(text, "    if args.reference == 'calculate':\n        logger.info", "    if not configuration['metrics']:\n        raise ValueError('At least one valid metrics result is required')\n\n    if args.reference == 'calculate':\n        logger.info")
text = replace(text, "data_file.write('ataqv.configure({});'.format(json.dumps(configuration, sort_keys=True, indent=indent, separators=[',', ':'], cls=DecimalEncoder, ensure_ascii=False)))", "# Parse JSON as data, including names such as __proto__, not a JS object literal.\n        encoded = json.dumps(configuration, sort_keys=True, indent=indent, separators=[',', ':'], cls=DecimalEncoder, ensure_ascii=False)\n        data_file.write('ataqv.configure(JSON.parse({}));'.format(json.dumps(encoded)))")
text += "\n\nif __name__ == '__main__':\n    args = parse_arguments()\n    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format=LOGGING_FORMAT)\n    logger = logging.getLogger(PROGRAM)\n    sys.exit(run(generate_report, args))\n"
path.write_text(text)
diffs.extend(difflib.unified_diff(original.splitlines(True), text.splitlines(True), fromfile='a/src/scripts/mkarv', tofile='b/src/scripts/mkarv'))

path = root / 'src/web/js/ataqv.js'
original = text = path.read_text()
text = replace(text, '    function showTooltip(header, content) {', '''    function escapeHTML(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, function(c) {
            return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
        });
    }

    function sampleItems(selector, sample) {
        return d3.selectAll(selector).filter(function() { return this.getAttribute('data-sample') === sample; });
    }

    function showTooltip(header, content) {''')
text = replace(text, '${header}</span>', '${escapeHTML(header)}</span>')
for field in ('library', 'sample', 'description'):
    text = replace(text, '${d.' + field + '}</td>', '${escapeHTML(d.' + field + ')}</td>', 2)
text = replace(text, "d3.selectAll('.plotItem[data-sample=\"' + sample + '\"]')", "sampleItems('.plotItem', sample)", 2)
text = replace(text, "d3.selectAll('.legendItem[data-sample=\"' + sample + '\"]')", "sampleItems('.legendItem', sample)", 2)
text = replace(text, '''            let selectors = ['sample', 'experiment', 'description'].map(function(a) {return `.plotItem[data-${a}*="${plotQuery}" i]`;});''', '''            let query = plotQuery.toLowerCase();''')
text = replace(text, "let matchingPlotItems = querySelectorAll(selectors, document.getElementById('plotTab'));", "let matchingPlotItems = querySelectorAll('.plotItem', document.getElementById('plotTab')).filter(function(item) {\n                return ['sample', 'experiment', 'description'].some(function(key) {\n                    return (item.getAttribute('data-' + key) || '').toLowerCase().indexOf(query) !== -1;\n                });\n            });")
text = replace(text, "experiment_metrics.description_with_url = experiment_metrics.url ? '<a target=\"_blank\" href=\"' + experiment_metrics.url + '\">' + experiment_metrics.description + '</a>' : experiment_metrics.description;", "experiment_metrics.description_with_url = /^https?:\\/\\//i.test(experiment_metrics.url || '') ? '<a target=\"_blank\" rel=\"noopener noreferrer\" href=\"' + escapeHTML(experiment_metrics.url) + '\">' + escapeHTML(experiment_metrics.description) + '</a>' : escapeHTML(experiment_metrics.description);")
text = replace(text, "'<a href=\"' + experiment_metrics.metrics_url", "'<a href=\"' + escapeHTML(experiment_metrics.metrics_url)")
for field in ('name', 'library.sample', 'library.library', 'library_description'):
    text = replace(text, "{data: '" + field + "'},", "{data: '" + field + "', render: function(value, type) { return type === 'display' ? escapeHTML(value) : value; }},")
text = replace(text, '        let tableMetrics = JSON.parse(JSON.stringify(configuration.metrics));\n\n        for (let table of querySelectorAll(\'table.data\')) {', '        for (let table of querySelectorAll(\'table.data\')) {\n            let tableMetrics = JSON.parse(JSON.stringify(configuration.metrics));')
text = replace(text, "'<span data-hovertext=\"' + experiment.library.description + '\">' + value + '</span>'", "'<span data-hovertext=\"' + escapeHTML(experiment.library.description) + '\">' + escapeHTML(value) + '</span>'")
text = replace(text, 'setAttribute(experiment, key, value);', 'setAttribute(experiment, key, escapeHTML(value));')
text = replace(text, 'legendItemLabel.innerHTML = sampleID;', 'legendItemLabel.textContent = sampleID;')
text = replace(text, "document.getElementById('description').innerHTML = configuration.description;", "document.getElementById('description').textContent = configuration.description;")
text = replace(text, 'fls.innerHTML = configuration.fragment_length_reference.source;', 'fls.textContent = configuration.fragment_length_reference.source;')
text = replace(text, "'legendItems': {},\n            'plotItems': {}", "'legendItems': Object.create(null),\n            'plotItems': Object.create(null)")
text = replace(text, 'series: {},', 'series: Object.create(null),', text.count('series: {},'))
# Export layout only: keep plotted data/coordinates intact and preserve label text.
text = replace(text, 'cloneHeight += yTranslate + titleHeight;', 'cloneHeight += titleHeight;')
start = text.index('        let maxSampleLength = ', text.index('    function copyPlotForExport'))
end = text.index('\n        d3Clone\n            .insert(\'rect\'', start)
text = text[:start] + '''        let measure = document.createElement('canvas').getContext('2d');
        measure.font = '12px sans-serif';
        let availableWidth = Math.max(1, cloneWidth - 40);
        let names = legendItems.map(function(item) { return item.getAttribute('data-sample'); });
        let longestWidth = names.reduce(function(width, name) {
            return Math.max(width, measure.measureText(name).width + 20);
        }, 1);
        let columns = Math.max(1, Math.floor(availableWidth / longestWidth));
        let cellWidth = availableWidth / columns;
        let labels = names.map(function(name) {
            let lines = [], line = '';
            for (let character of Array.from(name)) {
                if (line && measure.measureText(line + character).width > cellWidth - 10) {
                    lines.push(line);
                    line = '';
                }
                line += character;
            }
            lines.push(line);
            return lines;
        });
        let plotHeight = cloneHeight;
        let legendHeight = 0;
        for (let row = 0; row < labels.length; row += columns) {
            legendHeight += 16 * Math.max(...labels.slice(row, row + columns).map(function(lines) { return lines.length; }));
        }
        cloneHeight += legendHeight + (labels.length ? 20 : 0);
''' + text[end:]
start = text.index('        let legendItemIndex = 0;', text.index('    function copyPlotForExport'))
end = text.index('        return clone;', start)
text = text[:start] + '''        let rowY = plotHeight + 16;
        for (let row = 0; row < labels.length; row += columns) {
            let rowHeight = 0;
            labels.slice(row, row + columns).forEach(function(lines, column) {
                let label = d3Clone.append('text')
                    .attr('class', 'label')
                    .attr('fill', colorFunction(names[row + column]))
                    .attr('font-family', 'sans-serif')
                    .attr('xml:space', 'preserve')
                    .style('font-size', '12px');
                lines.forEach(function(line, index) {
                    label.append('tspan')
                        .attr('x', 20 + column * cellWidth)
                        .attr('y', rowY + index * 16)
                        .text(line);
                });
                rowHeight = Math.max(rowHeight, lines.length * 16);
            });
            rowY += rowHeight;
        }
''' + text[end:]
text = replace(text, '''                let svgBox = svgElement.getBBox();
                let svgWidth = svgBox.width;
                let svgHeight = svgBox.height;
                canvas.width = svgWidth * 4;
                canvas.height = (svgHeight * 1.25) * 4;''', '''                // Scale the completed export uniformly, including title and legend.
                canvas.width = Number(copy.getAttribute('width')) * 4;
                canvas.height = Number(copy.getAttribute('height')) * 4;''', 2)
path.write_text(text)
diffs.extend(difflib.unified_diff(original.splitlines(True), text.splitlines(True), fromfile='a/src/web/js/ataqv.js', tofile='b/src/web/js/ataqv.js'))
destination.write_text(''.join(diffs))
