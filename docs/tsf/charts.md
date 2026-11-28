# TSF report charts: reduction and gaps

Applies to the time-series charts of `src/panos_toolbox/tsf/report_template.py`
(`makeChart`): the correlation chart, the metric panels and CPU load by group of the
Dataplane Analysis tab, and Management plane. The histogram and bar charts of the POW tab are not time series and
are unchanged.

## Before

- **No downsampling.** Every sample of a series was written to one SVG `polyline`
  (`points=` with one `x,y` pair per sample). A long series therefore produced tens of
  thousands of points per line; the browser rasterised them all and the peaks were only
  visible by accident of overdraw.
- **Dots** (`circle`) were added only when a series had 80 samples or fewer.
- **Gaps were bridged.** The polyline joined any two consecutive samples, however far
  apart (rotated files with a hole in between, a reboot, a TSF taken days later). A
  straight segment crossed the hole as if data existed there.
- **Missing values were dropped, not drawn.** The series builders (`mainSeries`,
  `groupSeries`, `renderDph`, `renderMp`) filtered out every `null`/`undefined` value
  before drawing, so the neighbours of a missing sample were joined by a line. A missing
  value was never drawn as 0, but it was invisible. (No Python builder turns `None` into
  0 for a chart; nothing to fix there.)
- **Zoom** (`setRange`) filters the series by the selected range in the builders and
  re-draws the whole chart; there was no reduction to redo.
- **Hover** looked for the nearest sample among all points; the stats table used all the
  points of the series in the visible range.

## After

- **Reduction by blocks that preserves the extremes** (`reduceMinMax`). When a run of
  samples has more than `CH.REDUCE_FACTOR` (2) points per plot pixel, the visible range is
  split into blocks of `CH.PX_PER_BLOCK` (2) pixels. For each block the lowest and the
  highest sample are kept, plus always the first and the last sample of the run, in time
  order. Peaks stay visible at wide zoom. On zoom the chart is drawn again from the
  samples of the selected range only, so the reduction is redone for that range.
- **Gap breaking** (`splitGaps`). The median distance between consecutive real samples of
  the series is computed. The line is broken (a new path segment starts) when two
  consecutive samples are further apart than `GAP_FACTOR` (3) times the median, clamped
  to `GAP_MIN_MS` (60 s: never broken under it) and `GAP_MAX_MS` (6 h: always broken above
  it). A sample with no neighbour in its run is drawn as a dot, and so is a run narrower
  than 3 pixels (at its highest value).
- **Missing values** are kept in the series as `null` and end the run: the line is
  interrupted, never drawn to 0, never joined across. They are not counted in the stats
  and do not take part in the median or in the vertical scale.
- **Real samples everywhere else.** Hover uses the nearest real (non-missing) sample, and
  the stats tables (samples, min, avg, max, time of maximum) use all the real samples of
  the visible range, not the reduced ones.
- **Tunables** are the constants in the `CH` object at the top of the chart helpers
  (marked `CHART-HELPERS-BEGIN`/`END` in the template). The helpers are pure functions
  (`medianInterval`, `splitGaps`, `reduceMinMax`, `chartRuns`, `realPts`) and are tested
  with node in `tests/test_tsf_charts.py`.
- The hover of the charts is built with text nodes (`fillTip`).
- Help: the `chart`, `cpu` and `mpchart` entries in `report_help.py` describe
  the behaviour.

## Dataplane Analysis tab

From top to bottom: the Dataplane health block (summary per DP and findings, `#dphblock`, hidden
without health data), a sticky toolbar (`.dpbar`: reset zoom, finding and commit markers, reset
layout, hidden panels), the **Correlation** chart and the panels (`#dpgrid`). The former Metric
selector and the separate CPU load by group tab no longer exist.

**Panels** (`initDpa` in `JS_DPA`): one chart per metric of `METRICS` (markup generated from
`METRIC_PANELS`, one state object per panel in `mpanels`), `heat` (CPU per core heatmap and raw
tables), `groups` (CPU load by group) and `table` (samples table). Only panels with data are
created. Open at first: `kbps`, `sess`, `heat`, `hpkt`, `table`. Reorder, half or full width,
hide and the saved layout come from `common/report_widgets.py` (`panelBoard`), shared with the
runtime report. Hidden panels are not drawn.

**Correlation** (`dpCatalog`, `drawCorr`): any series of the report (traffic and sessions per DP,
packet buffer kinds, busiest core, each core, CPU per group, management plane memory, CPU and
Res+Swap of the processes in `mp.proc_series`), chosen with the shared `seriesPicker`. Each series
keeps its own timestamps. By default each is scaled to its own maximum over the whole period;
the legend, hover and stats table give real values. With `nearest` the hover lists, for each
series, the sample closest to the pointer within 1.5 median intervals (at least 1/200 of the
range).

**Start at the first capture.** The per-second and per-minute tables reach back before the first
capture; `captureStart` (the first sample or capture time) cuts those values from the grids and
series of the charts (`gridFrom`, `pointsFrom`), so also from the heatmap, stats and correlation.
When first and last capture are less than a minute apart nothing is cut. Summary, findings and raw
tables are computed on all values.

**Shared time window, cursor and markers.** All charts of the tab use `dpDomain()` (every dp-monitor
sample and every reconstructed health time from the first capture) and the zoom range `state.range`; double click resets.
Each chart registers its cursor line in `CURSORS`, so hovering one marks the time on all of them.
`dpMarks()` builds the markers: peak time of each dataplane health flag, start of the longest run of
each `PROC_CPU` flag, memory peak of the `MP_MEMORY*` flags, start of the commit windows and commit
jobs. Kernel events have no UTC offset and are not marked.

**Browser storage.** Layout, marker boxes, scale and chosen metrics are saved under
`panosToolbox.tsf.dataplane.v1` (every access guarded; without storage the defaults apply). Panels
a report does not have are kept in the saved layout. The Advanced box is still not remembered.

**Dataplane health metrics.** Packet buffer & descriptors is one chart for one DP, one line per
kind that has data (`hpkt`, `PKT_KINDS`); Busiest core (per-second / per-minute max) has one series
per DP; CPU per core (per-second / per-minute max / per-minute avg) draws one series per core of the
DP chosen in the panel, with All/None buttons. Session table utilization uses the per-second
`session` value of the resource monitor when the capture has it, else the target-dp reading. For
percentages ALL is the maximum across DPs.

**Timestamp reconstruction.** The section time T is when the command ran. The rows of the
per-minute table are newest first and each is a whole wall-clock minute: row i ends i
minutes before the last minute boundary at or before T (`dp_health.row_time_m`). Verified on
two real TSFs: the rows of two captures 10 minutes apart shift by exactly 10 (old row r ==
new row r+10 for 100% of the values, 46-67% for a shift of 9 or 11), and the last seconds
before T are not in row 0 (a peak of a per-second window appears in row 9 of the capture
10 minutes later, 84 of 84 cases on an 8-core device; a reading "ends at T - i minutes"
fits 87%). The per-second CPU table and the 15 per-second utilization values are assumed
to be newest first too: row i is the second T - i s (`dp_health.row_time_s`). This is
inferred from the per-minute table and cannot be verified from the file.

**Overlapping minutes.** A per-minute table covers 15 minutes and captures are about 10
minutes apart. Each capture carries `k0` (the whole-minute index of its row 0); the minute
of row i is `k0 - i`. `minuteGrid` keeps, for each (core, minute), the value of the most
recent capture (a missing `*` never replaces a real value), so every minute appears once
(the 48-core TSF: 2670 raw rows, 1785 distinct minutes). The per-second windows do not
overlap. The chart breaks the line between captures with the gap rule above.

**Data.** `evaluate_dp_health` adds `detail.by_dp[dp]` to the view: per capture (aligned
with `series.t`) flat row-major arrays of per-second CPU (`cs`), per-minute average
(`cma`) and maximum (`cmm`) over the cores of `cores[dp].ids`, plus `us` (per-second
session / packet buffer / descriptors, 15 values per capture), `um.pb_avg` and `k0`; a
missing value is `null` and a missing table is `null`. The pure helpers (`secondGrid`,
`minuteGrid`, `gridMax`, `mergeMax`, `sessionSeries`, `dphAvail`, between the
`DPH-HELPERS-BEGIN`/`END` markers) are tested with node in `tests/test_tsf_charts.py`.

**CPU per core heatmap** (`drawHeat` in `JS_PERCORE`): one SVG per DP in the DP filter of the
samples table, core on the vertical axis and time on the horizontal axis, with the left and right
margins of the line charts (they all take the same right margin when there is a heatmap) and the x
range of the tab (the zoom range, else `dpDomain()`), so they line up at full width.
The `Source` select picks a grid of `coreGrid`: per-minute max (`mm`, default),
per-minute average (`ma`) or per-second (`s`); only sources with data are listed. The range is
split into buckets of 2 px; `hmBucket` (a pure helper, tested with node) puts in each bucket
the maximum of the cells that overlap it, a cell lasting 60 s or 1 s filling every bucket it
covers, and a bucket with no cell stays empty (never 0). Cells at or above
`core_peak_minute_warn` (per-minute max) or `core_peak_warn` (per-second) get a dark outline.
The right column is the per-core peak in the visible range (`hmPeaks`). Row height is
6-16 px, plot height 160-520 px. Drag selects a range like the line charts; double-click resets.
The previous per-capture rows (per-second, per-minute max and average tables with their
reconstructed UTC times, built on first expansion) are in the collapsed `Raw tables per capture`.

## Layout and tab views

**Responsive layout.** The page is fluid from 1200 CSS px (`body{min-width:1200px}`; a 1920x1080
screen at 125% Windows scaling is about 1536 px) and its main column is capped at 3200 px.
`.panel` has `overflow-x:auto` and the `.scroll` boxes scroll on their own, so wide tables
(`white-space:nowrap`) scroll inside their panel and never the whole page. The charts take the
width of their container (at least 480 px).

**Normal and Advanced view.** The tab bar shows the Dataplane Analysis, Management plane and System health
tabs by default (`NORMAL_TABS` in `JS_TABS`). The `Advanced` checkbox at the right end of the bar
shows the other tabs, in this order: POW performance, Interface Errors, Source
coverage. The box is always unticked when the report opens; the choice is not stored. The device
identity (hostname, model, PAN-OS, uptime, capture time from `show system info`) is shown in the
report header, not in the Interface Errors tab. A report with no normal tab shows the advanced ones with the box ticked and disabled.
When the active tab gets hidden the first visible tab is opened, and the arrow keys cycle only
the visible tabs.
