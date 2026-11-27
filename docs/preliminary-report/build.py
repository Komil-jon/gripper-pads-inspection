"""Fill the Canvas preliminary-report template with the rewritten report."""
import copy, re, sys
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_COLOR_INDEX
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from lxml import etree

TEMPLATE, FIGS, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
doc = Document(TEMPLATE)
body = doc.element.body
tpl = [copy.deepcopy(p._p) for p in doc.paragraphs]
sectPr = body.find(qn("w:sectPr"))
for el in list(body):
    if el is not sectPr:
        body.remove(el)

# ---------------------------------------------------------------- references
REFS = {
 "bialek": "Białek M, Rybarczyk D. Research on the operational properties of the soft gripper pads. Sci Rep. 2024;14:32133. DOI: 10.1038/s41598-024-83956-6. Accessed 21 November 2026.",
 "kargar": "Kargar SM, Berselli G. Enhancing gripping stability for delicate object handling: frictional insights into textured soft pads. Int J Adv Manuf Technol. 2025;140:6413–24. DOI: 10.1007/s00170-025-16625-1. Accessed 17 November 2026.",
 "ocado": "Hallock DG (Ocado Innovation Ltd). Detection and measurement of wear of robotic manipulator touch points. US Patent 11,691,301 B2. 2023. https://patents.google.com/patent/US11691301B2/en. No DOI assigned. Accessed 21 November 2026.",
 "robotiq": "Robotiq. Support and downloads: gripper fingertip CAD files [online database]. https://robotiq.com/support. No DOI assigned. Accessed 15 October 2026.",
 "mvtec": "Bergmann P, Batzner K, Fauser M, Sattlegger D, Steger C. The MVTec anomaly detection dataset: a comprehensive real-world dataset for unsupervised anomaly detection. Int J Comput Vis. 2021;129:1038–59. DOI: 10.1007/s11263-020-01400-4. Accessed 9 November 2026.",
 "patchcore": "Roth K, Pemula L, Zepeda J, Schölkopf B, Brox T, Gehler P. Towards total recall in industrial anomaly detection. In: Proc IEEE/CVF Conf Comput Vis Pattern Recognit (CVPR). 2022. p. 14298–308. DOI: 10.1109/CVPR52688.2022.01392. Accessed 9 November 2026.",
 "unet": "Ronneberger O, Fischer P, Brox T. U-Net: convolutional networks for biomedical image segmentation. In: Med Image Comput Comput Assist Interv (MICCAI). LNCS 9351. 2015. p. 234–41. DOI: 10.1007/978-3-319-24574-4_28. Accessed 9 November 2026.",
 "mvtec3d": "Bergmann P, Jin X, Sattlegger D, Steger C. The MVTec 3D-AD dataset for unsupervised 3D anomaly detection and localization. In: Proc 17th Int Joint Conf Comput Vis Imaging Comput Graph Theory Appl (VISAPP). 2022. p. 202–13. DOI: 10.5220/0010865000003124. Accessed 9 November 2026.",
 "m3dm": "Wang Y, Peng J, Zhang J, Yi R, Wang Y, Wang C. Multimodal industrial anomaly detection via hybrid fusion. In: Proc IEEE/CVF Conf Comput Vis Pattern Recognit (CVPR). 2023. p. 8032–41. DOI: 10.1109/CVPR52729.2023.00776. Accessed 16 November 2026.",
 "xiong": "Xiong Z, Li Q, Mao Q, Zou Q. A 3D laser profiling system for rail surface defect detection. Sensors. 2017;17(8):1791. DOI: 10.3390/s17081791. Accessed 21 November 2026.",
 "stewart": "Zhang D, Entezami M, Stewart E, Roberts C, Yu D. A novel Doppler effect reduction method for wayside acoustic train bearing fault detection systems. Appl Acoust. 2019;145:112–24. DOI: 10.1016/j.apacoust.2018.09.017. Accessed 21 November 2026.",
 "lim": "Lim Y, Choi W, Park Y, Oh S, Kim Y, Park J. A novel one-body dual laser profile based vibration compensation in 3D scanning. Measurement. 2018;130:455–66. DOI: 10.1016/j.measurement.2018.08.034. Accessed 21 November 2026.",
 "khosravani": "Khosravani MR, Zolfagharian A. Fracture and load-carrying capacity of 3D-printed cracked components. Extreme Mech Lett. 2020;37:100692. DOI: 10.1016/j.eml.2020.100692. Accessed 16 November 2026.",
 "xydas": "Xydas N, Kao I. Modeling of contact mechanics and friction limit surfaces for soft fingers in robotics, with experimental results. Int J Robot Res. 1999;18(9):941–50. DOI: 10.1177/02783649922066673. Accessed 16 November 2026.",
 "repo": "Kosimov K. Gripper pads inspection: project repository, datasets, results and CAD [software and data]. 2026. https://github.com/Komil-jon/gripper-pads-inspection. No DOI assigned. Accessed 21 November 2026.",
 "tobin": "Tobin J, Fong R, Ray A, Schneider J, Zaremba W, Abbeel P. Domain randomization for transferring deep neural networks from simulation to the real world. In: Proc IEEE/RSJ Int Conf Intell Robots Syst (IROS). 2017. p. 23–30. DOI: 10.1109/IROS.2017.8202133. Accessed 21 November 2026.",
 "yolo": "Jocher G, Qiu J. Ultralytics YOLO11 [software]. Version 11.0.0. 2024. https://docs.ultralytics.com/models/yolo11/. No DOI assigned. Accessed 9 November 2026.",
 "zhang": "Zhang Z. A flexible new technique for camera calibration. IEEE Trans Pattern Anal Mach Intell. 2000;22(11):1330–4. DOI: 10.1109/34.888718. Accessed 21 November 2026.",
 "manual": "Micro-Epsilon. scanCONTROL 2700/2710/2750 instruction manual [data sheet/manual]. https://www.micro-epsilon.pl/download/man--scancontrol-2700--en.pdf. No DOI assigned. Accessed 13 November 2026.",
 "icp": "Besl PJ, McKay ND. A method for registration of 3-D shapes. IEEE Trans Pattern Anal Mach Intell. 1992;14(2):239–56. DOI: 10.1109/34.121791. Accessed 16 November 2026.",
 "genai_old": "Drafting earlier report versions, figures, label drafts, training and station code (2026). OpenAI ChatGPT and Codex. 3–18 November. Prompts 1–5 in Generative AI appendix.",
 "genai_new": "Rewriting and laying out the preliminary report (2026). Anthropic Claude Opus 5.5 (Claude Code). 21 November. Prompts 6–11 in Generative AI appendix.",
}
order = []
def cite(text):
    def sub(m):
        nums = []
        for k in m.group(1).split(","):
            k = k.strip()
            if k not in order:
                order.append(k)
            nums.append(str(order.index(k) + 1))
        return "[" + ",".join(nums) + "]"
    return re.sub(r"(?<![_^])\{([a-z0-9_, ]+)\}", sub, text)

# ---------------------------------------------------------------- helpers
WORDS = {"main": 0, "captions": 0}
CAPTION_MARKS = []
SECTION_MARKS = []
def count(text):
    WORDS["main"] += len(re.findall(r"[A-Za-z0-9][A-Za-z0-9’'\-–./%]*", text))

def para(text, style="Normal", align=None, counted=True, size=None, space_after=None, italic=False, keep_next=False):
    text = cite(text)
    p = doc.add_paragraph(style=style)
    parts = re.split(r"(\*\*.+?\*\*|_\{.+?\}|\^\{.+?\}|\$[^$]+\$)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("_{"):
            r = p.add_run(part[2:-1]); r.font.subscript = True
        elif part.startswith("^{"):
            r = p.add_run(part[2:-1]); r.font.superscript = True
        elif part.startswith("$"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if size: r.font.size = Pt(size)
        if italic: r.italic = True
    if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if align == "justify": p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if space_after is not None: p.paragraph_format.space_after = Pt(space_after)
    if keep_next: p.paragraph_format.keep_with_next = True
    if counted:
        count(re.sub(r"\*\*|[_^]\{|\}|\$", "", text))
    return p

def heading_from_tpl(idx, new_text=None):
    SECTION_MARKS.append((idx, WORDS["main"], WORDS["captions"]))
    el = copy.deepcopy(tpl[idx])
    if new_text is not None:
        runs = el.findall(qn("w:r"))
        for r in runs[1:]:
            el.remove(r)
        for t in runs[0].findall(qn("w:t")):
            runs[0].remove(t)
        for tab in runs[0].findall(qn("w:tab")):
            runs[0].remove(tab)
        bits = new_text.split("\t")
        for i, b in enumerate(bits):
            if i:
                runs[0].append(etree.SubElement(runs[0], qn("w:tab")))
            t = etree.SubElement(runs[0], qn("w:t")); t.text = b
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    sectPr.addprevious(el)
    return el

def tpl_text(i):
    return "".join(t.text or "" for t in tpl[i].iter(qn("w:t")))

def figure(path, width_cm, caption):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(FIGS / path), width=Cm(width_cm))
    n0 = WORDS["main"]; para(caption, space_after=10); WORDS["captions"] += WORDS["main"] - n0

def numbered(items, counted=True):
    for i, t in enumerate(items, 1):
        p = para(f"{i}. {t}", counted=counted, space_after=2)
        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.space_after = Pt(8)

def table(rows, caption, widths=None, counted_text=False):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.text = ""
            r = c.paragraphs[0].add_run(str(val)); r.font.size = Pt(10.5); r.bold = (i == 0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].paragraph_format.keep_with_next = True
            if j > 0: c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if widths: c.width = Cm(widths[j])
    for row in t.rows:
        row.cells[0]._tc.get_or_add_tcPr()
    n0 = WORDS["main"]; p = para(caption, space_after=10); WORDS["captions"] += WORDS["main"] - n0
    p.paragraph_format.space_before = Pt(4)
    return t

# ---- OMML equations
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
def mr(text, plain=False):
    s = f'<m:r xmlns:m="{M}" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    if plain: s += '<m:rPr><m:sty m:val="p"/></m:rPr>'
    s += '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:sz w:val="22"/></w:rPr>'
    return s + f'<m:t xml:space="preserve">{text}</m:t></m:r>'
def frac(n, d): return f"<m:f><m:num>{n}</m:num><m:den>{d}</m:den></m:f>"
def sub(b, s): return f"<m:sSub><m:e>{b}</m:e><m:sub>{s}</m:sub></m:sSub>"
def sup(b, s): return f"<m:sSup><m:e>{b}</m:e><m:sup>{s}</m:sup></m:sSup>"
def delim(inner, beg="(", end=")"): return f'<m:d><m:dPr><m:begChr m:val="{beg}"/><m:endChr m:val="{end}"/></m:dPr><m:e>{inner}</m:e></m:d>'
def col(*items): return "<m:m>" + "".join(f"<m:mr><m:e>{i}</m:e></m:mr>" for i in items) + "</m:m>"
def minlim(lim, e): return f'<m:func><m:fName><m:limLow><m:e>{mr("min", True)}</m:e><m:lim>{lim}</m:lim></m:limLow></m:fName><m:e>{e}</m:e></m:func>'

def equation(omml, number):
    p = doc.add_paragraph()
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Cm(8.0), WD_TAB_ALIGNMENT.CENTER); ts.add_tab_stop(Cm(15.9), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run("\t")
    xml = f'<m:oMath xmlns:m="{M}" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">{omml}</m:oMath>'
    p._p.append(etree.fromstring(xml))
    p.add_run(f"\t({number})")
    p.paragraph_format.space_after = Pt(6)

sp = mr(" ", True)
EQ1 = (mr("P") + mr("=") + frac(mr("TP", True), mr("TP", True) + mr("+") + mr("FP", True)) + mr(",") + sp
       + mr("R") + mr("=") + frac(mr("TP", True), mr("TP", True) + mr("+") + mr("FN", True)) + mr(",") + sp
       + mr("IoU", True) + mr("=") + frac(mr("|") + mr("A") + mr("∩") + mr("G") + mr("|"), mr("|") + mr("A") + mr("∪") + mr("G") + mr("|")))
EQ2 = (mr("s") + delim(mr("p")) + mr("=") + minlim(mr("m") + mr("∈") + mr("M"),
       sub(delim(mr("f") + delim(mr("p")) + mr("−") + mr("m"), "‖", "‖"), mr("2", True))))
EQ3 = (mr("λ") + delim(col(mr("x"), mr("y"), mr("1", True)), "[", "]") + mr("=") + mr("H")
       + delim(col(mr("u"), mr("v"), mr("1", True)), "[", "]"))
EQ4 = mr("Δ", True) + mr("y") + mr("=") + frac(mr("v"), mr("f"))
EQK = mr("k") + mr("=") + frac(mr("∑", True) + sub(mr("n"), mr("i")), mr("∑", True) + sub(mr("d"), mr("i")))
EQ5 = (sub(mr("F"), mr("cap", True)) + mr("=") + frac(sub(mr("τ"), mr("allow", True)) + sub(mr("A"), mr("0", True)) + delim(mr("1", True) + mr("−") + sub(mr("ρ"), mr("A"))), sub(mr("K"), mr("t"))))

# ================================================================ CONTENT
TITLE = "Vision and Laser Based Condition Assessment of Robotic Gripper Pads"
heading_from_tpl(11, "0.1\t" + TITLE)
heading_from_tpl(12, "0.2\tKomiljon Kosimov")
wc_el = heading_from_tpl(13, "0.3\tWord count = XXXX words")
heading_from_tpl(14)
para("Gripper pads are the only part of a robotic gripper that touches the workpiece, yet their condition is rarely measured. Most are replaced on a schedule or after a quick look. This project is building an automated station that assesses a pad’s condition and estimates how much load it can still carry. As each pad travels on a conveyor, a camera finds it and its contact face and flags unusual surface appearance; a laser profiler then records height profiles that the moving belt builds into a surface map. Measured damage and the pad’s CAD model will then predict its load capacity, to be checked on a robotic arm. In semester 1 the station was built and calibrated, and four versions of a three-stage vision pipeline were trained. The latest found 21 of 22 pads in a new station session, and all 20 test pads stopped before the stop line.")

heading_from_tpl(15)
heading_from_tpl(16)
para("Robotic grippers hold objects through replaceable pads, or fingertips. The pad sets the friction, compliance and contact area of every grasp, and it is also the part that wears. Repeated handling scratches, cuts and abrades its surface. A worn pad can drop a part, damage the product or stop a line. Białek and Rybarczyk {bialek} showed that pad material and design affect grasp repeatability and stability, and Kargar and Berselli {kargar} found that surface texture changes both friction and grip stability. Surface condition clearly matters, but not in a way the eye can judge.")
para("In practice, pads are swapped on a fixed schedule or after a visual check. The first wastes pads that still work; the second leaves worn ones in service. Ocado has patented a pad with a buried fluorescent layer that shows through once the surface wears away {ocado}, but this needs specially made pads and shows only how deep the wear goes, not where or how serious the damage is. This project inspects ordinary pads instead. The specimens are 3D-printed copies of fingertips from Robotiq’s CAD library {robotiq}, made in PLA, a rigid grey resin and two soft resins, Flexible 80A and the translucent Flexible 50A. Printing allows both geometry and damage to be controlled.")
heading_from_tpl(17)
para("The central difficulty is that appearance and condition are not the same thing. Gripper pads are often textured or grooved on purpose to improve grip {kargar}, printed surfaces carry layer lines, and soft elastomers can be glossy or partly transparent. To a vision system each of these can resemble wear, while genuinely damaged examples are scarce, so a defect detector is difficult to train and easy to mislead.")
para("Even when damage has been located, its effect on grip is not straightforward. Crack density, depth and orientation weaken different materials in different ways, and the loss depends on the direction in which the pad is loaded. An estimate of remaining capacity therefore has to be checked physically rather than judged by eye.")
para("Measuring the surface on a moving conveyor adds a further difficulty. A line laser captures one profile at a time, so belt vibration, speed variation and timing offsets between the camera, drive and scanner turn directly into geometric error {lim}, and reflective or transparent surfaces can leave gaps in the data.")
heading_from_tpl(18)
para("The aim is to develop and evaluate an automated station that assesses the condition of robotic gripper pads by combining camera inspection, laser surface measurement and each pad’s CAD geometry, and to test whether its predicted load capacity matches measured performance. The objectives are to:")
numbered([
 "build and calibrate a conveyor station with a fixed camera and laser profiler;",
 "detect pads, segment their contact faces and flag surface damage on independent images;",
 "acquire repeatable laser scans and quantify motion and vibration error;",
 "measure crack and wear geometry by registering scans to the pad’s CAD;",
 "predict the load each pad can carry and validate the predictions on a robotic arm.",
])

heading_from_tpl(19)
para("Inspecting surfaces without examples of defects is now common in manufacturing vision {mvtec}. PatchCore {patchcore} stores features of undamaged image patches, taken from a pretrained network, and scores each new patch by its distance to the closest stored one. It needs no damaged images to train, which suits this project, but it reacts to anything unusual, grip textures included. A U-Net {unet} is therefore used to limit scoring to the contact face.")
para("Images alone cannot measure depth. Adding 3D data improves defect detection on benchmark scans {mvtec3d,m3dm}, and laser line profilers already measure surface defects on moving rails {xiong}. Inspecting parts as they pass a fixed sensor is well established in railway wayside monitoring, where the effects of motion must be removed from the signal {stewart}. Vibration of the moving part is a known source of laser-profile error, and it can be compensated {lim}.")
para("On the mechanical side, Khosravani and Zolfagharian {khosravani} linked crack geometry to the load capacity of 3D-printed parts through fracture mechanics, and Xydas and Kao {xydas} showed that the limits of a soft contact depend on its area and pressure distribution.")
para("Work on gripper pads themselves mostly tests new designs {bialek,kargar}, and the only wear-monitoring method found relies on pads made with an indicator layer {ocado}. No study was found that measures the condition of ordinary pads from images and laser height profiles and links it to load capacity. That is the gap this project addresses.")

heading_from_tpl(20)
para("Figure 1 shows the station as a system, with inputs on the left and outputs on the right. Data, control and power each follow their own path.")
figure("fig1_system.png", 16, "Figure 1. System diagram showing inputs, outputs and flows of data, control and power. Dashed blocks are scheduled for semester 2.")
para("A laptop running the station software coordinates everything. The camera works first, because the laser sees only one line at a time: once the vision pipeline has found the pad and its contact face, the software knows where the pad is and how far to move it. It sends bounded move commands over USB to an Arduino Uno, which drives the conveyor’s stepper motor through a TB6600 driver. The pad stops at a stop line just before the laser, then passes under it at a steady speed, and each profile becomes one row of a height map. The vision results are saved as an inspection record (JSON) next to the scan.")
para("The printed frame (Figure 2) straddles the conveyor. The camera holder clamps around the top profile, with the camera hung beneath its arm looking straight down. The scanner has its own metal support, as its 350–450 mm working distance {repo} needs a stiffer mount than printed plastic. The work plan is in the Gantt chart (S1.1).")
figure("fig2_station.png", 16, "Figure 2. Station CAD: (a) complete station, scanner envelope dashed; (b) section through the camera holder clamped around the top profile.")

heading_from_tpl(21)
para("**Training data.** The image sets grew in stages (Table 1). As hand-labelling was slow, 600 scenes were rendered in Blender from Robotiq’s CAD files, with exact masks and randomised camera, lighting, background and print texture, so that a real photo looks like one more variation {tobin} (Figure 3a). Real photographs were then taken on varied benches and fabrics before the conveyor existed; the variety was deliberate, so that the model learns the pad rather than one setting and stays useful beyond this station. The second added translucent Flexible 50A; once the station worked, a third, on the belt, adapted the model to the scene it inspects. Each pad stays in one split; every label was hand-checked (Figure 3b).")
table([["Image set", "Images", "Train", "Validation", "Test", "Review only"],
       ["Synthetic", 600, 480, 60, 60, 0],
       ["Real batch 1", 100, 56, 14, 17, 13],
       ["Real batch 2", 98, 77, 0, 21, 0],
       ["Station batch 3", 87, 59, 9, 19, 0]],
      "Table 1. Labelled image sets.")
figure("fig3_labels.png", 16, "Figure 3. Training labels: (a) synthetic render; (b) real photograph.")
para("**Vision pipeline.** YOLO11n {yolo} detects each pad, a U-Net {unet} segments its body and contact face, and PatchCore {patchcore} compares the contact face with a memory bank $M$ of undamaged faces. The smallest YOLO model was chosen to run live on a CPU, and PatchCore because it needs only undamaged pads. Four versions were trained identically, one per data stage. Detection is scored by precision, recall and contact-face intersection over union (IoU); each patch $p$ by:")
equation(EQ2, 1)
para("where $f$($p$) is the patch feature and $m$ a stored feature in $M$. The provisional threshold is the highest held-out undamaged score.")
para("**Calibration and motion.** A planar homography $H$, with scale $λ$, fitted from a printed checkerboard on the belt, maps image point ($u$, $v$) to belt coordinates ($x$, $y$) {zhang}:")
equation(EQ3, 2)
para("$H$ is fitted on 32 of the board’s 63 corners and checked on the other 31 against a 1.0 mm limit set in advance. With no encoder, the camera tracks the board over nine moves of $n$_{i} pulses and measures each travel $d$_{i}, giving $k$ in pulses per millimetre:")
equation(EQK, 3)
para("Averaging 63 corners beats one ruler reading about fourfold; a ruler still checks $k$. Pads stop at a line set from two belt marks (Figure 4).")
para("**Controlling error.** Box and mask edges, camera pixels, the mapping and belt slip all add error, which later stages inherit. The station therefore measures its error rather than assuming it: calibration measures the belt’s travel direction and aligns the mapping to it, the camera sits above the stop line, where pad-height parallax vanishes, and after each approach a second photograph measures the gap left for a final correction. Every run records its signed stop error, failures included.")
figure("fig4_scan.png", 16, "Figure 4. Inspection sequence: (a) geometry to scale; (b) commanded belt speed.")
para("**Planned damage measurement.** Height maps {manual} will be aligned to the pad’s CAD with ICP {icp} to measure crack density, depth and orientation, giving a first load-capacity estimate:")
equation(EQ5, 4)
para("where $τ$_{allow} is the allowable shear stress, $A$_{0} the undamaged contact area, $ρ$_{A} its damaged fraction and $K$_{t} the stress-concentration factor of the worst crack. Finite-element analysis {khosravani} will refine it; robotic-arm tests will measure its error.")

heading_from_tpl(23)
r_start = WORDS["main"]
para("Ten repeated calibrations gave a belt scale of 148.2 ± 0.3 pulses/mm and camera check errors of 0.19–0.30 mm (Figure 5a, b). The belt travelled about 1.5 % further than commanded, so the approach now stops 4 % short and reverses any overshoot before re-approaching. All 20 pads stopped before the line, 12 within ±0.5 mm of the target (Figure 5c), as measured by the camera. The largest error, −5.6 mm on translucent B01, came from detection rather than motion: the box missed part of the pad, and every later step inherited it.")
para("Real photographs helped only once they covered the conditions tested (Table 2): batch 1 alone lowered recall on batch 2, while batch 2 raised it to 1.00. In the new session every missed pad was translucent Flexible 50A, whose contact face only the station-trained version segmented well (IoU 0.90 against at most 0.77).")
table([["Version", "Training photos", "Hand-held test: precision / recall", "Station test: precision / recall", "New session: precision / recall", "New session: contact IoU, labelled boxes"],
       ["Synthetic only", "480 renders", "0.90 / 0.38", "0.44 / 0.94", "0.77 / 0.77", "0.73"],
       ["+ batch 1", "+56", "0.67 / 0.08", "0.88 / 0.82", "0.94 / 0.77", "0.71"],
       ["+ batch 2", "+77", "1.00 / 1.00", "1.00 / 0.88", "1.00 / 0.91", "0.90"],
       ["+ station", "+78", "1.00 / 1.00", "in training", "1.00 / 0.95", "0.94"]],
      "Table 2. Four model versions on held-out photos, confidence 0.75; new-session labels began as the latest version’s outlines.", widths=[2.6, 2.1, 2.6, 2.6, 2.2, 2.7])
figure("fig5_calibration.png", 16, "Figure 5. Station calibration and positioning: (a) camera mapping check; (b) belt scale over ten calibrations; (c) final position of 20 pads.")
para("PatchCore flagged two of three scratched Flexible 80A pads at 35 cm (Figure 6), with false alarms only on translucent Flexible 50A. A missed defect costs far more than a false alarm, so the threshold will favour recall: 2.69 would catch all three for eight false alarms.")
para("The misses reflect the method, not only the threshold: PatchCore judges appearance, a scratch shows only where light catches its edge, and scoring at 256 × 256 pixels shrinks a hairline scratch to about one pixel. Doubling the resolution raised the faint scratch’s score but raised intact scores as much. Measuring depth needs the laser.")
figure("fig6_conveyor.png", 16, "Figure 6. Conveyor test at 35 cm: (a) scratched and (b) undamaged Flexible 80A pads; (c) scores against both thresholds.")

heading_from_tpl(24)
para("Semester 1 produced a calibrated station that stops every pad before its line, most within half a millimetre, and a vision pipeline that finds nearly every pad on the belt. Three lessons carry into semester 2: training photographs must match the conditions the station meets; errors pass between stages, so each must measure its own, with rulers confirming the camera; and hairline scratches and translucent pads exceed a camera’s limits. The remaining work, in Gantt order (S1.1), is to:")
numbered([
 "add ruler checks to positioning and scratch pads of every material;",
 "commission the laser and quantify vibration;",
 "register scans to CAD and measure crack density, depth and orientation;",
 "predict load capacity from damage and CAD using finite-element analysis;",
 "validate predictions with robotic-arm tests on worn pads loaded in different directions.",
])
results_words = WORDS["main"] - r_start
main_words = WORDS["main"]

# ---------------------------------------------------------------- references
heading_from_tpl(25, "References")
cite("{genai_old}"); cite("{genai_new}")
for i, k in enumerate(order, 1):
    p = para(f"{i}. {REFS[k]}", counted=False, space_after=4)
    p.paragraph_format.left_indent = Cm(0.7); p.paragraph_format.first_line_indent = Cm(-0.7)

# ---------------------------------------------------------------- supplementary
heading_from_tpl(26)
heading_from_tpl(27)
heading_from_tpl(28)
gw0 = WORDS["main"]
para("Early in semester 1, after discussion with my supervisor, the project moved from robotic slip control to pad condition assessment, and validation was later redefined from slip tests to capacity prediction checked on a robotic arm. Label review and station design took longer than planned, so live laser scanning moves to the start of semester 2. The revised chart begins with damaged-pad testing of the vision stage, then laser commissioning and metrology, capacity modelling and robot-arm validation, with buffer time before the final report.")
gantt_words = WORDS["main"] - gw0
heading_from_tpl(29)
heading_from_tpl(30)
heading_from_tpl(31)

for i in range(32, 38):
    sectPr.addprevious(copy.deepcopy(tpl[i]))
answers = ["Scoping out a topic or develop my initial ideas. (Yes)",
           "Summarising and understand research (Yes)",
           "To generate code which I have used in my assignment or project (Yes)",
           "Editing and proofreading my work (Yes)",
           "I have used it in other ways, not included above to support my work (Yes: draft labels, CAD scripts and figures)"]
for i, a in zip(range(38, 43), answers):
    el = copy.deepcopy(tpl[i]); runs = el.findall(qn("w:r"))
    for r in runs[1:]: el.remove(r)
    for t in runs[0].findall(qn("w:t")): runs[0].remove(t)
    t = etree.SubElement(runs[0], qn("w:t")); t.text = a
    sectPr.addprevious(el)
sectPr.addprevious(copy.deepcopy(tpl[43]))

def h2(text):
    el = copy.deepcopy(tpl[66])
    runs = el.findall(qn("w:r"))
    for r in runs[1:]: el.remove(r)
    for t in runs[0].findall(qn("w:t")): runs[0].remove(t)
    t = etree.SubElement(runs[0], qn("w:t")); t.text = text
    for n in list(el.iter(qn("w:numPr"))): n.getparent().remove(n)
    sectPr.addprevious(el)

heading_from_tpl(63, "Generative AI appendix")
para("Generative AI was used as a coding partner, an explainer and a writing editor. Code written with AI assistance is marked in the repository {repo}. All numerical results come from saved model runs, measured calibration data and the dated logbook, not from AI output. Prompts are quoted as typed.", counted=False)
prompts = [
 ("Generative AI prompt 1 (ChatGPT, 9 November 2026)",
  "“alright now we are working on this one, so like lets complete this following all the instructions and using my style of wriitng and like including the things we have done in this final year project and other relevant stuff. and make sure this get the highest possible mark and use anything to make it in its the best possible representation to get the best marks.”",
  "A first full draft of the report in the template, an architecture figure and a model comparison graph, based on my repository and notes."),
 ("Generative AI prompt 2 (ChatGPT/Codex, 3 November 2026)",
  "“alright now i have mannualy corrected all the labelling and stuff so that one was pretty qualitativee so lets now run that again and make the better model”",
  "Training and evaluation code and notebook settings for the current model; later the PatchCore stage and the shared inspection pipeline. Draft label masks for the real photographs were also generated with AI assistance before my manual review. I ran the training and the metrics come from those saved runs."),
 ("Generative AI prompts 3–5 (ChatGPT, 17–18 November 2026)",
  "“no need for the other doc. also like since this draft we have changed the project and some things happened so like we may modify them accordingly and appropriately” / “alright can you like make the format as the example one pls” / “also like do you think any other media or table or whatever needed to explain better”",
  "Revised drafts reflecting the conveyor station, a reformatted layout and extra figures and tables built from stored repository data."),
 ("Generative AI prompt 6 (Claude Opus 5.5, 21 November 2026)",
  "“i was working on this preliminary report which you can find on eternal the draft version but i dont like how it is laid out and the english, (it needs to be clean and bith professional and acaddmic and just like how i write and easy to undderstand as well and human written). also like yeah i want to get the best represenation of my work in this preliminary report and see how you make it.”",
  "A rewrite of every section within the word limits, redrawn diagrams, charts regenerated from saved results and DOI-checked references, rebuilt in the Canvas template."),
 ("Generative AI prompt 7 (Claude Opus 5.5, 21 November 2026)",
  "“it needs to show the effort of mine … we are not doing the slip test anymore, but like once we condition assess the pads … see how much maximum shear stress or normal stess or whatever metric it can hold … and we test our this predictions buy the actual test in robotic arms …” (abridged)",
  "A revision following my comments: the validation plan changed from slip tests to capacity prediction checked on a robotic arm, a more critical set of engineering challenges, a checked novelty statement with added references, a new station figure showing the instrument holders, new label and scan-sequence figures, and a description of my synthetic data design."),
 ("Generative AI prompts 8–10 (Claude Opus 5.5, 23–24 November 2026)",
  "“can you like make them with more care and aehttetics and professionalism” / “in some places you look very robotic and predictable” / “we got different software cv results on real conveyor belt right so why now we represent that instead … including that whole callibration methodology”",
  "Redrawn figures in one consistent style, a plainer and less repetitive rewrite of the text, and new results sections built from my station calibration records and conveyor field-test files."),
 ("Generative AI prompt 11 (Claude Opus 5.5, 26 November 2026)",
  "“as you know we have made so much progress and results from the other chat so like what we can do is like we can update and prelimiray report accordingly … make sure to represent the results in the best way possible and easy to understand”",
  "An update of the methods, results and conclusions from my repository records of 25–26 November: the four-version model comparison, the third photo batch, ten repeated calibrations and the 20-pad positioning trial, with a new calibration and positioning figure and a model-version table."),
 ("Generative AI prompt 12 (Claude Opus 5.5, 27 November 2026)",
  "“i finished labelling so you can update the results maybe”",
  "Scoring of all four model versions against my reviewed labels of the 26 November session, an updated model-version table and a revised results paragraph."),
 ("Generative AI prompt 13 (Claude Opus 5.5, 27 November 2026)",
  "“he said since I have quite a lot to say I might be better off showing what has been done in those sections … why 4 datasets and why not all on the conveyor and why not all on random backgrounds … the cv detection is never 100 percent … the error follows in the 3 stage cv pipeline and the scratch detection is limited … thus laser is needed … also the methodology we did for mitigating these limitations” (abridged)",
  "A revision after my supervisor meeting: the methods now explain why the image sets were built in stages and how the station measures and limits its own error, the planned laser work is shortened, and the results discuss how detection errors carry through the pipeline and why a camera alone cannot judge fine scratches."),
]
for head, prompt, output in prompts:
    h2(head)
    para(prompt, counted=False)
    para("**Output:** " + output, counted=False)
h2("The output was changed by me in the following ways:")
p = para("[To complete before submission: state what you checked and changed yourself, for example that you checked every number against your logbook and result files, reworded sections in your own words, and confirmed the hardware status and Gantt dates.]", counted=False)
for r in p.runs: r.font.highlight_color = WD_COLOR_INDEX.YELLOW

for t in wc_el.iter(qn("w:t")):
    if "XXXX" in (t.text or ""):
        t.text = t.text.replace("XXXX", str(main_words))
st = doc.settings.element
if st.find(qn("w:doNotAutoCompressPictures")) is None:
    el = etree.SubElement(st, qn("w:doNotAutoCompressPictures")); st.remove(el)
    anchor = st.find(qn("w:clrSchemeMapping"))
    if anchor is not None: anchor.addnext(el)
    else:
        nxt = st.find(qn("w:decimalSymbol"))
        (nxt.addprevious(el) if nxt is not None else st.append(el))
doc.core_properties.title = TITLE; doc.core_properties.author = "Komiljon Kosimov"
doc.save(OUT)
print("main words", main_words, "results+conclusions", results_words, "gantt", gantt_words)
_names = {14: "abstract", 16: "1.1 background", 17: "1.2 challenges", 18: "1.3 aims", 19: "literature", 20: "design", 21: "methods", 23: "results", 24: "conclusions"}
_marks = [m for m in SECTION_MARKS if m[0] in _names or m[0] in (15, 22, 25)] + [(99, main_words, WORDS["captions"])]
print("sections (text + captions):", ", ".join(f"{_names[i]} {(n2 - n1) - (c2 - c1)} + {c2 - c1}" for (i, n1, c1), (_, n2, c2) in zip(_marks, _marks[1:]) if i in _names))
print("refs", order)
