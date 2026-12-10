"""Build Paper 2: the two negative results.

Numbers come from results/p2_numbers.json, references from Paper 1's Crossref
bibliography.  Nothing is typed from memory except the prose.
"""

import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
_p1 = None
for _c in (os.path.join(HERE, "results"),
           os.path.join(HERE, "..", "01_Bounded_Biomarker", "results")):
    if os.path.exists(os.path.join(_c, "variants.json")):
        _p1 = _c
        break
P1 = _p1
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "manuscript")
os.makedirs(OUT, exist_ok=True)

N = json.load(open(os.path.join(RES, "p2_numbers.json")))
REFPOOL = {r["key"]: r["text"] for r in
           json.load(open(os.path.join(P1, "references_final.json")))["references"]}

FLOOR = N["floor"]
PI, LK, FL = N["pi"], N["slope"], N["threshold"]
LAT = N["latency"]
WS = N["window_sweep"]
CL = N["classes"]

NUM, ORDER = {}, []


def cite(*keys):
    for k in keys:
        if k not in NUM:
            ORDER.append(k)
            NUM[k] = len(ORDER)
    nums = sorted(NUM[k] for k in keys)
    parts, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(f"{nums[i]}-{nums[j]}" if j - i >= 2 else
                     ",".join(str(x) for x in nums[i:j + 1]))
        i = j + 1
    return "[" + ",".join(parts) + "]"


def pc(x):
    return f"{x*100:.0f}%"


def n2(x):
    return f"{x:.2f}"


doc = Document()
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(11)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for s in ("Heading 1", "Heading 2", "Heading 3"):
    doc.styles[s].font.name = "Times New Roman"
    doc.styles[s].font.color.rgb = RGBColor(0, 0, 0)

sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
for e in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
    setattr(sec, e, Inches(1.0))


def para(text, style=None, align="just", size=None, italic=False, after=6):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
    p.paragraph_format.space_after = Pt(after)
    return p


def head(text, level=1):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.space_before = Pt(12)
    h.paragraph_format.space_after = Pt(6)
    return h


# ---------------------------------------------------------------------- title
t = doc.add_paragraph()
r = t.add_run("Dose limiting on a single band-limited biomarker is "
              "model-specific and cannot be timed at the floor: two "
              "negative results")
r.bold, r.font.size = True, Pt(15)
t.alignment = WD_ALIGN_PARAGRAPH.LEFT
t.paragraph_format.space_after = Pt(10)

a = doc.add_paragraph()
r = a.add_run("Benjamin Goodluck Otuya")
r.font.size = Pt(11)
a.paragraph_format.space_after = Pt(2)

a = doc.add_paragraph()
r = a.add_run("Department of Physiology, Ahmadu Bello University, Zaria, "
              "Nigeria. ORCID 0009-0005-9583-6728")
r.italic, r.font.size = True, Pt(9.5)
a.paragraph_format.space_after = Pt(2)

a = doc.add_paragraph()
r = a.add_run("Correspondence: otuyabenjamin2000@gmail.com")
r.font.size = Pt(9.5)
a.paragraph_format.space_after = Pt(14)

# -------------------------------------------------------------------- abstract
head("Abstract", 1)
para(
    f"A closed-loop stimulator that uses a band-limited biomarker as its "
    f"target needs two things from that biomarker: it must separate doses, and "
    f"a controller must be able to find where separation stops, in time. We "
    f"test both and report a negative result for each. First, we ran "
    f"{N['n']} simulated patients through three designs that would, in "
    f"principle, stop at the dose where the band reaches its measurement floor: "
    f"proportional-integral control on the band, a slope watchdog, and a "
    f"threshold lock with confirmation. All three overshot. Terminal dose "
    f"exceeded the ground-truth floor by {n2(PI['low']['over'])} with "
    f"proportional-integral control alone, by {n2(LK['low']['over'])} with the "
    f"slope watchdog and by {n2(FL['low']['over'])} with the threshold lock, "
    f"leaving residual tissue activity below 25% of baseline in "
    f"{pc(PI['low_deep'])}, {pc(LK['low_deep'])} and {pc(FL['low_deep'])} of "
    f"patients. Freezing was detected {n2(LAT['slope'][0])} and "
    f"{n2(LAT['threshold'][0])} dose units late. A three-fold reduction in "
    f"estimator noise leaves the lateness at about 0.17 dose units: the limit "
    f"is geometric rather than statistical, because near the floor the estimate "
    f"sits only about 2.5 standard errors below the threshold that triggers "
    f"freezing. Second, the dose signature these designs rely on survives in "
    f"only one of five model classes. Additive drive collapses band and "
    f"broadband together; a piecewise-linear variant never sustains a 20 Hz "
    f"rhythm; a Stuart-Landau variant has broadband rising with dose; a "
    f"200-oscillator Kuramoto pool loses the band without losing broadband. "
    f"Single-channel dose limiting is therefore neither a solved engineering "
    f"problem nor a generic property of stimulation, and reports of it should "
    f"name the model class and the detection window.",
    size=10.5)

para("Keywords: closed-loop stimulation; dose limiting; biomarker saturation; "
     "detection latency; model dependence; negative result", size=10, after=12)

# ---------------------------------------------------------------- introduction
head("1. Introduction", 1)
para(
    "Adaptive deep brain stimulation adjusts amplitude from a band-limited "
    "feature of the recorded spectrum, most often beta power in the subthalamic "
    f"nucleus {cite('little2013', 'velisar2019', 'bocci2021', 'tinkhauser2017')}. "
    "The band is used because beta power falls when stimulation is delivered "
    "and rises again when it is withdrawn "
    f"{cite('kuhn2008', 'brown2003')}, which makes it a usable error signal for "
    "a servo. "
    "The designs differ in threshold, in dwell time and in whether they respond "
    "to bursts or to mean power, but they share an implicit assumption: that the "
    "band score identifies a dose, and that a device can locate the dose at "
    "which further stimulation stops being useful. Both halves of that "
    "assumption are engineering claims rather than clinical ones, and both can "
    f"be tested {cite('bouthour2019', 'parastar2017')}. Several controller "
    f"designs have been proposed and compared inside shared simulated "
    f"environments {cite('gao2020', 'lu2020', 'coventry2023', 'steffen2024')}.")

para(
    "The first half is a question about the biomarker: does the score still "
    "change when the dose changes? Band power is bounded below by the noise of "
    "the recording, so at some amplitude it must stop falling, and if broadband "
    "activity keeps falling beyond that point then the band score ceases to "
    "separate doses that differ physiologically. This was shown in a companion "
    "model (Otuya, submitted to Journal of Neural Engineering), where band "
    "power reached the recording floor at 36% of the dose "
    "range while the amplitude of activity went on falling by a factor of 37. "
    "The "
    "control consequence is that a reward or a setpoint built on the band "
    "cannot rank doses above that floor.")

para(
    "The second half is a question about the controller: even granting the "
    "biomarker, can a device find the floor while it is still below it? A "
    "controller that crosses the floor and only then notices has already "
    "delivered the excess, and the size of the excess depends on how long "
    "detection takes. This is the part usually left implicit: closed-loop "
    "studies report symptom scores and stimulation time, not the distance "
    "between the dose at which the device froze and the dose it should have "
    f"frozen at {cite('kuzmina2025', 'gao2022')}. Recent work has begun to "
    f"compare controllers inside shared environments {cite('ravivarapu2025')}, "
    "which makes such distances measurable, but the reference dose is usually "
    "defined by the controller's own target rather than by an independent "
    "ground truth.")

para(
    "This paper reports two negative results, one for each half. The first is "
    "that three plausible designs for stopping at the floor all fail, by "
    "comparable margins, and that the failure does not shrink when the "
    "estimator is improved. The second is that the dose signature those "
    "designs depend on appears in one of five model classes we tested and "
    "disappears, in a different way, in the other four. Neither result "
    "overturns closed-loop stimulation as a clinical method; both constrain "
    "what can currently be claimed for single-channel dose limiting, and both "
    "are reported here because negative results of this kind are rarely "
    "published and therefore tend to be repeated.")

# --------------------------------------------------------------------- methods
head("2. Methods", 1)
head("2.1 Model", 2)
para(
    "The model is the delay-coupled excitatory-inhibitory rate system used in "
    "the companion study (Otuya, submitted to Journal of Neural Engineering), "
    "reproduced here so that this paper is self-contained. "
    "Two populations, excitatory E and inhibitory I, are coupled through a "
    "delayed self-excitatory loop and settle into a limit cycle near 23 Hz at "
    f"zero stimulation; the formulation follows the Wilson-Cowan and "
    f"Jansen-Rit tradition of coupled rate models {cite('wilson1972', 'jansen1995', 'mackey1977')}, "
    "and the shunting form follows the standard account of how extracellular "
    f"stimulation both recruits and suppresses a population {cite('dostrovsky2002', 'herrington2016')}. "
    "Stimulation enters as a shunting conductance rather than as an additive "
    "drive, g = 1 + K a, so that increasing amplitude increases the leak of both "
    "populations without injecting current. This choice matters for what "
    "follows: additive drive was tested separately and behaves differently "
    "(Section 3.3).")

head("2.2 Simulated patients and the ground-truth floor", 2)
para(
    f"Each of the {N['n']} simulated patients was given its own electrode-tissue "
    f"coupling, drawn uniformly from 0.70 to 1.40, which sets how much "
    f"effective amplitude a given command produces. Network parameters were held "
    f"fixed. For each patient a noiseless dose ramp was computed first, and the "
    f"ground-truth floor was defined as the first command at which band power "
    f"came within 15% of the measurement floor. Over the cohort the floor fell "
    f"between {n2(FLOOR['min'])} and {n2(FLOOR['max'])} with a mean of "
    f"{n2(FLOOR['mean'])} and a standard deviation of {n2(FLOOR['sd'])}, so a "
    f"single fixed dose cannot be correct for all patients and the controller "
    f"has a real problem to solve.")

head("2.3 Estimator", 2)
para(
    "Every measurement is a three-second segment of the simulated field, "
    "spectrally estimated and normalised to the patient's unstimulated band "
    "power. Measurement noise is pink and scaled so that the band estimate "
    "carries about 3% fractional noise, which is optimistic relative to "
    "implanted recordings but keeps the exercise focused on the controller "
    "rather than on the sensor. Band power is integrated over the beta range "
    "and broadband activity over 2 to 45 Hz.")

head("2.4 Controllers", 2)
para(
    "Three designs were run on the same patients and the same noise. The first "
    "is proportional-integral control on band power with kp = 0.05 and "
    "ki = 0.002, which is the natural implementation of a setpoint on a "
    "biomarker. The second adds a slope watchdog: freezing is triggered when "
    "the band estimate has been flat across a six-tick window, the tissue "
    "estimate has not, and no single step exceeded half the flatness "
    "tolerance. The third replaces slope estimation with the device's own "
    "measurement floor: freezing is triggered when band power stays below "
    "1.10 times the floor for four consecutive ticks. The first design has no "
    "freezing mechanism at all by construction and serves as the control. "
    "Commands are bounded at 1.2 while the ground-truth ramp covers 0 to 1.0, "
    "so a controller may run past the range over which the floor was defined; "
    "the effective amplitude delivered to the tissue is capped at 1.0.")

head("2.5 Metrics", 2)
para(
    "For each patient we recorded the terminal dose, the overshoot of that dose "
    "above the ground-truth floor, the residual tissue activity at the terminal "
    "dose, whether the residual fell below 25% of the unstimulated value "
    "(called deep suppression here), whether the watchdog fired, and the "
    "detection latency, defined as the dose at which the watchdog fired minus "
    "the ground-truth floor. Latency is only defined for patients in which the "
    "watchdog fired, and the number is reported alongside each latency.")

head("2.6 Window sweep", 2)
para(
    "Because the latency could in principle be a statistical artefact of a "
    "noisy estimate, the threshold lock was rerun with measurement windows of "
    "1.5, 3 and 6 s on a subset of 30 patients. A longer window lowers the "
    "standard deviation of the band estimate roughly with the square root of "
    "the window length, so if the lateness were noise-limited it should fall "
    "by a factor of two between the shortest and the longest window.")

head("2.7 Model classes", 2)
para(
    "To test whether the dose signature is a property of stimulation or a "
    "property of one model, the same dose sweep was run in five classes, each "
    "calibrated so that at zero stimulation the band power and the peak "
    "frequency matched the reference model: the shunting rate model itself, an "
    "additive-drive rate model, a piecewise-linear rate model, a Stuart-Landau "
    "oscillator, and a pool of 200 Kuramoto oscillators near 22 Hz driven "
    "through a phase-diffusing input rather than a shunting conductance. For "
    "each class we ask whether band power reaches its floor while broadband "
    "activity is still falling, which is the property the controllers rely on.")

head("2.8 Data audit", 2)
para(
    "Before designing any validation, the public archives were checked for a "
    "human recording that pairs a stepped stimulation amplitude with a local "
    "field potential. Twelve keyword queries were run against OpenNeuro, "
    "the NEMAR catalogue was read directly, and two PhysioNet anaesthesia "
    "collections were inspected. The result is reported in Section 3.4 because "
    "it constrains what this paper can claim.")

# --------------------------------------------------------------------- results
head("3. Results", 1)
head("3.1 All three designs cross the floor", 2)
para(
    f"With the setpoint placed below the floor, so that the controller has every "
    f"reason to keep climbing, proportional-integral control alone settled at "
    f"{n2(PI['low']['dose'])}, which is {n2(PI['low']['over'])} above the dose "
    f"the patient actually needed, and left residual activity at "
    f"{n2(PI['low']['health'])} of baseline (Table 1, Figure 1A). Deep "
    f"suppression occurred in {pc(PI['low_deep'])} of patients. The slope "
    f"watchdog fired in {pc(LK['low_fired'])} of patients and cut the terminal "
    f"dose to {n2(LK['low']['dose'])}, an overshoot of {n2(LK['low']['over'])}; "
    f"deep suppression fell to {pc(LK['low_deep'])}. The threshold lock fired "
    f"in {pc(FL['low_fired'])} of patients, settled at "
    f"{n2(FL['low']['dose'])} and left deep suppression in {pc(FL['low_deep'])}.")

para(
    "Neither watchdog is a failure of tuning in the ordinary sense: both cut "
    "overshoot by roughly a quarter to a third, and both fire in the majority "
    "of patients. What they do not do is stop at the floor. The floor sits at "
    f"{n2(FLOOR['mean'])} on average and the best design settles at "
    f"{n2(min(FL['low']['dose'], LK['low']['dose']))}, which is still outside "
    "it, and the difference is largest exactly where the floor is lowest, "
    "because the same absolute detection delay is a larger fraction of a "
    "smaller dose range.")

para(
    "A secondary set of runs places the setpoint at the floor rather than "
    "below it, which is what a device with a realistic target would do. "
    f"Overshoot then falls to {n2(PI['set']['over'])}, "
    f"{n2(LK['set']['over'])} and {n2(FL['set']['over'])} for the three "
    f"designs, and deep suppression to {pc(PI['set_deep'])}, "
    f"{pc(LK['set_deep'])} and {pc(FL['set_deep'])}. The gap between the two "
    "setpoints is itself informative: much of the apparent safety of a band "
    "controller comes from aiming at a target that is already above the point "
    "where the band stops meaning anything.")

head("3.2 The lateness is geometric, not statistical", 2)
para(
    f"Freezing was detected {n2(LAT['slope'][0])} (SD {n2(LAT['slope'][1])}, "
    f"n = {LAT['slope'][2]}) and {n2(LAT['threshold'][0])} "
    f"(SD {n2(LAT['threshold'][1])}, n = {LAT['threshold'][2]}) dose units late "
    "for the two watchdogs, which is about 60% of the floor dose itself. "
    "If that were a consequence of a noisy estimate, lengthening the "
    "measurement window should shorten it. It does not (Table 2). Going from "
    f"1.5 s to 6 s windows divides the standard deviation of the band estimate "
    f"by {WS[0]['beta_sd']/WS[2]['beta_sd']:.1f}, from {WS[0]['beta_sd']:.4f} "
    f"to {WS[2]['beta_sd']:.4f}, and the lateness moves from "
    f"{n2(WS[0]['latency'])} to {n2(WS[2]['latency'])} through "
    f"{n2(WS[1]['latency'])} at 3 s, while the deep-suppression rate falls from "
    f"{pc(WS[0]['deep'])} to {pc(WS[2]['deep'])}, never below "
    f"{pc(min(w['deep'] for w in WS))}. Only the rate of firing improves, from "
    f"{pc(WS[0]['fired'])} to {pc(WS[2]['fired'])}.")

para(
    "The reason is a resolution argument rather than a variance argument. "
    "Close to the floor the band estimate sits at about 0.055 with a standard "
    "error near 0.009, while the threshold that triggers freezing is 0.030 to "
    "0.033, so the two are roughly two and a half standard errors apart. A "
    "device that requires confirmation before freezing must therefore "
    "accumulate evidence across several windows, and each window costs dose. "
    "Shortening the waiting period risks a premature freeze; lengthening it "
    "guarantees an overshoot. There is no window length at which both are "
    "avoided, which is what makes the limit geometric.")

head("3.3 The signature does not survive a change of model class", 2)
para(
    f"In the reference model the band reaches the floor at a = {n2(CL['shunt_rate']['a_floor'])} "
    f"and broadband activity continues from {n2(CL['shunt_rate']['bb_at_floor'])} "
    f"down to {n2(CL['shunt_rate']['bb_end'])}, a fall of "
    f"{CL['shunt_rate']['bb_at_floor']/CL['shunt_rate']['bb_end']:.0f}-fold over "
    "the part of the sweep where the band is flat. The other four classes do "
    "not reproduce this ordering (Table 3, Figure 2).")

para(
    f"With additive drive the whole spectrum collapses instead: the band reaches "
    f"its floor at a = {n2(CL['additive']['a_floor'])} and broadband is already "
    f"at {CL['additive']['bb_end']:.3f}, so the two fall together and there is "
    f"no interval over which one is flat while the other is informative. The "
    f"peak frequency also drops from 23 Hz to about 2.4 Hz, which means the "
    f"band is no longer measuring a rhythm at all. In the piecewise-linear "
    f"variant the network never sustains a 20 Hz oscillation at any amplitude "
    f"(the peak stays between {CL['piecewise']['peak_min']:.1f} and "
    f"{CL['piecewise']['peak_max']:.1f} Hz), so band power is a statistic of "
    f"noise and its apparent floor is an artefact of the estimator. "
    f"The Stuart-Landau variant moves in the opposite direction, with broadband "
    f"rising from {n2(CL['landau']['bb_at_floor'])} to {n2(CL['landau']['bb_end'])} "
    f"as the band falls; a controller constrained on broadband would be pushed "
    f"downward, not upward. The Kuramoto pool loses the band "
    f"({n2(CL['kuramoto']['beta_min'])} of baseline) while broadband barely "
    f"moves ({n2(CL['kuramoto']['bb_at_floor'])} to {n2(CL['kuramoto']['bb_end'])}), "
    f"so the band stops separating doses and no second quantity takes over. "
    f"In that class tissue activity is also unchanged, which means the model "
    f"does not represent the phenomenon at all rather than misplacing it.")

para(
    "Only one class out of five produces a flat band with a still-falling "
    "broadband, and the property depends on the mechanism inside that class: "
    "the rhythm must relocate out of the band before the mean activity falls, "
    "which happens when stimulation shunts the loop rather than driving it. "
    "This does not invalidate the reference result, but it does mean the result "
    "is a statement about a class of models rather than about stimulation in "
    "general, and any claim built on it inherits that qualification.")

head("3.4 There is no public human ladder to test against", 2)
para(
    "The archives contain human recordings with stimulation on and off, but "
    "not, so far as we could find, a recording that pairs a stepped stimulation "
    "current with a local field potential. Of twelve keyword queries against "
    "OpenNeuro, none returned a dataset containing both a stimulation amplitude "
    "ladder and an intracranial channel; the Parkinson collections that do hold "
    "stimulation recordings hold them at clinical settings with a binary on/off "
    "marker, and in the one dataset we opened the marker channel is indeed "
    "binary while the apparent amplitude information in the artefact is "
    "electrode drift rather than a step ladder. Archive-level metadata for the "
    f"collections that remain is distributed through a common infrastructure {cite('delorme2022')}, "
    "which is how the absence was established across catalogues rather than "
    "one dataset at a time. Two PhysioNet anaesthesia "
    "collections do carry a dose axis in the form of an effect-site "
    "concentration, which would allow the question to be asked of a different "
    "device, but both require credentialed access and one requires the authors' "
    "approval in addition.")

para(
    "This absence is why the results above are simulation results. It is also "
    "why the two negative results matter for practice: a device company "
    "considering a single-channel dose limit has, at present, no public dataset "
    "on which to establish that the limit fires at the right dose, and the "
    "simulation evidence says it would not.")

# ---------------------------------------------------------------- discussion
head("4. Discussion", 1)
para(
    "The two results answer different questions and fail in different ways. "
    "The controller result is a timing failure: the device can tell that the "
    "band has flattened, but only after it has passed the point at which "
    "freezing would have helped, and no measurement window avoids both an "
    "early and a late decision. The model-class result is an identification "
    "failure: outside one class of models the quantity that is supposed to be "
    "flat while another falls is not flat while another falls, so the "
    "controller has nothing to detect in the first place.")

para(
    "The timing failure has a simple geometry. The estimate of band power "
    "approaches its floor asymptotically, and its uncertainty does not shrink "
    "with dose, so the signal-to-threshold distance in the neighbourhood of "
    "the floor is fixed by the noise level of the recording and the width of "
    "the band. Any freeze rule that requires confirmation sits on one side of "
    "that distance: too little confirmation and the rule fires on noise before "
    "the floor, too much and it fires after. The best trade we found leaves "
    "roughly 40% of patients in deep suppression at a 6 s window, which is "
    "better than the 100% seen at 1.5 s but still not a safety layer in any "
    "clinical sense.")

para(
    "This is not an argument against closed-loop stimulation, and it is worth "
    "being explicit about what it is not. Devices that titrate continuously "
    "against a band target, without any intention of stopping at a floor, are "
    f"not affected by either result {cite('little2013', 'velisar2019')}. Nor "
    "does the model-class result say that the band is useless: it says that the "
    "specific ordering on which a dose limit depends, band floor first and "
    "broadband floor later, is not a consequence of stimulation as such. A "
    "device that used two independent quantities, for instance a band score and "
    "a measure of preserved activity taken from a different signal, would not "
    "need this ordering and would not inherit either negative result; the "
    "difficulty there is that the second quantity must be measurable through "
    "the same artefact, which is a separate engineering problem.")

para(
    "The clinical reading is narrow but real. In patients, amplitude is chosen "
    "as a compromise between symptom relief and side effects, and side effects "
    f"are the term that keeps changing when the band does not {cite('schuepbach2013', 'weaver2012')}. "
    "A single-channel dose limit is an attempt to supply that term from the "
    "recording, and the results here say that the attempt, in the form usually "
    "proposed, arrives too late and in most model classes has nothing to "
    "detect. Where a genuine side-effect signal is available, even an indirect "
    "one such as speech or tremor monitoring, the limit should be built on it "
    "instead, because that term is not bounded by the recording floor.")

para(
    "There is also a methodological point. Negative results of this kind are "
    "rarely published, and the field consequently accumulates designs that are "
    "tested on symptom scores rather than on the distance between the dose a "
    "device chose and the dose it should have chosen. Reporting that distance, "
    "against an independently defined floor, is cheap and would make closed-loop "
    "comparisons considerably more informative than they are at present.")

# ---------------------------------------------------------------- limitations
head("5. Limitations", 1)
para(
    "Four limitations bound what these results establish. First, the reference "
    "model is a rate model without spikes, so the frequency relocation that "
    "produces the flat band is a property of that loop and not of a spiking "
    "network; a spiking excitatory-inhibitory pair would be the natural next "
    "test and we have not run one. Second, the controllers examined are "
    "deliberately simple, and a model-predictive or learned controller might "
    "do better on the same plant; what the results establish is that the "
    "obvious designs fail, not that no design can succeed. Third, the noise "
    "model is pink and its level is set to 3% fractional error, which is "
    "optimistic for an implanted sensor; a noisier sensor would not remove the "
    "lateness, but it would change the constants. Fourth, and most important, "
    "none of this is tested on human recordings, because no public dataset "
    "pairs a stepped current with an intracranial recording; the human studies "
    "that do exist report that spectral changes depend on stimulation "
    f"intensity {cite('wiest2023md', 'wiest2023elife')} but were not designed "
    "to locate two floors, and we did not attempt such an analysis here.")

# ----------------------------------------------------------------- conclusion
head("6. Conclusion", 1)
para(
    "A dose limit built on one band-limited biomarker fails in two ways that "
    "are easy to miss when only symptom scores are reported. It fires late, "
    "because the estimate near the floor is only a few standard errors from the "
    "threshold and confirmation costs dose; and outside one class of models it "
    "has nothing to fire on, because the flat-band-with-falling-broadband "
    "signature is not reproduced by additive drive, by piecewise dynamics, by "
    "a phase oscillator, or by a Kuramoto pool. Single-channel dose limiting "
    "should therefore be described as an open problem with a stated model "
    "class and a measured detection latency, rather than as a solved feature "
    "of adaptive stimulation.")

# -------------------------------------------------------------------- figures
head("Figures", 1)
for name, cap in (
        ("Fig1_safety_layer.png",
         "Figure 1. Closed-loop behaviour in 100 simulated patients. (A) Terminal "
         "command against the ground-truth floor for the three designs; the diagonal "
         "is exact stopping. (B) Dose trajectories for one patient, with the floor "
         "marked. (C) Rate of deep suppression. (D) Distribution of the dose already "
         "delivered past the floor when the watchdog fired."),
        ("Fig2_model_classes.png",
         "Figure 2. The dose signature in five model classes. (A) Band power "
         "relative to zero stimulation. (B) Broadband activity over the same sweep. "
         "Only the shunting rate model (black) shows a flat band with broadband "
         "still falling; the piecewise variant never sustains a 20 Hz rhythm and "
         "its spectrum is therefore not interpretable as a band score.")):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.add_run().add_picture(os.path.join(FIG, name), width=Inches(6.1))
    para(cap, size=9, align="left", after=12)

# --------------------------------------------------------------------- tables
def table(title, header, rows, widths=None, note=None):
    head(title, 3)
    tb = doc.add_table(rows=1, cols=len(header))
    tb.style = "Table Grid"
    for i, h in enumerate(header):
        c = tb.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold, r.font.size = True, Pt(9)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = tb.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(9)
            cells[i].paragraphs[0].alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER)
    if widths:
        for row in tb.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    if note:
        para(note, size=8.5, after=10)


head("Tables", 1)
table(
    "Table 1. Three designs, one plant, one ground truth.",
    ["Design", "Terminal dose", "Overshoot", "Residual tissue",
     "Deep suppression", "Fired", "Latency"],
    [["Proportional-integral",
      n2(PI["low"]["dose"]), n2(PI["low"]["over"]), n2(PI["low"]["health"]),
      pc(PI["low_deep"]), "n/a", "n/a"],
     ["Plus slope watchdog",
      n2(LK["low"]["dose"]), n2(LK["low"]["over"]), n2(LK["low"]["health"]),
      pc(LK["low_deep"]), pc(LK["low_fired"]),
      f"{n2(LAT['slope'][0])} ± {n2(LAT['slope'][1])}"],
     ["Plus floor threshold lock",
      n2(FL["low"]["dose"]), n2(FL["low"]["over"]), n2(FL["low"]["health"]),
      pc(FL["low_deep"]), pc(FL["low_fired"]),
      f"{n2(LAT['threshold'][0])} ± {n2(LAT['threshold'][1])}"]],
    widths=[1.5, 1.0, 0.9, 1.0, 1.1, 0.7, 1.0],
    note=f"Setpoint 0.01, below the mean floor of {n2(FLOOR['mean'])}; n = "
         f"{N['n']} patients. Overshoot and latency are in dose units; residual "
         f"tissue is the fraction of unstimulated broadband activity left; deep "
         f"suppression is the fraction of patients below 25% residual.")

table(
    "Table 2. Window sweep of the floor threshold lock.",
    ["Window (s)", "Band SD", "Latency", "Overshoot", "Deep suppression",
     "Fired"],
    [[str(int(w["window"])) if float(w["window"]).is_integer()
      else f"{w['window']:.1f}", f"{w['beta_sd']:.4f}", n2(w["latency"]),
      n2(w["over"]), pc(w["deep"]), pc(w["fired"])] for w in WS],
    widths=[1.0, 0.9, 0.9, 1.0, 1.4, 0.8],
    note="n = 30 patients per window; band SD is the standard deviation of the "
         "normalised band estimate; latency in dose units. The three-fold "
         "reduction in estimator noise does not reduce lateness.")

table(
    "Table 3. Does the dose signature survive a change of model class?",
    ["Model class", "Band floor at", "Broadband at floor", "Broadband at end",
     "Verdict"],
    [["Shunting rate (reference)", n2(CL["shunt_rate"]["a_floor"]),
      n2(CL["shunt_rate"]["bb_at_floor"]), n2(CL["shunt_rate"]["bb_end"]),
      "signature present"],
     ["Additive drive", n2(CL["additive"]["a_floor"]),
      n2(CL["additive"]["bb_at_floor"]), n2(CL["additive"]["bb_end"]),
      "both collapse together"],
     ["Piecewise linear", n2(CL["piecewise"]["a_floor"]),
      n2(CL["piecewise"]["bb_at_floor"]), n2(CL["piecewise"]["bb_end"]),
      "no sustained rhythm"],
     ["Stuart-Landau", n2(CL["landau"]["a_floor"]),
      n2(CL["landau"]["bb_at_floor"]), n2(CL["landau"]["bb_end"]),
      "broadband rises"],
     ["Kuramoto pool (200)", n2(CL["kuramoto"]["a_floor"]),
      n2(CL["kuramoto"]["bb_at_floor"]), n2(CL["kuramoto"]["bb_end"]),
      "band lost, broadband intact"]],
    widths=[1.7, 1.0, 1.2, 1.1, 1.5],
    note="All values normalised to zero stimulation. The reference row is the "
         "only one in which the band is flat while broadband still falls.")

# -------------------------------------------------------------------- refs
refs = [REFPOOL[k] for k in ORDER]
head("References", 1)
for i, t in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(f"[{i}] {t}")
    r.font.size = Pt(9)

# --------------------------------------------------------------- declarations
head("Declarations", 1)
para("Author contributions: B.G.O. conceived the study, wrote the simulation and "
     "analysis code, ran the experiments, and wrote the manuscript.", size=9.5)
para("Competing interests: none declared.", size=9.5)
para("Funding: no specific grant from any funding agency.", size=9.5)
para("Data and code availability: the scripts that produce every number and "
     "figure in this paper are in the repository at "
     "https://github.com/Benjaminotuya1/sim2real-audit (repository sim2real-audit).", size=9.5)
para("Related manuscripts. This paper is the second of three from the same author. The "
     "first reports that a bounded biomarker lets a controller settle in its flat region; "
     "the third prices that blindness in delivered charge and battery life. Both are under "
     "separate submission, so they are not cited as references, and the shared model is "
     "reproduced here in Section 2.1 so that this paper stands alone. The overlap and the "
     "submission order are disclosed to the editors in the cover letter.", size=9.5)

doc.save(os.path.join(OUT, "Paper2_Manuscript.docx"))
print("saved", os.path.join(OUT, "Paper2_Manuscript.docx"))
print("citations used:", len(ORDER), "of", len(REFPOOL))
missing = [k for k in ORDER if k not in REFPOOL]
print("missing refs:", missing)



