# Sensor-Aware Respiratory Landmark Detection, Timing Uncertainty, and Automated Quality Control Across Modalities
Shane Lindsay

Respiration shapes neural excitability, memory reactivation, autonomic tone, and pupil dynamics on a breath-by-breath timescale (Goheen et al., 2023; Schaefer et al., 2025; Schreiner et al., 2023). Testing whether a cognitive event, pupil response, or cortical oscillation locks to inhalation or exhalation requires accurate breath onset and peak timestamps across heterogeneous recording setups—from calibrated clinical capnograms and pneumotachographs to wearable inductive straps, piezo belts, and bedside thoracic impedance (Karpiel et al., 2025; Vitazkova et al., 2024).

Despite rapid growth in respiratory neuroscience and wearable monitoring, widely used open-source toolboxes—including BreathMetrics (Noto et al., 2018), NeuroKit2 (Makowski et al., 2021), Khodadad’s impedance peak finder (Khodadad et al., 2018), and Physio—share three structural limitations. First, most pipelines apply one smoothing and peak-picking recipe across sensors whose physical waveforms differ sharply: square-wave capnograms, zero-crossing spirometry airflow, flat-topped multi-second breath holds, and cardiogenic-rippled thoracic impedance do not share one optimal turn-point definition. Second, standard detectors return bare point timestamps without breath-level uncertainty, giving analysts no warning when a shallow or noisy turn-point is poorly localised. Third, automated quality control remains fragmented: dedicated signal-quality toolkits such as `vital_sqi` (<span class="nocase">Le et al.</span>, 2022) and pulse-oximetry quality estimators (Karlen et al., 2012) focus primarily on cardiac waveforms, leaving respiratory analysts either skipping visual verification across large cohorts or relying on uncalibrated binary thresholds that misfire on routine laboratory belts and clinical airflow.

A deeper measurement problem sits beneath algorithm choice. Even when a detector pinpoints peaks on a recorded belt trace to within a few tens of milliseconds (**Frame A**, waveform-local accuracy), the transducer itself can diverge from true lung volume or airway flow (**Frame B**, physiological accuracy) by hundreds of milliseconds in *either* direction. Spring-loaded rotary circumference tapes suffer Coulomb static friction that lags true airflow onset, whereas piezo and pneumatic belts wired through causal alternating-current (AC) high-pass filters advance waveform peaks ahead of true lung volume. Without hardware-aware diagnostics, downstream cross-correlations between breathing phase and pupil diameter, EEG, or fMRI quietly inherit those hardware shifts as apparent physiological lags.

Here we evaluate the sensor-aware respiratory detection, timing-interval, and automated quality-control architecture implemented in `phrenic` (v0.7.0). We benchmark breath localisation and heuristic timing-interval calibration against established open-source toolboxes across publicly accessible multi-modality cohorts, quantify Frame A versus Frame B transducer offsets across both stiction-dominated and AC-coupled hardware, and stress-test continuous time–frequency signal quality and cohort-level triage across eight open-licence multi-sensor datasets.

# Method

## Open-Licence Benchmark and Stress-Test Cohorts

All primary accuracy benchmarks, trace visualisations, and open-licence reproductions draw on publicly accessible physiological datasets with independent physical or human ground truth. No third-party raw waveforms are redistributed; upstream accessions and DOIs are cited directly.

1.  **CapnoBase anaesthesia capnography (Karlen et al., 2013):** 42 eight-minute recordings (300 Hz) of end-tidal CO₂ paired with photoplethysmography (PPG) and electrocardiography (ECG), annotated by an expert human rater for inhalation onset, exhalation onset, and waveform artefacts.
2.  **BIDMC intensive-care dataset (Pimentel et al., 2017):** 53 eight-minute bedside recordings from 46 critically ill adults (125 Hz) containing thoracic impedance, ECG, and PPG, paired with two independent human breath-peak annotators (evaluated against paired-reader consensus at ±500 ms tolerance).
3.  **Canterbury CPAP dataset (Guy et al., 2023):** 100 Hz calibrated Venturi spirometry airflow paired simultaneously with chest and abdominal rotary circumference tapes across quiet normal breathing (*n* = 29), deep breathing (*n* = 24), and fast voluntary panting (*n* = 30), evaluated against physical airflow inspiratory onset.
4.  **Canterbury stepped-PEEP dataset (Guy et al., 2024):** 100 Hz spirometry airflow paired with chest and abdominal rotary tapes across incremental positive end-expiratory pressure (39 live-belt participants plus one dead-strap hardware control), probing mechanical tape stiction under pressure loading.
5.  **Szymański four-state hold dataset (Szymański et al., 2025):** 12 labelled 10 Hz tensometer-belt runs (3 participants; plus 24 total tensometer recordings across voluntary pauses, holds, slow, shallow, cough, and hyperventilation protocols) with human-labelled inhalation, peak retention, exhalation, and trough retention phases.

As a development stress test across diverse hardware, the automated quality-control layer was calibrated and visually audited across eight open-licence multi-sensor datasets totalling 189 recordings (10–400 Hz): CapnoBase (*n* = 42), BIDMC (*n* = 19), Canterbury PEEP (*n* = 19), Canterbury CPAP across normal, deep, and panting conditions (*n* = 30), Szymański (*n* = 24), awake resting DC belts with ECG (*n* = 20), awake spirometry-paired dual belts (*n* = 20), and overnight polysomnography with dual inductive belts and nasal thermistor (*n* = 15). To evaluate the awake AC high-pass diagnostic flag, cardiac respiratory sinus arrhythmia (RSA) phase lags were audited across healthy awake DC-belt recordings (*n* = 60, 57 with resolved RSA) and AC-coupled belt recordings (*n* = 60, 23 with resolved RSA), alongside an independent clinical intensive-care impedance-versus-capnography alignment check (*n* = 51).

## Sensor-Aware Detection and Uncertainty Architecture

The unified entry point `detect_respiration()` accepts any combination of direct respiratory channels and companion cardiac streams on independent sampling clocks, routes channels through sensor-specific physics, and returns breath landmarks, four-state phase labels (inhalation, peak dwell, exhalation, trough dwell), discrete events, per-breath quality flags, and spectral diagnostics.

**Two-stage landmark localisation.** Rather than taking raw band-pass zero-crossings or raw extrema across every sensor, `phrenic` separates *cycle confirmation* from *turn-point localisation*. Candidate breaths are first confirmed on a cardiogenic-resistant smoothed trajectory so 1 Hz heartbeat ripples during pauses or apnoeas do not split single breaths. Once a genuine breath is confirmed, each onset and peak is backtracked on the native waveform to its physical corner: interpolated zero-crossings on calibrated airflow, curvature-knee transitions on square-wave capnograms, midpoint-centred plateaux on rail-clipped impedance or belt peaks, and continuous parabolic turns on flat-topped voluntary holds.

**Konno–Mead dual-strap fusion and polarity resolution.** When simultaneous thoracic and abdominal straps are supplied, `detect_respiration()` calls `fuse_rip_straps()` (with `align_phase=False` by default) to partition rib-cage and abdominal contributions following Konno & Mead (1967), exclude opposite-polarity or dead channels before fusion, and fold individual-strap timing disagreement into the fused breath intervals (optional phase alignment remains available on request). When belt orientation is unknown, `infer_polarity()` aligns the respiratory waveform against companion ECG or PPG cardiac RSA, abstaining cleanly when RSA coherence is weak. In awake spontaneous breathing, the residual signed phase lag between heart-rate peak and belt peak provides a hardware-free diagnostic flag for causal AC high-pass filtering under a single-pole high-pass approximation.

**Heuristic per-breath timing intervals.** Every detected onset and inspiratory end receives a nominal 90% timing interval estimated from local waveform curvature, surrounding noise floor, sampling interval, clipped-plateau width, and—when multiple respiratory channels are present—cross-sensor onset disagreement. Intervals are calibrated on grouped development splits and evaluated out of sample on held-out participants. For standalone ECG or PPG inputs without a direct respiratory sensor, `phrenic` estimates respiratory rate with spectral intervals and explicitly abstains from breath-by-breath timing when respiratory modulation is unreliable (Charlton et al., 2017; Charlton et al., 2018; Lin et al., 2025).

## Time–Frequency Signal Quality and Cohort Triage

Standard time-domain rules miss decoupled belts carrying analogue electrical noise, whereas ordinary mean-averaged Welch spectra are easily swamped by a single belt tug. On every direct respiratory channel (omitted on the standalone cardiac-derived return path), `detect_respiration()` therefore computes a deterministic `SpectralQC` summary combining three components:

1.  **Robust versus raw Welch spectra (0.05–2.5 Hz, log frequency):** Comparing robust median-averaged Welch power against raw mean-averaged Welch power isolates transient motion spikes into a single high-frequency spike-lift score (dB in 0.85–2.5 Hz). Fundamental breathing frequency `f0` is selected as the strongest genuine interior local peak above 0.03 Hz (preventing detrended DC nulls or flat low-frequency AC-belt drift shelves from masquerading as slow breathing), searching 0.055–0.75 Hz on belts and impedance and expanding up to 2.40 Hz on direct airway sensors that lack cardiac pulsation.
2.  **Continuous Time–Frequency Signal Quality Index (SQI, 0–1):** A sliding Hann short-time Fourier transform (16 s window on recordings ≥ 60 s, 2 s step) combines local harmonic purity (power concentrated around `f0` and its `2×f0` shape harmonic), local respiratory log-gain relative to the recording’s 60th-percentile clean baseline, and local non-clipped/non-loose sample validity into one continuous per-frame quality curve.
3.  **Cross-channel coherence and hysteresis fault masking:** Whenever multiple sensors are supplied, companion respiratory channels, ECG-derived heart-rate tachograms (RSA), and PPG waveforms are normalised onto one shared log-frequency axis alongside magnitude-squared coherence at `f0`. Sustained decoupled-belt stretches are masked using Schmitt-trigger hysteresis on the smoothed 4 s log-envelope (−14 dB core lasting ≥ 26 s expanding into −10 dB shoulders with brief ≤ 5 s ripples bridged), preserving bounded voluntary breath holds while masking full decoupled dropouts. Rail clipping requires plateaux within 0.5% of the segment’s actual minimum or maximum ceiling lasting ≥ 50 ms on most direct sensors (≥ 3 samples on AC-coupled belts), and direct-airway motion checks scale against each recording’s habitual 95th-percentile high-frequency energy so blower flutter or brisk panting reversals do not trigger false censoring.

For multi-participant studies (25 to 500+ recordings), `qc_record()` compresses each run into a ~15 KB deterministic summary with downsampled spectral thumbnails and a capped-window trace (≤ 60 s, auto-centred on each recording’s worst flagged or lowest-SQI segment). `save_cohort_qc_report()` then produces a standalone worst-first HTML triage dashboard featuring study-wide systemic alerts, normative and cohort-relative breathing-rate *z*-scores, three 5×5 small-multiples contact sheets, an offline filterable table, and version-pinned CSV/JSON provenance exports.

## Comparator Protocol

`phrenic` (v0.7.0) was evaluated head-to-head against live matched runs of NeuroKit2 (both Khodadad 2018 and BioSPPy methods), Physio, and `neuroresp` on identical recordings for BIDMC, CPAP, and PEEP, plus harmonised published comparator scores for ResPy, NeuroKit2, Physio, and BreathMetrics on all 12 Szymański runs. Nearest-neighbour bipartite event matching used dataset-specific tolerances matched to each benchmark’s reference definition: ±500 ms on CapnoBase, BIDMC impedance, and Szymański; ±750 ms on CPAP normal and deep breathing, stepped PEEP (plus a ±1,250 ms stiction-tolerant check), and BIDMC standalone ECG timing; and ±400 ms on fast CPAP panting. Empirical 90% timing-interval coverage was evaluated conditionally on matched landmarks within each evaluation window.

# Results

## Cross-Modality Breath Detection Performance

Across the five open-licence ground-truth cohorts, sensor-aware landmarking matches or outperforms established respiratory toolboxes on clean resting, deep, impedance, capnogram, and breath-hold recordings (<a href="#fig-traces" class="quarto-xref">Figure 1</a>; <a href="#fig-scorecard" class="quarto-xref">Figure 2</a>; <a href="#tbl-scorecard" class="quarto-xref">Table 1</a>). On CapnoBase anaesthesia capnograms (*n* = 42), curvature-knee backtracking achieves 0.982 mean F1 (median 0.994, 46 ms median error) on exhalation onsets and 0.953 mean F1 (70 ms error) on inhalation onsets. On BIDMC intensive-care thoracic impedance (*n* = 46 participants, 53 recordings), midpoint-centred clip handling and two-stage cardiogenic rejection reach 0.896 mean F1 (median 0.966, 48 ms error), outperforming NeuroKit2 (0.845) and Physio (0.627) and matching `neuroresp` (0.897). On an independent clinical ICU cohort (*n* = 51), after fitting a constant per-run synchronisation offset (median 176 ms) between `phrenic`’s impedance and capnogram landmarks, residual cross-modality agreement reaches 0.808 median F1 with 64 ms residual error.

On spirometry-paired dual rotary circumference tapes in Canterbury CPAP, Konno–Mead fusion yields 0.972 mean F1 (76 ms error) during normal breathing and 0.949 mean F1 (105 ms error) during deep breathing, improving over every single-strap comparator (<a href="#tbl-scorecard" class="quarto-xref">Table 1</a>). On Szymański’s 10 Hz four-state hold belt, continuous parabolic turns reach 0.904 inhalation F1 (153 ms) and 0.898 exhalation F1 (195 ms) while preserving multi-second peak holds without false ripple splitting.

Across all seven comparator benchmarks, `phrenic` ranks first or second on six and avoids catastrophic modality collapse (lowest F1 0.695), whereas every live comparator drops sharply on at least one dataset (NeuroKit2-BioSPPy to 0.173, `neuroresp` to 0.313, and NeuroKit2-Khodadad to 0.642 on panting; Physio to 0.627 on ICU impedance). Two specific boundaries explain the remaining rows where another detector edges ahead. First, during extreme voluntary panting (30–145 bpm on CPAP rotary tapes, ±400 ms tolerance), `phrenic` recovers a median F1 of 0.901 (mean 0.749, 24 ms error), whereas Physio scores higher (0.898) because it omits cardiogenic-ripple suppression—the exact trade-off that hurts it on ICU impedance and breath holds. Second, on stepped-PEEP rotary tapes at ±750 ms tolerance, every live detector clusters between 0.68 and 0.75 F1 (`phrenic` 0.695, 296 ms error), reflecting transducer physics rather than missed breaths.

<div id="fig-traces">

<img src="figures/fig1_trace_showcase.png" style="width:100.0%" />

Figure 1. **Multi-modality trace showcase across five open-licence cohorts.** **(a)** CapnoBase 300 Hz capnogram. **(b)** Canterbury CPAP fused dual rotary tapes against airflow onset. **(c)** BIDMC intensive-care thoracic impedance against two independent human annotators. **(d)** Szymański 10 Hz belt with multi-second peak holds. **(e)** Canterbury stepped-PEEP pressure-loaded rotary tapes. Blue circles mark detected breath onsets, red squares mark inspiratory peaks, and shaded ribbons depict nominal 90% timing intervals.

</div>

<div id="fig-scorecard">

<img src="figures/fig2_scorecard.png" style="width:96.0%" />

Figure 2. **Cross-modality breath and onset detection accuracy across open-licence cohorts.** Mean F1 scores compare `phrenic` v0.7.0 against live matched runs of NeuroKit2 (Khodadad and BioSPPy), `neuroresp`, and Physio—plus harmonised published comparators (†) on Szymański.

</div>

<div id="tbl-scorecard">

Table 1. **Cross-modality breath and onset detection accuracy across open-licence cohorts.**

| Benchmark cohort (modality) | phrenic | Rank | Err (ms) | 90% cov. | Best other (range) |
|:---|---:|:--:|---:|---:|:---|
| CapnoBase CO₂, exhalation (n = 42) | **0.982** | — | 46 | 98.4% | — |
| CapnoBase CO₂, inhalation (n = 42) | **0.953** | — | 70 | 87.2% | — |
| BIDMC ICU impedance (n = 46) | **0.896** | 2/4 | 48 | 92.3% | 0.897 neuroresp (0.63–0.90) |
| CPAP normal, dual tapes (n = 29) | **0.972** | **1/5** | 76 | 99.3% | 0.962 NK2-BioSPPy (0.94–0.96) |
| CPAP deep, dual tapes (n = 24) | **0.949** | **1/5** | 105 | 98.0% | 0.889 NK2-Khodadad (0.87–0.89) |
| CPAP panting, dual tapes (n = 30) | **0.749** | 2/5 | 24 | — | 0.898 Physio (0.17–0.90) |
| PEEP stepped, dual tapes (n = 39) | **0.695** | 3/5 | 296 | 73.9% | 0.751 NK2-BioSPPy (0.68–0.75) |
| Szymański 10 Hz belt, inhale (n = 12)† | **0.904** | **1/5**† | 153 | 68.9% | 0.834 ResPy (0.67–0.83) |
| Szymański 10 Hz belt, exhale (n = 12)† | **0.898** | 2/5† | 195 | — | 0.919 NK2-Khodadad (0.75–0.92) |

</div>

<div class="wp-table-note">

*Note.* Mean F1, rank among matched detectors, median absolute timing error, conditional held-out nominal 90% timing-interval coverage, and strongest comparator F1 (with full comparator range). Matching tolerances are ±500 ms (CapnoBase, BIDMC, Szymański), ±750 ms (CPAP normal/deep, PEEP), and ±400 ms (CPAP panting). †Szymański comparators use harmonised published reference runs across all 12 files.

</div>

## Frame A Precision Versus Frame B Transducer Distortion

Separating waveform-local timing from physical airway timing explains why stepped PEEP appears mediocre at ±750 ms. On the 39 live PEEP recordings, `phrenic` tracks true breath count closely (median breath-count ratio 0.978) and abstains cleanly on the dead-strap hardware control, yet the spring-loaded rotary tapes exhibit a median signed stiction lag of -350 ms relative to Venturi airflow onset. NeuroKit2-BioSPPy (0.751) edges ahead at ±750 ms primarily because its band-pass zero-crossing fires slightly earlier on the inspiratory flank and partially offsets that mechanical lag; widening the matching tolerance from ±750 ms to ±1,250 ms to accommodate backlash lifts fused `phrenic` accuracy to 0.833 mean F1 (median 0.938).

Cardiac-RSA phase-lag auditing provides a mirror-image diagnostic flag for AC-coupled belts in awake breathing. On healthy awake DC-belt recordings (*n* = 57 of 60 with resolved RSA), heart-rate peaks align near belt peaks (median HR-minus-belt lag +3 ms; 10/60 flagged). On AC-coupled laboratory belts (*n* = 23 of 60 with resolved RSA), heart-rate peaks lag belt peaks by a median of +395 ms—consistent with an inferred single-pole causal high-pass cutoff near 0.22 Hz and triggering automatic AC phase-lead warnings on 14 of 60 recordings as a hardware-free screening check.

## Timing-Interval Calibration and Cardiac Abstention

Conditional on matched landmarks within each evaluation window, out-of-sample coverage of the heuristic nominal 90% timing intervals sits near or conservatively above target wherever Frame B hardware bias is small (<a href="#fig-calibration" class="quarto-xref">Figure 3</a>): 87.2% on CapnoBase inhalation and 92.3% (median half-width ±162 ms) on BIDMC thoracic impedance, with conservative over-coverage on CapnoBase exhalation (98.4%) and CPAP rotary tapes (98.8%, ±336 ms). Predicted interval half-width correlates positively with observed absolute timing error across held-out breaths on BIDMC (Spearman ρ = +0.33), CPAP (ρ = +0.27), and PEEP (ρ = +0.41), widening on ambiguous turns and dual-strap divergence. Where unmodelled transducer stiction (PEEP, 73.9%) or coarse 10 Hz hold elbows (Szymański across all 12 runs from 3 participants, 68.9%) dominate, coverage drops below 90%, reflecting the boundary between waveform uncertainty and hardware bias.

On standalone BIDMC ECG without any respiratory channel (*n* = 53), `phrenic` returns a run-level respiratory rate estimate on 45 of 53 recordings (mean absolute error 1.43 bpm; 39/45 or 86.7% covered by its spectral rate interval) and abstains completely on the remaining 8. For breath-by-breath timing (±750 ms), `phrenic` accepts 37 of 53 recordings (median F1 0.590) and flags the remainder as rate-only or abstained.

<div id="fig-calibration">

<img src="figures/fig3_interval_calibration.png" style="width:100.0%" />

Figure 3. **Heuristic nominal 90% timing-interval validation.** **(a)** Conditional empirical coverage on matched held-out landmarks (all 12 runs on Szymański) and run-level standalone ECG rate intervals (bottom bar, 45/53 accepted runs) relative to the nominal 90% target. **(b)** Quantile-binned predicted landmark half-width against observed median absolute timing error (monotonic on BIDMC and PEEP; broadly increasing with mid-quantile dips on CPAP).

</div>

## Automated Time–Frequency Quality Control and Cohort Triage

As a development stress test across eight open-licence cohorts (189 recordings spanning six sensor modalities and 10–400 Hz), running the spectral SQI, fault masking, and cohort dashboard produced zero runtime failures and exposed five real-hardware edge cases (quantized spirometry peaks mislabelled as rail clips, CPAP blower flutter flagged as motion, panting peaks above 0.75 Hz, slow 4.7 bpm breathing below 0.08 Hz, and overnight sleep thermistor displacement) that were subsequently resolved and visually audited via 5×5 worst-first contact sheets (<a href="#tbl-qc" class="quarto-xref">Table 2</a>).

At the single-recording level, aligning the raw waveform pixel-for-pixel above the log-frequency spectrogram, continuous SQI strip, and overlaid multi-channel coherence makes subtle degradation unmistakable (<a href="#fig-spectral-qc" class="quarto-xref">Figure 4</a>). On BIDMC15, an amplitude collapse at 380 s lowers SQI to 0.68 before dipping below 0.40 at 420 s alongside scattered rail-clip spectrogram flashes, while ECG heart-rate modulation (RSA coherence 0.72) and PPG baseline modulation (coherence 0.53) both lock onto the 16 bpm respiratory peak beside the separate 107 bpm cardiac pulse peak.

At the cohort level, capping each 5×5 trace panel to 60 s centred on each recording’s worst segment preserves individual breath morphology across 25 participants on one screen (<a href="#fig-cohort-sheet" class="quarto-xref">Figure 5</a>). On BIDMC ICU, worst-first sorting places heavy square-top rail clipping (`bidmc_16`, `bidmc_17`), cardiac-lock splitting (`bidmc_13`, flagged at +13.7 SD above resting norms against a 20 bpm spectral fundamental), slow mechanical pauses (`bidmc_05`), and late amplitude collapse (`bidmc_15`) in the top rows, while cleanly passing unclipped traces on the bottom row. Across all eight open-licence cohorts, hysteresis decoupled-belt masking left 0 of 24 Szymański voluntary hold and pause runs with \> 5% of samples marked loose, preserved 97.8% of breaths in PEEP airflow after adding the habitual-transition motion guard, and achieved 94.0–100.0% per-breath `qc_pass` retention across CPAP, Schumann, and overnight sleep PSG.

<div id="fig-spectral-qc">

<img src="figures/fig4_spectral_qc.png" style="width:100.0%" />

Figure 4. **Aligned single-recording spectral quality diagnostic on an intensive-care recording (BIDMC15).** Thoracic impedance, ECG, and PPG are aligned pixel-for-pixel from top to bottom: primary breathing trace with rail-clip shading, log-frequency spectrogram with detected breath-rate dots, continuous Signal Quality Index (SQI), and overlaid channel spectra with cross-channel coherence.

</div>

<div id="fig-cohort-sheet">

<img src="figures/fig5_cohort_traces.png" style="width:100.0%" />

Figure 5. **Worst-first 5×5 cohort contact sheet across 19 open-licence BIDMC ICU recordings.** Each panel displays a capped ≤ 60 s window auto-centred on that recording’s worst segment. Heavy rail clipping (top-left), cardiac-lock ripple splitting (`bidmc_13`), slow pauses (`bidmc_05`), and late amplitude loss (`bidmc_15`) separate visually from clean passing runs (bottom row).

</div>

<div id="tbl-qc">

Table 2. **Eight-cohort quality-control development stress test across 189 open-licence recordings.**

| Cohort (modality) | Runs | Median SQI | Clean breaths (`qc_pass`) | Key QC audit outcome |
|:---|---:|---:|---:|:---|
| CapnoBase anaesthesia (capnogram + PPG) | 42 | 1.00 | — | Clinical CO₂ disconnections sorted \#1–#3 worst-first |
| BIDMC ICU (impedance + ECG + PPG) | 19 | 0.92 | 69.8% | Genuine rail clipping & cardiac lock caught; 4 clean runs pass |
| Canterbury PEEP (airflow + dual tapes) | 19 | 0.84 | 97.8% | 0/19 false motion/clip warnings; dead strap & tail dropout caught |
| Canterbury CPAP norm / deep / pant | 30 | 0.99–1.00 | 95.4–100.0% | 0/30 false clip/motion warnings across 30–145 bpm |
| Szymański 2025 (10 Hz hold belt) | 24 | 0.95 | — | 0/24 voluntary hold/pause runs with \> 5% marked loose |
| Schumann awake rest (DC belt + ECG) | 20 | 0.99 | 98.8% | 0/20 false rate mismatches, including 4.7 bpm slow breathing |
| Synchrony awake (airflow + dual RIP) | 20 | 0.93 | — | All 4 noisy/flatline runs sorted \#1–#4 worst-first |
| BOAS overnight sleep PSG (dual RIP + therm) | 15 | 0.90 | 94.0% | Electrical burst sorted \#1; sleep apnoeas preserved cleanly |

</div>

<div class="wp-table-note">

*Note.* Recordings span six sensor modalities (10–400 Hz) audited across spectral SQI, hysteresis fault masking, and worst-first 5×5 contact sheets. Dashes indicate cohorts where per-breath `qc_pass` retention is not applicable or reported at the run level.

</div>

# Discussion

Three conclusions emerge from benchmarking respiratory detection and quality control across real clinical, sleep, scanner, and laboratory hardware. First, adapting landmark rules to sensor physics—separating cardiogenic-resistant cycle confirmation from physical corner backtracking and fusing dual straps—resolves most of the failure modes that break generic peak finders across capnography, thoracic impedance, multi-second holds, and deep breathing. Second, once waveform-local timing reaches roughly tens of milliseconds, **transducer physics becomes the dominant source of timing error**. Both mechanical tape stiction and hidden causal AC high-pass filters shift respiratory landmarks by hundreds of milliseconds in opposite directions without degrading waveform cleanliness. Surfacing cardiac-RSA phase lag in awake spontaneous breathing offers researchers a practical, hardware-free check before interpreting fine-grained phase coupling in pupillometry, EEG, or neuroimaging. Third, combining a continuous time–frequency SQI with worst-first 5×5 capped-window contact sheets bridges the gap between blind automated exclusion and infeasible manual review across studies of tens to hundreds of participants.

Several honest boundaries remain. First, protecting resting and clinical traces from cardiogenic ripple splitting inevitably limits recall during extreme voluntary panting, where simpler zero-crossing detectors remain competitive; users studying hyperventilation or sprint exercise should rely on direct airway channels where the spectral band expands cleanly without cardiac ambiguity. Second, anchoring belt polarity and AC phase lead to cardiac RSA holds cleanly in healthy awake spontaneous breathing, whereas blunted or baroreflex-shifted RSA in critically ill or positively ventilated patients means cardiac-phase diagnostics must stay scoped to spontaneous awake cohorts and abstain when RSA coherence is weak. Third, a multi-second STFT window excels at catching decoupled belts, flatlines, broadband tugs, and rate mismatches, but naturally averages over brief sub-second capnogram blips; pairing spectral SQI with per-breath `qc_flags` and visual inspection of flagged 60 s windows covers both timescales. Finally, exploratory transient labels such as coughs and swallows still await prospective human-annotated ground truth before clinical or behavioural use.

# Data and Code Availability

The open-source `phrenic` package (v0.7.0, MIT licence), including the detector, spectral SQI, cohort contact-sheet engine, and deterministic open-licence documentation figure script, is publicly available at <https://github.com/brain-body-cognition/phrenic>. All primary benchmark datasets are publicly available from their upstream archives: CapnoBase (<https://doi.org/10.5683/SP2/NLB8IT>), BIDMC (<https://physionet.org/content/bidmc/1.0.0/>), Canterbury CPAP (<https://doi.org/10.13026/25q9-y416>), Canterbury PEEP (<https://doi.org/10.1016/j.dib.2024.110386>), and Szymański et al. (<https://doi.org/10.1038/s41597-025-04625-5>). Summary benchmark CSV tables and the YAML-wired table/figure regeneration script accompany this working paper.

# References

<div id="refs" class="references csl-bib-body hanging-indent" entry-spacing="0" line-spacing="2">

<div id="ref-charlton2018" class="csl-entry">

Charlton, P. H., Birrenkott, D. A., Bonnici, T., Pimentel, M. A. F., Johnson, A. E. W., Alastruey, J., Tarassenko, L., Watkinson, P. J., Beale, R., & Clifton, D. A. (2018). Breathing rate estimation from the electrocardiogram and photoplethysmogram: A review. *IEEE Reviews in Biomedical Engineering*, *11*, 2–20. <https://doi.org/10.1109/rbme.2017.2763681>

</div>

<div id="ref-charlton2017" class="csl-entry">

Charlton, P. H., Bonnici, T., Tarassenko, L., Alastruey, J., Clifton, D. A., Beale, R., & Watkinson, P. J. (2017). Extraction of respiratory signals from the electrocardiogram and photoplethysmogram: Technical and physiological determinants. *Physiological Measurement*, *38*(5), 669–690. <https://doi.org/10.1088/1361-6579/aa670e>

</div>

<div id="ref-goheen2023" class="csl-entry">

Goheen, J., Anderson, J. A. E., Zhang, J., & Northoff, G. (2023). From lung to brain: Respiration modulates neural and mental activity. *Neuroscience Bulletin*, *39*(10), 1577–1590. <https://doi.org/10.1007/s12264-023-01070-5>

</div>

<div id="ref-guy2024peep" class="csl-entry">

Guy, E. F. S., Flett, I. L., Clifton, J. A., Calje-van der Klei, T., Chen, R., Knopp, J. L., Möller, K., & Chase, J. G. (2024). Pulmonary function testing dataset of pressure and flow, dynamic circumference, heart rate, and aeration monitoring. *Data in Brief*, *54*, 110386. <https://doi.org/10.1016/j.dib.2024.110386>

</div>

<div id="ref-guy2023cpap" class="csl-entry">

Guy, E. F. S., Knopp, J., Lerios, T., & Chase, J. G. (2023). *Pressure, flow, and dynamic thoraco-abdominal circumferences data for adults breathing under CPAP therapy (version 1.0.0)*. PhysioNet. <https://doi.org/10.13026/25q9-y416>

</div>

<div id="ref-karlen2013" class="csl-entry">

Karlen, W., Raman, S., Ansermino, J. M., & Dumont, G. A. (2013). Multiparameter respiratory rate estimation from the photoplethysmogram. *IEEE Transactions on Biomedical Engineering*, *60*(7), 1946–1953. <https://doi.org/10.1109/tbme.2013.2246160>

</div>

<div id="ref-karlen2012" class="csl-entry">

Karlen, W., Kobayashi, K., Ansermino, J. M., & Dumont, G. A. (2012). Photoplethysmogram signal quality estimation using repeated gaussian filters and cross-correlation. *Physiological Measurement*, *33*(10), 1617–1629. <https://doi.org/10.1088/0967-3334/33/10/1617>

</div>

<div id="ref-karpiel2025" class="csl-entry">

Karpiel, I., Mysiński, M., Olesz, K., & Czerw, M. (2025). Overview of respiratory sensor solutions to support patient diagnosis and monitoring. *Sensors*, *25*(4), 1078. <https://doi.org/10.3390/s25041078>

</div>

<div id="ref-khodadad2018" class="csl-entry">

Khodadad, D., Nordebo, S., Müller, B., Waldmann, A., Yerworth, R., Becher, T., Frerichs, I., Sophocleous, L., Kaam, A. van, Miedema, M., Seifnaraghi, N., & Bayford, R. (2018). Optimized breath detection algorithm in electrical impedance tomography. *Physiological Measurement*, *39*(9), 094001. <https://doi.org/10.1088/1361-6579/aad7e6>

</div>

<div id="ref-konno1967" class="csl-entry">

Konno, K., & Mead, J. (1967). Measurement of the separate volume changes of rib cage and abdomen during breathing. *Journal of Applied Physiology*, *22*(3), 407–422. <https://doi.org/10.1152/jappl.1967.22.3.407>

</div>

<div id="ref-le2022" class="csl-entry">

<span class="nocase">Le, V.-K. D., Ho, H. B., Karolcik, S., Hernandez, B., Greeff, H., Nguyen, V. H., Phan, N. Q. K., Le, T. P., Thwaites, L., Georgiou, P., Clifton, D., & the Vietnam ICU Translational Applications Laboratory (VITAL) Investigators</span>. (2022). Vital_sqi: A python package for physiological signal quality control. *Frontiers in Physiology*, *13*, 1020458. <https://doi.org/10.3389/fphys.2022.1020458>

</div>

<div id="ref-lin2025" class="csl-entry">

Lin, Y., Song, X., Zhao, Y., Zhang, C., & Ding, X. (2025). Continuous respiratory rate monitoring through temporal fusion of ECG and PPG signals. *PLOS One*, *20*(6), e0325307. <https://doi.org/10.1371/journal.pone.0325307>

</div>

<div id="ref-makowski2021" class="csl-entry">

Makowski, D., Pham, T., Lau, Z. J., Brammer, J. C., Lespinasse, F., Pham, H., Schölzel, C., & Chen, S. H. A. (2021). NeuroKit2: A python toolbox for neurophysiological signal processing. *Behavior Research Methods*, *53*(4), 1689–1696. <https://doi.org/10.3758/s13428-020-01516-y>

</div>

<div id="ref-noto2018" class="csl-entry">

Noto, T., Zhou, G., Schuele, S., Templer, J., & Zelano, C. (2018). Automated analysis of breathing waveforms using BreathMetrics: A respiratory signal processing toolbox. *Chemical Senses*, *43*(8), 583–597. <https://doi.org/10.1093/chemse/bjy045>

</div>

<div id="ref-pimentel2017" class="csl-entry">

Pimentel, M. A. F., Johnson, A. E. W., Charlton, P. H., Birrenkott, D., Watkinson, P. J., Tarassenko, L., & Clifton, D. A. (2017). Toward a robust estimation of respiratory rate from pulse oximeters. *IEEE Transactions on Biomedical Engineering*, *64*(8), 1914–1923. <https://doi.org/10.1109/tbme.2016.2613124>

</div>

<div id="ref-schaefer2025" class="csl-entry">

Schaefer, M., Mathôt, S., Lundqvist, M., Lundström, J. N., & Arshamian, A. (2025). The pupillary respiratory‐phase response: Pupil size is smallest around inhalation onset and largest during exhalation. *The Journal of Physiology*, *603*(6), 1607–1625. <https://doi.org/10.1113/JP287205>

</div>

<div id="ref-schreiner2023" class="csl-entry">

Schreiner, T., Petzka, M., Staudigl, T., & Staresina, B. P. (2023). Respiration modulates sleep oscillations and memory reactivation in humans. *Nature Communications*, *14*(1), 8351. <https://doi.org/10.1038/s41467-023-43450-5>

</div>

<div id="ref-szymanski2025" class="csl-entry">

Szymański, J., Szefler, M., Karski, K., Krawczak, F., & Jankowski, D. (2025). Parallel datasets for classification of respiratory rhythm phases. *Scientific Data*, *12*(1), 346. <https://doi.org/10.1038/s41597-025-04625-5>

</div>

<div id="ref-vitazkova2024" class="csl-entry">

Vitazkova, D., Foltan, E., Kosnacova, H., Micjan, M., Donoval, M., Kuzma, A., Kopani, M., & Vavrinsky, E. (2024). Advances in respiratory monitoring: A comprehensive review of wearable and remote technologies. *Biosensors*, *14*(2), 90. <https://doi.org/10.3390/bios14020090>

</div>

</div>
