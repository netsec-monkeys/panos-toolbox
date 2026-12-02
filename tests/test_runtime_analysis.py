from datetime import datetime, timezone
from types import SimpleNamespace

from runtime_synthetic import build_capture, iface_text

from panos_toolbox.runtime.analysis import (
    RT_THRESHOLDS,
    _cpu_heat,
    _delta,
    _pow,
    _throughput,
    analyze,
)
from panos_toolbox.runtime.store import Sample


def codes(blob):
    return {f["code"] for f in blob["findings"]}


def test_quiet_capture_has_series_and_no_alarm(tmp_path):
    blob = analyze(build_capture(tmp_path))
    m = blob["meta"]
    assert m["cycles"] == 4 and m["firewall"]["model"] == "PA-DEMO"
    assert m["firewall"]["hostname"] == "lab-fw" and m["generated_utc"]
    assert len(blob["session"]["series"]) == 4 and blob["session"]["series"][0]["util_pct"] == 25.0
    assert len(blob["load"]) == 4
    assert len(blob["resmon"]["series"]) == 4 and blob["resmon"]["last_groups"]
    assert blob["backlog"]["available"] and not blob["backlog"]["offenders"]
    assert blob["pbp"]["available"] and blob["pbp"]["latency"]
    assert not codes(blob) & {"BACKLOG_OFFENDER", "SESSION_UTIL", "PBP_ACTIVE",
                              "COUNTER_DROP_RATE", "INFLIGHT_LEFT_ON"}
    assert blob["thresholds"] == RT_THRESHOLDS


def test_pow_intervals_use_ac_differences(tmp_path):
    blob = analyze(build_capture(tmp_path))
    p = blob["pow"]
    assert len(p["intervals"]) == 3
    # avg per interval = delta ac-total-us / delta ac-count = 11 us for flow_fastpath
    assert p["groups"]["flow_fastpath"]["avg_us"] == [11.0, 11.0, 11.0]
    f = p["funcs"]["dfa_match"]
    assert (f["calls"], f["total_us"], f["max_avg"], f["mean_avg"]) == (9_000_000, 33_000_000, 3.67, 3.67)
    assert p["top_funcs"] == RT_THRESHOLDS["top_pow_funcs"]


def test_pow_single_sample_lists_accumulated_functions():
    head = "func max-us avg-us count total-us ac-max-us ac-avg-us ac-count ac-total-us"
    text = "\n".join([head.replace("group", "group", 1).replace("func", "group", 1),
                      "flow_np 1 1.0 1 1 1 1.0 1 1", "", head,
                      "a 9 1.0 1 1 70 2.0 10 20", "b 9 1.0 1 1 5 1.0 40 40", "idle 9 1.0 1 1 0 0.0 0 0"])
    out = _pow([SimpleNamespace(t="t1", text=text)], RT_THRESHOLDS)
    assert out["intervals"] == [] and list(out["funcs"]) == ["b", "a"]
    a = out["funcs"]["a"]
    assert (a["ac_total_us"], a["ac_avg_us"], a["ac_count"], a["ac_max_us"]) == (20, 2.0, 10, 70)
    assert a["total_us"] is None and a["calls"] is None and a["category"] == "other"
    assert out["groups"]["flow_np"]["info"]["ac_count"] == 1


def test_pow_rows_carry_accumulated_figures_and_flags():
    head = "func max-us avg-us count total-us ac-max-us ac-avg-us ac-count ac-total-us"
    group = head.replace("func", "group", 1) + "\nflow_np 1 1.0 1 1 1 1.0 1 1\n\n" + head

    def sample(k):  # the current avg-us is 10x the since-restart average: AVG_DRIFT
        return SimpleNamespace(t=f"t{k}", text="\n".join(
            [group, f"slow_fn 90 50.0 100 5000 90 5.0 {1000 * k} {5000 * k}"]))

    out = _pow([sample(1), sample(2)], RT_THRESHOLDS)
    f = out["funcs"]["slow_fn"]
    assert f["ac_count"] == 2000 and f["ac_total_us"] == 10000 and f["total_us"] == 5000
    assert "AVG_DRIFT" in {x["code"] for x in f["flags"]}


def test_pow_keeps_every_function_with_calls():
    head = "func max-us avg-us count total-us ac-max-us ac-avg-us ac-count ac-total-us"
    group = head.replace("func", "group", 1) + "\nflow_np 1 1.0 1 1 1 1.0 1 1\n\n" + head

    def sample(k):
        rows = [f"f{i:02d} 9 1.0 1 1 9 1.0 {100 * k} {100 * k * (i + 1)}" for i in range(30)]
        rows.append("idle 9 1.0 1 1 9 1.0 5 50")  # accumulated only: listed, no capture time
        return SimpleNamespace(t=f"t{k}", text="\n".join([group, *rows]))

    out = _pow([sample(1), sample(2), sample(3)], {**RT_THRESHOLDS, "top_pow_funcs": 3})
    assert list(out["funcs"]) == [f"f{i:02d}" for i in range(29, -1, -1)] + ["idle"]
    assert out["funcs"]["f29"]["total_us"] == 6000 and out["top_funcs"] == 3
    assert out["funcs"]["idle"]["total_us"] == 0 and out["funcs"]["idle"]["ac_total_us"] == 50


def test_delta_aggregation_and_late_counter(tmp_path):
    blob = analyze(build_capture(tmp_path))
    d = blob["delta"]
    names = {c["name"]: c for c in d["counters"]}
    assert names["pkt_demo_recv"]["samples"] == 4
    assert names["late_demo_counter"]["first_seen"] == 2 and names["late_demo_counter"]["samples"] == 1
    assert d["top"]["series"]["pkt_demo_recv"] == [200, 200, 200, 200]


def test_offender_special_tag_and_details(tmp_path):
    blob = analyze(build_capture(tmp_path, ("offender",)))
    off = blob["backlog"]["offenders"]
    assert [o["id"] for o in off] == ["4711"] and "Session 4711" in off[0]["detail"]
    assert {"BACKLOG_OFFENDER", "BACKLOG_HIGH"} <= codes(blob)
    blob = analyze(build_capture(tmp_path / "s", ("special",)))
    assert not blob["backlog"]["offenders"]
    assert blob["backlog"]["special_tags"][0]["name"] == "pktlog_forwarding"
    assert "BACKLOG_SPECIAL_TAG" in codes(blob) and "BACKLOG_OFFENDER" not in codes(blob)


def test_alarms(tmp_path):
    blob = analyze(build_capture(tmp_path, ("sessions", "cps", "drops", "pbp-active", "foreign")))
    c = codes(blob)
    assert {"SESSION_UTIL", "CPS_SPIKE", "COUNTER_DROP_RATE", "PBP_ACTIVE", "PBP_CONGESTION",
            "DELTA_FOREIGN_SAMPLER"} <= c
    assert blob["pbp"]["entries"]
    levels = {f["code"]: f["level"] for f in blob["findings"]}
    assert levels["COUNTER_DROP_RATE"] == "critical" and levels["SESSION_UTIL"] == "critical"


def test_unavailable_backlog(tmp_path):
    blob = analyze(build_capture(tmp_path, ("no-backlog",)))
    assert not blob["backlog"]["available"]
    assert any(f["code"] == "CMD_NOT_AVAILABLE" and "ingress-backlogs" in f["title"]
               for f in blob["findings"])


def test_capture_log_and_findings_sorted(tmp_path):
    blob = analyze(build_capture(tmp_path, ("sessions",)))
    assert len(blob["capture"]["cycles"]) == 4
    slugs = {c["slug"] for c in blob["capture"]["commands"]}
    assert {"pow", "delta", "ingress_backlogs", "pbp"} <= slugs
    order = {"critical": 0, "warning": 1, "info": 2}
    lv = [order[f["level"]] for f in blob["findings"]]
    assert lv == sorted(lv)


def test_broken_capture_does_not_crash(tmp_path):
    root = build_capture(tmp_path)
    (root / "manifest.json").unlink()
    blob = analyze(root)
    assert blob["meta"]["has_manifest"] is False and blob["meta"]["cycles"] == 4


# ---------------------------------------------------------------- foreign delta samples

def test_foreign_delta_sample_is_left_out_of_statistics_by_default(tmp_path):
    blob = analyze(build_capture(tmp_path, ("foreign", "drops")))
    d = blob["delta"]
    foreign = [i for i, x in enumerate(d["samples"]) if x["foreign"]]
    assert len(foreign) == 1 and d["excluded"] == 1 and d["valid"] == len(d["samples"]) - 1
    assert d["mode"]["effective"] == "exclude" and d["samples"][foreign[0]]["used"] is False
    top = d["top"]
    assert top["used"][foreign[0]] is False and top["foreign"][foreign[0]] is True
    assert top["series"]["flow_demo_drop"][foreign[0]] == 1500  # kept raw for the page toggle
    c = next(x for x in d["counters"] if x["name"] == "flow_demo_drop")
    assert c["samples"] == d["valid"] and c["mean_rate"] == 1500.0
    assert "DELTA_FOREIGN_SAMPLER" in codes(blob)


def _drop(blob):
    return next(x for x in blob["delta"]["counters"] if x["name"] == "flow_demo_drop")


def test_foreign_modes_include_and_rescale(tmp_path):
    folder = build_capture(tmp_path, ("foreign", "drops"))
    ex = analyze(folder, foreign_mode="exclude")
    inc = analyze(folder, foreign_mode="include")
    res = analyze(folder, foreign_mode="rescale")
    n = len(ex["delta"]["samples"])
    assert inc["delta"]["valid"] == n and res["delta"]["valid"] == n
    s = next(x for x in res["delta"]["samples"] if x["foreign"])
    assert s["local_gap"] == 30.0 and s["elapsed"] == 17.4 and abs(s["scale"] - 30 / 17.4) < 1e-3
    base, raw = _drop(ex)["sum_value"], _drop(inc)["sum_value"]
    held = 45000  # the synthetic delta holds the same count in every sample
    assert raw == base + held
    assert _drop(res)["sum_value"] == base + round(held * s["scale"])  # scaled to the full gap
    assert _drop(inc)["max_rate"] == _drop(res)["max_rate"] == 1500  # per second: unchanged


def test_auto_rescales_when_too_few_clean_samples_are_left():
    th = dict(RT_THRESHOLDS)
    def mk(i, el, foreign):
        text = (f"Global counters:\nElapsed time since last sampling: {el:.3f} seconds\n\n"
                "name value rate severity category aspect description\n" + "-" * 80 + "\n"
                f"c_demo {round(el * 100)} 100 info packet pktproc Demo\n" + "-" * 80
                + "\nTotal counters shown: 1\n")
        attrs = {"foreign_sampler": "1", "local_gap": "10.000"} if foreign else {}
        return Sample(i, f"2026-01-01T00:00:{i * 10:02d}.000Z", 0.1, True, text, attrs)

    # 4 samples, 3 foreign: 1 clean sample is below foreign_min_valid -> rescale
    samples = [mk(0, 10.0, False), mk(1, 5.0, True), mk(2, 2.5, True), mk(3, 0.5, True)]
    d = _delta(samples, th)
    assert d["mode"]["effective"] == "rescale" and "only 1 of 4" in d["mode"]["reason"]
    used = [x["used"] for x in d["samples"]]
    assert used == [True, True, True, False]  # x20 is above foreign_scale_max: too little data
    c = d["counters"][0]
    assert c["sum_value"] == 1000 + 1000 + 1000  # 500 x2 + 250 x4: each scaled to a 10 s gap
    assert c["samples"] == 3 and c["mean_rate"] == 100.0
    # explicit exclude is honoured even then: nothing but the clean sample is left
    assert _delta(samples, th, "exclude")["valid"] == 1


def test_counter_only_in_a_foreign_sample_is_not_listed(tmp_path):
    text = ("Global counters:\nElapsed time since last sampling: 1.000 seconds\n\n"
            "name value rate severity category aspect description\n" + "-" * 80 + "\n"
            "only_here 10 10 info packet pktproc Demo\n" + "-" * 80 + "\nTotal counters shown: 1\n")
    s = Sample(1, "2026-01-01T00:00:00.000Z", 0.1, True, text, {"foreign_sampler": "1"})
    d = _delta([s], dict(RT_THRESHOLDS), "exclude")
    assert d["counters"] == [] and d["excluded"] == 1 and d["valid"] == 0


# ---------------------------------------------------------------- throughput

def test_throughput_total_and_per_interface(tmp_path):
    blob = analyze(build_capture(tmp_path, ("iface",)))
    tp = blob["throughput"]
    assert tp["available"] and len(tp["t"]) > 5
    e1 = tp["interfaces"]["ethernet1/1"]
    assert all(abs(v - 1e6) < 1e4 for v in e1["rx_bps"] if v is not None)
    assert all(abs(v - 2e6) < 1e4 for v in e1["tx_bps"] if v is not None)
    sub = tp["interfaces"]["ethernet1/1.7"]
    assert all(abs(v - 0.5e6) < 1e4 for v in sub["rx_bps"] if v is not None)
    assert "ethernet1/2" not in tp["interfaces"] and tp["skipped_idle"] == 1  # unconfigured, idle
    # the total counts the physical ports once (not the sub-interface)
    assert all(abs(v - 1e6) < 1e4 for v in tp["total"]["rx_bps"] if v is not None)
    assert all(abs(v - 2e6) < 1e4 for v in tp["total"]["tx_bps"] if v is not None)
    assert not any(f["code"] == "CMD_NOT_AVAILABLE" for f in blob["findings"])


def test_counter_going_backwards_is_a_gap():
    ts = [("2026-01-01T00:00:00.000Z", 100), ("2026-01-01T00:00:10.000Z", 110),
          ("2026-01-01T00:00:20.000Z", 5), ("2026-01-01T00:00:30.000Z", 15)]  # reset at #3
    samples = [Sample(i, t, 0.2, True, iface_text(now)) for i, (t, now) in enumerate(ts, 1)]
    tp = _throughput(samples, {})
    rx = tp["interfaces"]["ethernet1/1"]["rx_bps"]
    assert rx[0] and rx[1] is None and rx[2] and tp["resets"] >= 1
    assert tp["total"]["rx_bps"][1] is None


def test_throughput_absent_without_the_command(tmp_path):
    blob = analyze(build_capture(tmp_path))
    assert blob["throughput"]["available"] is False
    assert not any(f["code"] == "CMD_NOT_AVAILABLE" and "interface" in f["title"]
                   for f in blob["findings"])


# ---------------------------------------------------------------- CPU heatmap

def _window(t_sec, cores, length=60):
    """A per-second resource-monitor text: row i (newest first) holds the value of second
    ``t_sec - i`` for each core; the value of core c at second s is ``(s * (c + 3)) % 97``."""
    rows = []
    for i in range(length):
        sec = t_sec - i
        rows.append("       " + "   ".join("*" if c == 0 else str((sec * (c + 3)) % 97)
                                              for c in cores))
    return ("Resource monitoring sampling data (per second):\n\nCPU load (%) during last 60 "
            "seconds:\ncore   " + "   ".join(str(c) for c in cores) + "\n" + "\n".join(rows)
            + "\n")


def test_cpu_heatmap_is_rebuilt_from_overlapping_windows():
    base = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    cores = [0, 1, 2]
    # true sampling seconds every 10 s; the local clock stamps jitter by up to two seconds
    true = [1000, 1010, 1020, 1030, 1040]
    jitter = [0, 1.2, -0.8, 2.0, -1.1]
    samples = []
    for n, (ts, j) in enumerate(zip(true, jitter), 1):
        stamp = datetime.fromtimestamp(base + ts + j, timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        samples.append(Sample(n, stamp, 0.2, True, _window(ts, cores)))
    h = _cpu_heat(samples)
    assert h["cores"] == [1, 2] and h["unmeasured"] == [0]  # core 0 is '*' everywhere
    # the 59 older seconds of the first window precede the capture and are left out
    assert h["step_s"] == 1 and len(h["cells"]["1"]) == 40
    assert h["t0_ms"] == (base + 1000) * 1000
    first_second = 1001
    for core in (1, 2):
        for j, v in enumerate(h["cells"][str(core)]):
            sec = first_second + j
            assert v == (sec * (core + 3)) % 97, (core, j)


def test_cpu_heatmap_gap_between_windows_stays_empty():
    base = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    samples = []
    for n, ts in enumerate((1000, 1010, 1110), 1):  # 100 s apart: 40 s are not covered
        stamp = datetime.fromtimestamp(base + ts, timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        samples.append(Sample(n, stamp, 0.0, True, _window(ts, [1])))
    row = _cpu_heat(samples)["cells"]["1"]
    assert len(row) == 110 and row[10:50].count(None) == 40
    assert _cpu_heat([]) is None


def test_cpu_heatmap_starts_at_the_capture_start():
    def stamp(ts, fraction=True):
        d = datetime.fromtimestamp(ts, timezone.utc)
        return d.strftime("%Y-%m-%dT%H:%M:%S") + (".000Z" if fraction else "Z")

    base = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    samples = [Sample(n, stamp(base + ts), 0.0, True, _window(ts, [1]))
               for n, ts in enumerate((1000, 1010), 1)]
    # the manifest start (no fraction) wins over the first sample
    h = _cpu_heat(samples, stamp(base + 990, False))
    assert h["t0_ms"] == (base + 990) * 1000 and len(h["cells"]["1"]) == 20
    # with a single sample there is no capture period: its history is all there is
    assert len(_cpu_heat(samples[:1], stamp(base + 1000, False))["cells"]["1"]) == 60


def test_foreign_samples_option_on_the_command_line(tmp_path):
    from panos_toolbox.runtime import analyzer
    folder = build_capture(tmp_path, ("foreign", "drops"))
    for mode in ("exclude", "include", "rescale", "auto"):
        assert analyzer.main([str(folder), "-o", str(tmp_path / mode),
                              "--foreign-samples", mode]) == 0
        page = next((tmp_path / mode).glob("*_runtime.html")).read_text(encoding="utf-8")
        assert f'"requested":"{mode}"' in page
    import pytest
    with pytest.raises(SystemExit):
        analyzer.main([str(folder), "--foreign-samples", "bogus"])


def test_pow_hist_from_pow_all_sample():
    head = "func max-us avg-us count total-us ac-max-us ac-avg-us ac-count ac-total-us"
    tables = "\n".join([head.replace("func", "group", 1), "flow_np 1 1.0 1 1 1 1.0 1 1", "", head,
                        "a 9 1.0 1 1 9 1.0 10 20"])
    bins = ["col avg-ticks avg-us count total-us"] + [f"{i} 10 {u}.0 {c} {u * c}" for i, (u, c) in
                                                      enumerate([(10, 5000), (200000, 1)])]
    text = "\n".join([tables, "", "a (func)", *bins])
    out = _pow([SimpleNamespace(t="t1", text=tables)], RT_THRESHOLDS, [SimpleNamespace(t="t2", text=text)])
    rows = out["hist"]["rows"]
    assert out["hist"]["t"] == "t2" and [h["name"] for h in rows] == ["a"] and rows[0]["count"] == 5001
    assert "TAIL" in {f["code"] for f in rows[0]["flags"]}
    assert any("long tail" in b["text"] for b in out["banner"])
    assert _pow([SimpleNamespace(t="t1", text=tables)], RT_THRESHOLDS)["hist"]["rows"] == []


def test_pow_all_capture_end_to_end(tmp_path):
    blob = analyze(build_capture(tmp_path, scenario=("pow-all",)))
    rows = {h["name"]: h for h in blob["pow"]["hist"]["rows"]}
    assert set(rows) == {"dfa_match", "aho_scan"}
    assert "TAIL" in {f["code"] for f in rows["aho_scan"]["flags"]} and not rows["dfa_match"]["flags"]
