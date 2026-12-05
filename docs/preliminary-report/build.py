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
 "bialek": "Białek M, Rybarczyk D. Research on the operational properties of the soft gripper pads. Sci Rep. 2024;14(1):32133. DOI: 10.1038/s41598-024-83956-6. Accessed 5 December 2026.",
 "kargar": "Kargar SM, Berselli G. Enhancing gripping stability for delicate object handling: frictional insights into textured soft pads. Int J Adv Manuf Technol. 2025;140(11–12):6413–24. DOI: 10.1007/s00170-025-16625-1. Accessed 4 December 2026.",
 "ocado": "Hallock DG (Ocado Innovation Ltd). Detection and measurement of wear of robotic manipulator touch points. US Patent 11,691,301 B2. 2023. https://patents.google.com/patent/US11691301B2/en. No DOI assigned. Accessed 5 December 2026.",
 "amazon": "Dresser S (Amazon). Amazon deploys over 1 million robots and launches new AI foundation model [online news article]. 1 July 2025. https://www.aboutamazon.com/news/operations/amazon-million-robots-ai-foundation-model. No DOI assigned. Accessed 4 December 2026.",
 "voc": "Everingham M, Van Gool L, Williams CKI, Winn J, Zisserman A. The PASCAL visual object classes (VOC) challenge. Int J Comput Vis. 2010;88(2):303–38. DOI: 10.1007/s11263-009-0275-4. Accessed 4 December 2026.",
 "hande": "Robotiq. Hand-E gripper instruction manual, revision 2024/03/23 [online]. Section 6.2. https://blog.robotiq.com/hubfs/support-files/Hand-E_Manual_Generic_PDF_20240402.pdf. No DOI assigned. Accessed 5 December 2026.",
 "tipmat": "Robotiq. Material composition of Robotiq grippers and fingertips [online knowledge-base article]. Updated 14 August 2026. https://blog.robotiq.com/knowledge/what-material-are-robotiq-grippers-and-fingertips-made-of. No DOI assigned. Accessed 5 December 2026.",
 "robotiq": "Robotiq. Support and downloads: gripper fingertip CAD files [online database]. https://robotiq.com/support. No DOI assigned. Accessed 4 December 2026.",
 "abdulali": "Abdulali A, Terryn S, Vanderborght B, Iida F. Data-driven method for damage localization on soft robotic grippers based on motion dynamics. Front Robot AI. 2022;9:1016883. DOI: 10.3389/frobt.2022.1016883. Accessed 5 December 2026.",
 "btf": "Horwitz E, Hoshen Y. Back to the feature: classical 3D features are (almost) all you need for 3D anomaly detection. In: Proc IEEE/CVF Conf Comput Vis Pattern Recognit Workshops (CVPRW). 2023. p. 2968–77. DOI: 10.1109/CVPRW59228.2023.00298. Accessed 5 December 2026.",
 "mvtec": "Bergmann P, Batzner K, Fauser M, Sattlegger D, Steger C. The MVTec anomaly detection dataset: a comprehensive real-world dataset for unsupervised anomaly detection. Int J Comput Vis. 2021;129(4):1038–59. DOI: 10.1007/s11263-020-01400-4. Accessed 4 December 2026.",
 "patchcore": "Roth K, Pemula L, Zepeda J, Schölkopf B, Brox T, Gehler P. Towards total recall in industrial anomaly detection. In: Proc IEEE/CVF Conf Comput Vis Pattern Recognit (CVPR). 2022. p. 14298–308. DOI: 10.1109/CVPR52688.2022.01392. Accessed 5 December 2026.",
 "unet": "Ronneberger O, Fischer P, Brox T. U-Net: convolutional networks for biomedical image segmentation. In: Med Image Comput Comput Assist Interv (MICCAI). LNCS 9351. 2015. p. 234–41. DOI: 10.1007/978-3-319-24574-4_28. Accessed 4 December 2026.",
 "mvtec3d": "Bergmann P, Jin X, Sattlegger D, Steger C. The MVTec 3D-AD dataset for unsupervised 3D anomaly detection and localization. In: Proc 17th Int Joint Conf Comput Vis Imaging Comput Graph Theory Appl (VISAPP). 2022. p. 202–13. DOI: 10.5220/0010865000003124. Accessed 4 December 2026.",
 "m3dm": "Wang Y, Peng J, Zhang J, Yi R, Wang Y, Wang C. Multimodal industrial anomaly detection via hybrid fusion. In: Proc IEEE/CVF Conf Comput Vis Pattern Recognit (CVPR). 2023. p. 8032–41. DOI: 10.1109/CVPR52729.2023.00776. Accessed 5 December 2026.",
 "xiong": "Xiong Z, Li Q, Mao Q, Zou Q. A 3D laser profiling system for rail surface defect detection. Sensors. 2017;17(8):1791. DOI: 10.3390/s17081791. Accessed 4 December 2026.",
 "stewart": "Zhang D, Entezami M, Stewart E, Roberts C, Yu D. A novel Doppler effect reduction method for wayside acoustic train bearing fault detection systems. Appl Acoust. 2019;145:112–24. DOI: 10.1016/j.apacoust.2018.09.017. Accessed 4 December 2026.",
 "lim": "Lim Y, Choi W, Park Y, Oh S, Kim Y, Park J. A novel one-body dual laser profile based vibration compensation in 3D scanning. Measurement. 2018;130:455–66. DOI: 10.1016/j.measurement.2018.08.034. Accessed 4 December 2026.",
 "khosravani": "Khosravani MR, Zolfagharian A. Fracture and load-carrying capacity of 3D-printed cracked components. Extreme Mech Lett. 2020;37:100692. DOI: 10.1016/j.eml.2020.100692. Accessed 4 December 2026.",
 "xydas": "Xydas N, Kao I. Modeling of contact mechanics and friction limit surfaces for soft fingers in robotics, with experimental results. Int J Robot Res. 1999;18(9):941–50. DOI: 10.1177/02783649922066673. Accessed 4 December 2026.",
 "repo": "Kosimov K. Gripper pads inspection: project repository, datasets, results and CAD [software and data]. 2026. https://github.com/Komil-jon/gripper-pads-inspection. No DOI assigned. Accessed 4 December 2026.",
 "tobin": "Tobin J, Fong R, Ray A, Schneider J, Zaremba W, Abbeel P. Domain randomization for transferring deep neural networks from simulation to the real world. In: Proc IEEE/RSJ Int Conf Intell Robots Syst (IROS). 2017. p. 23–30. DOI: 10.1109/IROS.2017.8202133. Accessed 4 December 2026.",
 "yolo": "Jocher G, Qiu J. Ultralytics YOLO11 [software]. Version 11.0.0. 2024. https://docs.ultralytics.com/models/yolo11/. No DOI assigned. Accessed 5 December 2026.",
 "zhang": "Zhang Z. A flexible new technique for camera calibration. IEEE Trans Pattern Anal Mach Intell. 2000;22(11):1330–4. DOI: 10.1109/34.888718. Accessed 4 December 2026.",
 "manual": "Micro-Epsilon. scanCONTROL 2700/2710/2750 instruction manual [data sheet/manual]. https://www.micro-epsilon.pl/download/man--scancontrol-2700--en.pdf. No DOI assigned. Accessed 5 December 2026.",
 "icp": "Besl PJ, McKay ND. A method for registration of 3-D shapes. IEEE Trans Pattern Anal Mach Intell. 1992;14(2):239–56. DOI: 10.1109/34.121791. Accessed 4 December 2026.",
 "genai_old": "Drafting earlier report versions, figures, label drafts, training and station code (2026). OpenAI ChatGPT and Codex. 3–18 November. Prompts 1–5 in Generative AI appendix.",
 "genai_new": "Rewriting and laying out the preliminary report (2026). Anthropic Claude Opus 5.5 (Claude Code). 21–27 November. Prompts 6–13 in Generative AI appendix.",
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
para("Robotic grippers hold parts through replaceable pads that wear with use, yet pads are typically replaced on a schedule or after a visual check. This project is developing an automated conveyor station that assesses each pad’s condition with a camera and a laser profiler and will estimate the load it can still carry. In semester 1 the station was designed, printed, assembled and calibrated: ten repeated calibrations gave camera check errors of 0.19–0.30 mm, and closed-loop positioning stopped all 20 test pads before the laser line, with a mean gap of 3.0 mm against a 3 mm target. Four versions of a three-stage vision pipeline were trained; the best detected 21 of 22 pads at the station and labelled the three scratched pads as damaged or needing a check, although translucent pads remained difficult. Semester 2 will add laser measurement, finite-element capacity prediction and robotic-arm validation.")

heading_from_tpl(15)
heading_from_tpl(16)
para("Robotic grippers hold objects using replaceable pads, or fingertips, whose material and texture set the friction and stability of each grasp {bialek,kargar}. With use, the pads wear out: handling scratches, cuts and abrades them, and harder contacts can crack or tear them. This is a recognised problem {ocado,abdulali} where grippers handle sharp-edged or unpredictable items, as a worn or damaged pad can lose grip, lowering the load it can hold.")
para("In practice, pads are inspected at set intervals and replaced once wear is visible; the gripper maker Robotiq, for instance, advises a monthly fingertip check {hande}. With no measurable criterion for when a pad becomes unfit, these checks rely on the inspector’s eye. A fixed interval can therefore replace working pads too early, while the eye can miss small damage, leaving a pad to fail in service and stop the line {ocado}. Both costs multiply with the number of grippers, making automatic inspection most valuable in large automated warehouses {amazon}, where pads removed at routine maintenance could be sorted for reuse or replacement.")
para("This project therefore studies 3D-printed copies of Robotiq’s published two-finger gripper fingertips {robotiq}, keeping the geometry realistic while damage is controlled. Industrial fingertips range from rigid aluminium to soft 60A silicone {tipmat}; to reflect this variety, the specimens use two rigid materials (PLA and a grey resin) and two flexible resins (Flexible 80A and the translucent Flexible 50A).")
heading_from_tpl(17)
para("The central difficulty is that pad damage is hard to see. It is often small (a hairline scratch or shallow cut) on a surface already textured to improve grip {kargar}, so damage and design look alike. Soft elastomers can glare or let light through, hiding edges and depth from eye and camera alike, and damaged pads are rare, making an accurate detector difficult to train.")
para("Measuring damage is equally demanding. A laser profiler records one line at a time, so each pad must stop accurately before the line and pass steadily beneath it, while vibration, glare and translucency can distort the profile. Each scan must also be aligned to the pad’s CAD model to separate damage from design.")
para("Even once measured, damage has an uncertain effect on grip: its severity depends on its type, location, depth and orientation relative to the load, and on the pad’s material, so similar-looking damage can differ widely. Estimating a pad’s load capacity therefore requires mechanical modelling and physical validation.")

heading_from_tpl(18)
para("The aim is to develop and evaluate an automated station that assesses gripper pad condition from camera images, laser profiles and CAD geometry, and to test whether its predicted load capacity matches measured performance. The objectives are to:")
numbered([
 "build and calibrate a conveyor station with a fixed camera and laser profiler;",
 "detect pads, segment their contact faces and flag surface damage on independent images;",
 "acquire repeatable laser scans and quantify motion and vibration error;",
 "measure crack and wear geometry by registering scans to the pad’s CAD;",
 "predict each pad’s load capacity and validate it on a robotic arm.",
])

heading_from_tpl(19)
para("Defect detection in manufacturing increasingly learns from undamaged examples, since real defects are rare {mvtec}. PatchCore {patchcore} stores features of undamaged image patches and scores each new patch by its distance to the closest stored one. This suits pads, but it flags anything unusual, so grip textures can be mistaken for damage.")
para("Because a camera records appearance instead of depth, adding 3D measurement improves detection on benchmark scans {btf,m3dm}. Beyond benchmarks, laser line profilers already inspect railway track: each profile is aligned to the standard rail shape, and deviations are flagged as defects such as scratches and abrasion {xiong}. This project applies the same idea, with each pad’s CAD model as the reference. Measured damage then needs a mechanical meaning. For 3D-printed parts, Khosravani and Zolfagharian {khosravani} predicted load capacity from crack geometry. For soft fingertips, Xydas and Kao {xydas} showed that the friction a contact can hold before slipping depends on its area and pressure distribution, which damage can change.")
para("Research on gripper pads has mostly aimed to improve grip through materials and texture {bialek,kargar}, so their condition in service has received little attention. Even where damage has been monitored, the method was tied to specially made hardware {abdulali}. Ocado’s patented pad, for example, reveals a buried fluorescent layer once worn through {ocado}, but it cannot locate or grade surface damage. No study was therefore found that assesses ordinary pads from images and laser profiles and links their damage to load capacity, the gap this project addresses.")

heading_from_tpl(20)
para("As Figure 1 shows, a laptop running the station software coordinates sensing through a camera and motion through an Arduino Uno that drives the conveyor’s stepper motor. The process starts with the camera photographing the conveyor belt to find a pad anywhere on it. Once a pad is found, its distance to the image centre sets the move that brings it directly below the camera for a second photograph. The full vision pipeline runs on this photograph, grading the pad’s condition and measuring its distance to the stop line, 3 mm before the laser line (a safety margin). The pad halts there, so scanning starts ahead of its leading edge. It then passes under the laser at a steady speed, each profile becoming one row of a height map. Camera results and height map form one inspection record per pad, so later analysis can measure damage within the contact face the camera found.")
figure("fig1_system.png", 16, "Figure 1. System diagram: inputs, outputs and flows of the pad, data, control and power. Dashed blocks are scheduled for semester 2.")
para("The printed frame (Figure 2) straddles the conveyor. One printed head on its top profile carries both instruments, fixing the camera-to-laser distance so it is calibrated once for all pads. The camera sits 350 mm above the belt and, 184 mm downstream, the scanner 400 mm above the pad, within its 350–450 mm range {repo,manual}.")
figure("fig2_station.png", 16, "Figure 2. Station CAD: (a) complete station; (b) side view of the shared camera and scanner head, to scale.")

heading_from_tpl(21)
para("**Vision pipeline and training data.** A YOLO11n detector {yolo} (fast on a CPU) boxes each pad, and a U-Net {unet} segments the pad’s body and contact face within it. PatchCore {patchcore} then compares the contact face with undamaged training faces, split into two sets: one forms the memory bank $M$ and the other sets the limits. Each patch $p$ is scored by:")
equation(EQ2, 1)
para("where $f$($p$) is the patch’s feature and $m$ a stored feature in $M$; the face takes its highest score. The second set’s scores mark the condition boundaries. A test face above the highest of them is labelled damaged, one above their 75th percentile needs a check, and the rest pass.")
para("The detector and U-Net learned from four image sets (Table 1), added in stages to improve station accuracy while keeping the models usable elsewhere. 600 images were first rendered from Robotiq’s CAD files, giving exact masks without hand labelling; randomised camera, lighting, background and texture make a real photo look like one more variation {tobin} (Figure 3a). Renders cannot fully match real print texture, so two real batches (Figure 3b) followed, covering all four materials on varied backgrounds so the models learn the pad, not the setting. A third batch, taken on the station, taught the models the scene they inspect. About a fifth of each real set is kept for testing; validation photos set the confidence threshold, and 13 unclear batch 1 photos were held back.")
table([["Image set", "Images", "Train", "Validation", "Test", "Review only"],
       ["Synthetic", 600, 480, 60, 60, 0],
       ["Real batch 1", 100, 56, 14, 17, 13],
       ["Real batch 2", 98, 77, 0, 21, 0],
       ["Station batch 3", 87, 59, 9, 19, 0]],
      "Table 1. Labelled image sets.")
figure("fig3_labels.png", 16, "Figure 3. (a) Synthetic and (b) real training labels.")
para("Detection is evaluated by precision, recall and contact-face intersection over union (IoU) {voc} (Appendix S2), and damage labelling on three hand-scratched test pads.")
para("**Calibration and closed-loop positioning.** A planar homography $H$ (scale $λ$), fitted to a printed checkerboard on the belt, maps image point ($u$, $v$) to belt coordinates ($x$, $y$) {zhang}:")
equation(EQ3, 2)
para("Half of the checkerboard’s 63 corners fit $H$ and the rest check it, against a preset 1.0 mm limit. With no belt encoder, the camera measures the scale $k$, in motor pulses per millimetre, over nine moves of $n$_{i} pulses and travel $d$_{i}, which give the belt’s direction:")
equation(EQK, 3)
para("The camera then positions each pad in a closed loop (Figure 4). The first photograph finds the pad near the image edge, where its height shifts the apparent edge (parallax) and lens distortion peaks. The belt therefore centres the pad under the camera, where both effects are smallest, and a second photograph re-measures its leading edge to set the final move, made with gentle ramps to limit slip. For validation, a digital caliper checked the gap before the laser line (target 3 ± 1 mm, guarding against overshoot).")
figure("fig4_scan.png", 16, "Figure 4. Inspection sequence: (a) to-scale geometry; (b) belt speed.")
para("**Planned damage measurement.** Laser height maps {manual} will be aligned to each pad’s CAD model by ICP {icp} to locate damage, whose crack density, depth and orientation will give a load-capacity estimate, refined by finite-element analysis {khosravani} and checked on a robotic arm.")

heading_from_tpl(23)
r_start = WORDS["main"]
para("**Vision pipeline.** Synthetic renders alone gave a working baseline (Table 2): recall 0.77 at the station, 0.38 on the batch 2 test. However, real photographs with deliberate variation made the model more usable. Batch 1 (overlapping pads at varied angles) raised station precision to 0.94 but cut batch 2 recall to 0.08, which batch 2 (new backgrounds and lighting) restored to 1.00. Finally, with batch 3’s station scenes, it scored best on every test, showing accuracy and generality. The only missed pads were translucent Flexible 50A, whose edges fade against the dark belt.")
table([["Version", "Training photos", "Batch 2 test: precision / recall", "Batch 3 test: precision / recall", "Station: precision / recall", "Station: contact IoU, labelled boxes"],
       ["Synthetic only", "480 renders", "0.90 / 0.38", "0.44 / 0.94", "0.77 / 0.77", "0.73"],
       ["+ batch 1", "+56", "0.67 / 0.08", "0.88 / 0.82", "0.94 / 0.77", "0.71"],
       ["+ batch 2", "+77", "1.00 / 1.00", "1.00 / 0.88", "1.00 / 0.91", "0.90"],
       ["+ batch 3", "+78", "1.00 / 1.00", "1.00 / 1.00", "1.00 / 0.95", "0.94"]],
      "Table 2. Four identically trained versions on held-out photos, confidence 0.75.", widths=[2.6, 2.1, 2.6, 2.6, 2.2, 2.7])
para("**Damage labelling.** With the anomaly-score limits (Equation 1) of 2.86 (damaged) and 2.62 (check), one of the three scratched pads was labelled damaged and the other two check (Figure 5). For the 19 undamaged test pads, 15 passed, whereas four translucent Flexible 50A pads were labelled damaged, as the belt showing through them reads as unusual texture. Fine scratches therefore sit near the camera’s limit, so the laser profiler is needed to measure them directly.")
figure("fig6_conveyor.png", 16, "Figure 5. Station session: (a) scratched and (b) undamaged pads; (c) scores in the pass, check and damaged bands.")
para("**Calibration and positioning.** Ten calibrations gave a belt scale of 148.2 ± 0.3 pulses/mm and mapping errors of 0.19–0.30 mm (Figure 6a, b), each well under a millimetre. In the positioning test, all 20 pads stopped before the laser line, 16 within the target (Figure 6c). Their mean gap (3.0 mm) matched the target, so calibration holds, and the variation most likely comes from edge detection in the second photograph.")
figure("fig5_calibration.png", 16, "Figure 6. Calibration and positioning: (a) camera mapping check; (b) belt scale over ten calibrations; (c) measured stop gap of 20 pads.")

heading_from_tpl(24)
para("Semester 1 met objective 1 and most of objective 2. The station was built and calibrated, positioning all 20 pads before the laser line, and combining station-specific photographs with varied backgrounds and pad features made the vision model more robust, detecting 21 of 22 pads at the station. Translucent pads and fine scratches remained difficult to judge, a camera limit that the laser stage targets. As station design took longer than planned, laser scanning moved to semester 2 (S1.1), whose remaining work is to:")
numbered([
 "make damaged pads more realistic, with scratches resembling real wear (weeks 1–3);",
 "commission the laser profiler and measure the effect of belt vibration (weeks 2–4);",
 "align scans to CAD models and measure crack density, depth and orientation (weeks 4–6);",
 "predict each pad’s remaining load capacity by finite-element analysis (weeks 6–8);",
 "test these predictions on a robotic arm, loading worn pads in different directions (weeks 8–10).",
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
para("Generative AI was used as a coding partner, an explainer and a writing editor {genai_old,genai_new}. Code written with AI assistance is marked in the repository {repo}. All numerical results come from saved model runs, measured calibration data and the dated logbook, not from AI output. Prompts are quoted as typed.", counted=False)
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

heading_from_tpl(63, "S2 Evaluation measures")
para("Detection and segmentation are scored with the measures of the PASCAL VOC benchmark {voc}. A detected box is a true positive (TP) when its intersection over union with an unmatched labelled box is at least 0.5; other detections are false positives (FP), and labelled pads left unmatched are false negatives (FN). Precision $P$ is the share of detections that are real pads, recall $R$ the share of pads that are found, and IoU the overlap between a predicted region $A$ and its label $G$:", counted=False)
equation(EQ1, "S1")
para("Contact-face IoU pools pixel counts over all pads in a test set. In Table 2 it is computed inside the labelled boxes, so it measures segmentation separately from detection.", counted=False)

# Word-style count (every space-separated token, equations included) from the finished document,
# written into each heading as count/limit, e.g. "(249/250 words)".
_MT = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"
def _ptext(el): return "".join(" " if n.tag == qn("w:tab") else (n.text or "") for n in el.iter() if n.tag in (qn("w:t"), _MT, qn("w:tab")))
def _words(txt): return len(re.sub("\u2013", " ", txt).split())   # as Microsoft Word counts: an en dash splits words, a tab separates an equation from its number
_grp, _cnt, _heads = None, {}, {}
for el in doc.element.body.iterchildren():
    if el.tag != qn("w:p"): continue
    ps = el.find(qn("w:pPr")); sty = ps.find(qn("w:pStyle")) if ps is not None else None
    txt = _ptext(el).strip()
    if sty is not None and sty.get(qn("w:val")).startswith("Heading") and txt:
        m = re.match(r"(0\.\d|S1\.\d|\d)", txt.lstrip())
        _grp = m.group(1) if m else txt[:12]
        _heads.setdefault(_grp, el); _cnt.setdefault(_grp, [0, 0]); continue
    if _grp in _cnt and txt:
        _cnt[_grp][1 if re.match(r"(Figure|Table) \d+\.", txt) else 0] += _words(txt)
_shown = {"0.4": (_cnt["0.4"][0], 150), "1": (_cnt["1"][0], 500), "2": (_cnt["2"][0], 250), "3": (sum(_cnt["3"]), 250),
          "4": (sum(_cnt["4"]), 500), "5": (_cnt["5"][0], 250), "6": (_cnt["6"][0], 200), "S1.1": (_cnt["S1.1"][0], 100)}
for g, (n, lim) in _shown.items():
    if n > lim: print("OVER LIMIT:", g, n, lim)
    ts = list(_heads[g].iter(qn("w:t")))
    t = next(t for t in ts if re.search(rf"(max )?{lim}( words|$)", t.text or ""))
    t.text = re.sub(rf"max {lim} words", f"({n}/{lim} words)", t.text) if "max" in t.text else re.sub(rf"{lim}(?= words|$)", f"{n}/{lim}", t.text, count=1)
# template rule 4: results and conclusions share one 450-word limit that includes their captions
_extra = {"5": f", captions {_cnt['5'][1]}", "6": f"; results + conclusions + captions {sum(_cnt['5']) + sum(_cnt['6'])}/450"}
for g, x in _extra.items():
    t = next(t for t in _heads[g].iter(qn("w:t")) if "words" in (t.text or ""))   # the run may end at "words"
    t.text = t.text.replace("words", f"words{x}", 1)
main_words = sum(sum(_cnt[g]) for g in ("0.4", "1", "2", "3", "4", "5", "6"))
results_words = sum(_cnt["5"]) + sum(_cnt["6"])
if results_words > 450: print("OVER LIMIT: results+conclusions+captions", results_words, 450)
print("heading counts:", {g: f"{n}/{lim}" for g, (n, lim) in _shown.items()}, "results+conclusions+captions", f"{results_words}/450")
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
