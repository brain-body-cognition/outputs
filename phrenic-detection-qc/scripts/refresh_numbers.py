#!/usr/bin/env python3
"""Refresh _variables.yml, publication tables, and clean publication figures from benchmark outputs.

Run this script whenever a new frozen phrenic benchmark pass finishes, then re-render:
    python scripts/refresh_numbers.py && quarto render paper.qmd --to typst
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from PIL import Image

WP_DIR = Path(__file__).resolve().parents[1]
LAB_ROOT = WP_DIR.parents[1]
LOCAL_BENCH = LAB_ROOT / "results" / "local_detector_benchmark"
PHRENIC_FIGS = Path("/Users/sl/projects/phrenic/docs/figures")


def _latest_phase2_dir() -> Path:
    candidates = sorted(
        (LAB_ROOT / "results").glob("phase2_frozen_*"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("No phase2_frozen_* directory found under results/")
    return candidates[0]


def _fmt(v: float | None, pat: str = "{:.3f}", dash: str = "—") -> str:
    if v is None or (isinstance(v, (float, np.floating)) and not np.isfinite(v)):
        return dash
    return pat.format(float(v))


def build_matched_rows(bench: dict) -> list[dict]:
    """Build strictly apples-to-apples benchmark rows directly from benchmark_summary.json."""
    b_cap = bench["capnobase"]
    b_bid = bench["bidmc"]
    b_cn = bench["cpap"]["0cmH2O_norm"]
    b_cd = bench["cpap"]["0cmH2O_deep"]
    b_cp = bench["cpap"]["0cmH2O_pant"]
    b_pp = bench["peep_dev"]
    b_sz = bench["szymanski"]
    sz_c = b_sz["saved_comparators"]

    return [
        {
            "label": "CapnoBase CO2, exhalation (n = 42, ±500 ms)",
            "short": "CapnoBase CO2, exhalation (n = 42)",
            "phrenic": float(b_cap["exp_mean_f1"]),
            "err_ms": float(b_cap["exp_med_err_ms"]),
            "cov": float(b_cap["hdi_exp_holdout"]["coverage"]),
            "live": True,
            "comparators": {},
        },
        {
            "label": "CapnoBase CO2, inhalation (n = 42, ±500 ms)",
            "short": "CapnoBase CO2, inhalation (n = 42)",
            "phrenic": float(b_cap["inh_mean_f1"]),
            "err_ms": float(b_cap["inh_med_err_ms"]),
            "cov": float(b_cap["hdi_inh_holdout"]["coverage"]),
            "live": True,
            "comparators": {},
        },
        {
            "label": "BIDMC ICU impedance (n = 46, ±500 ms)",
            "short": "BIDMC ICU impedance (n = 46)",
            "phrenic": float(b_bid["participant_mean_f1"]),
            "err_ms": float(b_bid["participant_median_error_ms"]),
            "cov": float(b_bid["hdi_holdout"]["coverage"]),
            "live": True,
            "comparators": {
                "neuroresp": float(b_bid["competitors"]["neuroresp"]),
                "NK2-Khodadad": float(b_bid["competitors"]["nk2_khodadad2018"]),
                "Physio": float(b_bid["competitors"]["physio"]),
            },
        },
        {
            "label": "CPAP normal, dual tapes (n = 29, ±750 ms)",
            "short": "CPAP normal, dual tapes (n = 29)",
            "phrenic": float(b_cn["phrenic_fused"]["mean_f1"]),
            "err_ms": float(b_cn["phrenic_fused"]["med_err_ms"]),
            "cov": float(b_cn["hdi_holdout"]["coverage"]),
            "live": True,
            "comparators": {
                "NK2-BioSPPy": float(b_cn["nk2_biosppy_abd"]["mean_f1"]),
                "neuroresp": float(b_cn["neuroresp_abd"]["mean_f1"]),
                "NK2-Khodadad": float(b_cn["nk2_khodadad2018_abd"]["mean_f1"]),
                "Physio": float(b_cn["physio_abd"]["mean_f1"]),
            },
        },
        {
            "label": "CPAP deep, dual tapes (n = 24, ±750 ms)",
            "short": "CPAP deep, dual tapes (n = 24)",
            "phrenic": float(b_cd["phrenic_fused"]["mean_f1"]),
            "err_ms": float(b_cd["phrenic_fused"]["med_err_ms"]),
            "cov": float(b_cd["hdi_holdout"]["coverage"]),
            "live": True,
            "comparators": {
                "NK2-Khodadad": float(b_cd["nk2_khodadad2018_abd"]["mean_f1"]),
                "NK2-BioSPPy": float(b_cd["nk2_biosppy_abd"]["mean_f1"]),
                "Physio": float(b_cd["physio_abd"]["mean_f1"]),
                "neuroresp": float(b_cd["neuroresp_abd"]["mean_f1"]),
            },
        },
        {
            "label": "CPAP panting, dual tapes (n = 30, ±400 ms)",
            "short": "CPAP panting, dual tapes (n = 30)",
            "phrenic": float(b_cp["phrenic_fused"]["mean_f1"]),
            "err_ms": float(b_cp["phrenic_fused"]["med_err_ms"]),
            "cov": None,
            "live": True,
            "comparators": {
                "Physio": float(b_cp["physio_abd"]["mean_f1"]),
                "NK2-Khodadad": float(b_cp["nk2_khodadad2018_abd"]["mean_f1"]),
                "neuroresp": float(b_cp["neuroresp_abd"]["mean_f1"]),
                "NK2-BioSPPy": float(b_cp["nk2_biosppy_abd"]["mean_f1"]),
            },
        },
        {
            "label": "PEEP stepped, dual tapes (n = 39, ±750 ms)",
            "short": "PEEP stepped, dual tapes (n = 39)",
            "phrenic": float(b_pp["phrenic_fused"]["mean_f1"]),
            "err_ms": float(b_pp["phrenic_fused"]["med_err_ms"]),
            "cov": float(b_pp["hdi_holdout"]["coverage"]),
            "live": True,
            "comparators": {
                "NK2-BioSPPy": float(b_pp["nk2_biosppy_abd"]["mean_f1"]),
                "neuroresp": float(b_pp["neuroresp_abd"]["mean_f1"]),
                "NK2-Khodadad": float(b_pp["nk2_khodadad2018_abd"]["mean_f1"]),
                "Physio": float(b_pp["physio_abd"]["mean_f1"]),
            },
        },
        {
            "label": "Szymański 10 Hz belt, inhale (12 runs, ±500 ms)†",
            "short": "Szymański 10 Hz belt, inhale (n = 12)†",
            "phrenic": float(b_sz["phrenic_insp_f1"]),
            "err_ms": float(b_sz["phrenic_insp_med_err_ms"]),
            "cov": float(b_sz["hdi_all"]["coverage"]),
            "live": False,
            "comparators": {
                "ResPy": float(sz_c["respy"]["insp_f1"]),
                "NK2-Khodadad": float(sz_c["neurokit2"]["insp_f1"]),
                "Physio": float(sz_c["physio"]["insp_f1"]),
                "BreathMetrics": float(sz_c["breathmetrics"]["insp_f1"]),
            },
        },
        {
            "label": "Szymański 10 Hz belt, exhale (12 runs, ±500 ms)†",
            "short": "Szymański 10 Hz belt, exhale (n = 12)†",
            "phrenic": float(b_sz["phrenic_exp_f1"]),
            "err_ms": float(b_sz["phrenic_exp_med_err_ms"]),
            "cov": None,
            "live": False,
            "comparators": {
                "NK2-Khodadad": float(sz_c["neurokit2"]["exp_f1"]),
                "ResPy": float(sz_c["respy"]["exp_f1"]),
                "BreathMetrics": float(sz_c["breathmetrics"]["exp_f1"]),
                "Physio": float(sz_c["physio"]["exp_f1"]),
            },
        },
    ]


def build_scorecard_figure(rows: list[dict], out_path: Path) -> None:
    """Clean publication-mode cross-modality F1 scorecard using strictly matched comparators."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
    })
    fig, ax = plt.subplots(figsize=(8.8, 4.7), facecolor="white")
    ax.set_facecolor("white")
    y_pos = np.arange(len(rows))[::-1]

    comp_styles = {
        "NK2-Khodadad": ("#7c3aed", "^", 48),
        "NK2-BioSPPy": ("#a855f7", "h", 46),
        "Physio": ("#64748b", "P", 50),
        "neuroresp": ("#16a34a", "v", 46),
        "ResPy": ("#db2777", "D", 42),
        "BreathMetrics": ("#ea580c", "s", 44),
    }

    for y, r in zip(y_pos, rows):
        vals = [r["phrenic"]] + list(r["comparators"].values())
        if len(vals) > 1:
            ax.plot([min(vals), max(vals)], [y, y], color="#cbd5e1", lw=1.8, zorder=1)

    seen: set[str] = set()
    for y, r in zip(y_pos, rows):
        for cname, val in r["comparators"].items():
            col, mk, sz = comp_styles[cname]
            lbl = cname if cname not in seen else None
            seen.add(cname)
            ax.scatter(val, y, color=col, marker=mk, s=sz, label=lbl, zorder=3, edgecolors="white", linewidths=0.4)

    ax.scatter([r["phrenic"] for r in rows], y_pos, color="#0284c7", marker="o", s=70, label="phrenic v0.7", zorder=5, edgecolors="white", linewidths=0.6)
    for y, r in zip(y_pos, rows):
        ax.text(r["phrenic"], y + 0.25, f"{r['phrenic']:.3f}", ha="center", va="bottom", fontsize=7.8, weight="bold", color="#0369a1")

    ax.set_yticks(y_pos)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=8.1, color="#0f172a")
    ax.set_xlim(0.0, 1.06)
    ax.set_ylim(-0.7, len(rows) - 0.15)
    ax.set_xlabel("Breath / onset detection F1 score", fontsize=9.0, color="#1e293b")
    ax.grid(True, axis="x", color="#e2e8f0", lw=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8.2, colors="#334155")
    ax.legend(loc="lower left", ncol=3, fontsize=7.4, frameon=True, facecolor="white", edgecolor="#cbd5e1")
    fig.tight_layout()
    fig.savefig(out_path, dpi=220, facecolor="white")
    plt.close(fig)


def build_calibration_figure(bench: dict, out_path: Path) -> None:
    """Clean publication-mode 2-panel timing-interval calibration figure (no outer title/note)."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
    })
    ecg_n_acc = int(bench["bidmc"]["standalone_ecg"]["statuses"]["timing_and_rate"]) + int(bench["bidmc"]["standalone_ecg"]["statuses"]["rate_only"])
    bars = [
        ("CapnoBase CO2 exp (holdout)", bench["capnobase"]["hdi_exp_holdout"]["coverage"], bench["capnobase"]["hdi_exp_holdout"]["med_hw_ms"], "#0284c7"),
        ("CapnoBase CO2 inh (holdout)", bench["capnobase"]["hdi_inh_holdout"]["coverage"], bench["capnobase"]["hdi_inh_holdout"]["med_hw_ms"], "#0ea5e9"),
        ("BIDMC ICU impedance (holdout)", bench["bidmc"]["hdi_holdout"]["coverage"], bench["bidmc"]["hdi_holdout"]["med_hw_ms"], "#0f766e"),
        ("CPAP rotary tapes (holdout)", bench["cpap"]["hdi_holdout"]["coverage"], bench["cpap"]["hdi_holdout"]["med_hw_ms"], "#16a34a"),
        ("PEEP stepped tapes (holdout)", bench["peep_dev"]["hdi_holdout"]["coverage"], bench["peep_dev"]["hdi_holdout"]["med_hw_ms"], "#d97706"),
        ("Szymański 10 Hz belt (all 12)", bench["szymanski"]["hdi_all"]["coverage"], bench["szymanski"]["hdi_all"]["med_hw_ms"], "#dc2626"),
        (f"BIDMC ECG rate (n={ecg_n_acc}/53)", bench["bidmc"]["standalone_ecg"]["rate_hdi_cov"], None, "#7c3aed"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2), gridspec_kw={"width_ratios": [1.18, 1.0]}, facecolor="white")
    y = np.arange(len(bars))[::-1]
    covs = [100.0 * b[1] for b in bars]
    cols = [b[3] for b in bars]
    ax1.axvspan(85, 93, color="#cbd5e1", alpha=0.35, zorder=0, label="85–93% target band")
    ax1.axvline(90, color="#0f172a", ls="--", lw=1.0, zorder=2, label="Nominal 90%")
    ax1.barh(y, covs, color=cols, height=0.62, alpha=0.90, zorder=3)
    for yi, (_, cov, hw, _) in zip(y, bars):
        suffix = f" (±{hw:.0f} ms)" if hw is not None else f" (MAE {bench['bidmc']['standalone_ecg']['rate_mae_bpm']:.2f} bpm)"
        ax1.text(100.0 * cov + 1.5, yi, f"{100.0 * cov:.1f}%{suffix}", va="center", ha="left", fontsize=7.5, weight="bold", color="#0f172a")
    ax1.set_yticks(y)
    ax1.set_yticklabels([b[0] for b in bars], fontsize=7.9, color="#0f172a")
    ax1.set_xlim(0, 148)
    ax1.set_xlabel("Empirical 90% interval coverage (%)", fontsize=8.8, color="#1e293b")
    ax1.set_title("(a) Coverage by modality and reference", loc="left", fontsize=9.2, weight="bold", color="#0f172a", pad=18)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.005), ncol=2, fontsize=7.3, frameon=False)
    ax1.tick_params(labelsize=8.0, colors="#334155")

    curves = [
        ("BIDMC impedance", bench["bidmc"]["hdi_holdout"], "#0f766e", "o"),
        ("CPAP tapes", bench["cpap"]["hdi_holdout"], "#16a34a", "s"),
        ("PEEP tapes", bench["peep_dev"]["hdi_holdout"], "#d97706", "^"),
        ("CapnoBase CO2", bench["capnobase"]["hdi_exp_holdout"], "#0284c7", "D"),
    ]
    xs_max = 650.0
    for lbl, obj, col, mk in curves:
        bins = obj.get("bins", [])
        if not bins:
            continue
        xs = [b["hw_ms"] for b in bins]
        ys = [b["err_ms"] for b in bins]
        xs_max = max(xs_max, max(xs) * 1.08)
        rho = obj.get("spearman_rho", float("nan"))
        ax2.plot(xs, ys, color=col, marker=mk, lw=1.6, ms=5.0, label=f"{lbl} (ρ = {rho:+.2f})")
    grid = np.linspace(0, xs_max, 50)
    ax2.plot(grid, grid, color="#94a3b8", ls=":", lw=1.0, label="|err| = 90% half-width")
    ax2.plot(grid, 0.41 * grid, color="#cbd5e1", ls="--", lw=1.0, label="Gaussian median |err|")
    ax2.set_xlim(0, xs_max)
    ax2.set_ylim(0, xs_max * 0.95)
    ax2.set_xlabel("Predicted 90% interval half-width (±ms)", fontsize=8.8, color="#1e293b")
    ax2.set_ylabel("Observed median |timing error| (ms)", fontsize=8.8, color="#1e293b")
    ax2.set_title("(b) Predicted uncertainty vs. observed error", loc="left", fontsize=9.2, weight="bold", color="#0f172a", pad=18)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(loc="upper left", fontsize=7.3, frameon=True, facecolor="white")
    ax2.tick_params(labelsize=8.0, colors="#334155")

    fig.tight_layout()
    fig.savefig(out_path, dpi=220, facecolor="white")
    plt.close(fig)


def _crop_top_bottom(src: Path, dst: Path, top_frac: float = 0.0, bottom_frac: float = 0.0) -> None:
    img = Image.open(src)
    w, h = img.size
    box = (0, int(round(h * top_frac)), w, int(round(h * (1.0 - bottom_frac))))
    img.crop(box).save(dst)


def main() -> None:
    bench = json.loads((LOCAL_BENCH / "benchmark_summary.json").read_text(encoding="utf-8"))
    sc = pd.read_csv(LOCAL_BENCH / "scorecard.csv")
    p2_dir = _latest_phase2_dir()
    extra = json.loads((p2_dir / "extra_cohorts" / "phase2_extra_cohorts.json").read_text(encoding="utf-8"))

    rows = build_matched_rows(bench)

    figs_dir = WP_DIR / "figures"
    figs_dir.mkdir(exist_ok=True)
    _crop_top_bottom(LOCAL_BENCH / "fig1_multimodality_trace_showcase.png", figs_dir / "fig1_trace_showcase.png", top_frac=0.055, bottom_frac=0.055)
    build_scorecard_figure(rows, figs_dir / "fig2_scorecard.png")
    build_calibration_figure(bench, figs_dir / "fig3_interval_calibration.png")
    _crop_top_bottom(PHRENIC_FIGS / "qc_spectral_bidmc_cardiorespiratory.png", figs_dir / "fig4_spectral_qc.png", top_frac=0.0, bottom_frac=0.0)
    _crop_top_bottom(PHRENIC_FIGS / "qc_cohort_contact_traces.png", figs_dir / "fig5_cohort_traces.png", top_frac=0.055, bottom_frac=0.030)

    rsa = extra["rsa_phase_lag_audit"]
    b_bid = bench["bidmc"]
    b_cap = bench["capnobase"]
    b_cpap_n = bench["cpap"]["0cmH2O_norm"]
    b_cpap_d = bench["cpap"]["0cmH2O_deep"]
    b_cpap_p = bench["cpap"]["0cmH2O_pant"]
    b_peep = bench["peep_dev"]
    b_sz = bench["szymanski"]
    ecg_st = b_bid["standalone_ecg"]["statuses"]
    ecg_rate_n = int(ecg_st["timing_and_rate"]) + int(ecg_st["rate_only"])
    ecg_rate_cov_n = round(ecg_rate_n * float(b_bid["standalone_ecg"]["rate_hdi_cov"]))

    vars_dict = {
        "phrenic_version": "0.7.0",
        "phrenic_commit_short": str(bench.get("phrenic_commit", ""))[:7],
        "capno_n": int(b_cap["n_recordings"]),
        "capno_exp_f1": f"{b_cap['exp_mean_f1']:.3f}",
        "capno_exp_med_f1": f"{b_cap['exp_med_f1']:.3f}",
        "capno_exp_err_ms": f"{b_cap['exp_med_err_ms']:.0f}",
        "capno_inh_f1": f"{b_cap['inh_mean_f1']:.3f}",
        "capno_inh_err_ms": f"{b_cap['inh_med_err_ms']:.0f}",
        "capno_exp_cov": f"{100.0 * b_cap['hdi_exp_holdout']['coverage']:.1f}%",
        "capno_inh_cov": f"{100.0 * b_cap['hdi_inh_holdout']['coverage']:.1f}%",
        "bidmc_n_rec": int(b_bid["n_recordings"]),
        "bidmc_n_sub": int(b_bid["n_participants"]),
        "bidmc_mean_f1": f"{b_bid['participant_mean_f1']:.3f}",
        "bidmc_med_f1": f"{b_bid['participant_median_f1']:.3f}",
        "bidmc_err_ms": f"{b_bid['participant_median_error_ms']:.0f}",
        "bidmc_nk2_f1": f"{b_bid['competitors']['nk2_khodadad2018']:.3f}",
        "bidmc_physio_f1": f"{b_bid['competitors']['physio']:.3f}",
        "bidmc_neuroresp_f1": f"{b_bid['competitors']['neuroresp']:.3f}",
        "bidmc_cov": f"{100.0 * b_bid['hdi_holdout']['coverage']:.1f}%",
        "bidmc_hw_ms": f"{b_bid['hdi_holdout']['med_hw_ms']:.0f}",
        "bidmc_rho": f"{b_bid['hdi_holdout']['spearman_rho']:+.2f}",
        "bidmc_ecg_rate_n": ecg_rate_n,
        "bidmc_ecg_rate_cov_n": ecg_rate_cov_n,
        "bidmc_ecg_rate_mae": f"{b_bid['standalone_ecg']['rate_mae_bpm']:.2f}",
        "bidmc_ecg_rate_cov": f"{100.0 * b_bid['standalone_ecg']['rate_hdi_cov']:.1f}%",
        "bidmc_ecg_timing_n": int(b_bid["standalone_ecg"]["timing_n"]),
        "bidmc_ecg_timing_f1": f"{b_bid['standalone_ecg']['timing_med_f1']:.3f}",
        "cpap_norm_n": int(b_cpap_n["phrenic_fused"]["n"]),
        "cpap_norm_f1": f"{b_cpap_n['phrenic_fused']['mean_f1']:.3f}",
        "cpap_norm_err_ms": f"{b_cpap_n['phrenic_fused']['med_err_ms']:.0f}",
        "cpap_norm_biosppy_f1": f"{b_cpap_n['nk2_biosppy_abd']['mean_f1']:.3f}",
        "cpap_cov": f"{100.0 * bench['cpap']['hdi_holdout']['coverage']:.1f}%",
        "cpap_hw_ms": f"{bench['cpap']['hdi_holdout']['med_hw_ms']:.0f}",
        "cpap_rho": f"{bench['cpap']['hdi_holdout']['spearman_rho']:+.2f}",
        "cpap_deep_f1": f"{b_cpap_d['phrenic_fused']['mean_f1']:.3f}",
        "cpap_deep_err_ms": f"{b_cpap_d['phrenic_fused']['med_err_ms']:.0f}",
        "cpap_pant_f1": f"{b_cpap_p['phrenic_fused']['mean_f1']:.3f}",
        "cpap_pant_med_f1": f"{b_cpap_p['phrenic_fused']['med_f1']:.3f}",
        "cpap_pant_err_ms": f"{b_cpap_p['phrenic_fused']['med_err_ms']:.0f}",
        "cpap_pant_physio_f1": f"{b_cpap_p['physio_abd']['mean_f1']:.3f}",
        "cpap_pant_nk2k_f1": f"{b_cpap_p['nk2_khodadad2018_abd']['mean_f1']:.3f}",
        "cpap_pant_nk2b_f1": f"{b_cpap_p['nk2_biosppy_abd']['mean_f1']:.3f}",
        "cpap_pant_nr_f1": f"{b_cpap_p['neuroresp_abd']['mean_f1']:.3f}",
        "peep_live_n": int(b_peep["phrenic_fused"]["n"]),
        "peep_f1": f"{b_peep['phrenic_fused']['mean_f1']:.3f}",
        "peep_nk2b_f1": f"{b_peep['nk2_biosppy_abd']['mean_f1']:.3f}",
        "peep_f1_1250": f"{b_peep['phrenic_fused_1250ms']['mean_f1']:.3f}",
        "peep_med_f1_1250": f"{b_peep['phrenic_fused_1250ms']['med_f1']:.3f}",
        "peep_count_ratio": f"{b_peep['live_count_ratio_med']:.3f}",
        "peep_stiction_ms": f"{b_peep['med_signed_stiction_offset_ms']:+.0f}",
        "peep_err_ms": f"{b_peep['phrenic_fused']['med_err_ms']:.0f}",
        "peep_cov": f"{100.0 * b_peep['hdi_holdout']['coverage']:.1f}%",
        "peep_rho": f"{b_peep['hdi_holdout']['spearman_rho']:+.2f}",
        "sz_insp_f1": f"{b_sz['phrenic_insp_f1']:.3f}",
        "sz_exp_f1": f"{b_sz['phrenic_exp_f1']:.3f}",
        "sz_insp_err_ms": f"{b_sz['phrenic_insp_med_err_ms']:.0f}",
        "sz_exp_err_ms": f"{b_sz['phrenic_exp_med_err_ms']:.0f}",
        "sz_cov": f"{100.0 * b_sz['hdi_all']['coverage']:.1f}%",
        "bbbd_lag_ms": f"{rsa['bbbd_dc_belt']['med_rsa_lag_ms']:+.0f}",
        "bbbd_n": int(rsa["bbbd_dc_belt"]["n_with_rsa_lag"]),
        "bbbd_total": int(rsa["bbbd_dc_belt"]["n_participants"]),
        "bbbd_warn_n": int(rsa["bbbd_dc_belt"]["ac_warning_count"]),
        "pspm_lag_ms": f"{rsa['pspm_fer02_ac_belt']['med_rsa_lag_ms']:+.0f}",
        "pspm_hp_hz": f"{rsa['pspm_fer02_ac_belt']['med_implied_hp_hz']:.2f}",
        "pspm_n": int(rsa["pspm_fer02_ac_belt"]["n_with_rsa_lag"]),
        "pspm_total": int(rsa["pspm_fer02_ac_belt"]["n_participants"]),
        "pspm_warn_n": int(rsa["pspm_fer02_ac_belt"]["ac_warning_count"]),
        "sicu_n": int(extra["paired_cohorts"]["barcelona_sicu"]["n_participants"]),
        "sicu_med_f1": f"{extra['paired_cohorts']['barcelona_sicu']['med_f1']:.3f}",
        "sicu_err_ms": f"{extra['paired_cohorts']['barcelona_sicu']['med_err_ms']:.0f}",
        "sicu_lag_ms": f"{1000.0 * extra['paired_cohorts']['barcelona_sicu']['med_lag_s']:.0f}",
    }
    (WP_DIR / "_variables.yml").write_text(yaml.safe_dump(vars_dict, sort_keys=False), encoding="utf-8")

    # Table 1: strictly apples-to-apples matched comparators.
    t1_lines = [
        "| Benchmark cohort (modality) | phrenic | Rank | Err (ms) | 90% cov. | Best other (range) |",
        "|:---|---:|:---:|---:|---:|:---|",
    ]
    for r in rows:
        ph_f1 = r["phrenic"]
        others = sorted([(v, k) for k, v in r["comparators"].items()], reverse=True)
        if others:
            best_val, best_name = others[0]
            lo_val = others[-1][0]
            rank = 1 + sum(v > ph_f1 for v, _ in others)
            total = 1 + len(others)
            dagger = "†" if not r["live"] else ""
            rank_txt = (f"**{rank}/{total}**" if rank == 1 else f"{rank}/{total}") + dagger
            best_txt = f"{best_val:.3f} {best_name} ({lo_val:.2f}–{best_val:.2f})"
        else:
            rank_txt = "—"
            best_txt = "—"
        cov_txt = f"{100.0 * r['cov']:.1f}%" if r["cov"] is not None else "—"
        t1_lines.append(
            f"| {r['short']} | **{ph_f1:.3f}** | {rank_txt} | {_fmt(r['err_ms'], '{:.0f}')} | {cov_txt} | {best_txt} |"
        )
    (WP_DIR / "tables" / "table1_benchmark.md").write_text("\n".join(t1_lines) + "\n", encoding="utf-8")

    # Save exact matched summary CSV alongside raw scorecard.
    pd.DataFrame([
        {
            "benchmark": r["label"],
            "phrenic_f1": r["phrenic"],
            "med_err_ms": r["err_ms"],
            "hdi_90_cov": r["cov"],
            "live_matched": r["live"],
            **{f"comp_{k}": v for k, v in r["comparators"].items()},
        }
        for r in rows
    ]).to_csv(WP_DIR / "tables" / "scorecard_open.csv", index=False)
    print(f"Refreshed _variables.yml, tables/table1_benchmark.md, and 5 clean figures from phrenic@{vars_dict['phrenic_commit_short']} + {p2_dir.name}.")


if __name__ == "__main__":
    main()

