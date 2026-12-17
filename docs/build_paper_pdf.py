#!/usr/bin/env python3
"""
Dựng bản PDF bài báo HOÀN CHỈNH MỚI theo khung IEEE (2 cột, khổ Letter)
từ nội dung bản nháp của nhóm (VerilogDB_TKLLS_IEEE.pdf), cập nhật theo hệ
thống đã hợp nhất ở repo này sau đợt nâng cấp từ branch 14b-vllm-camunda.

Nguồn số liệu (đã đo/kiểm chứng trước khi viết):
  - Benchmark 26 tác vụ Qwen2.5-Coder-14B (SFT+DPO): reports/REPORT_14B_TESTBENCH_BENCHMARK.md
  - Benchmark RAG 28 truy vấn trên kho hợp nhất: chạy lại benchmarks/benchmark_70_rag.py
  - Tài nguyên Quartus: chạy lại quartus_map (Cyclone II EP2C35F672C6) cho từng thiết kế
  - Harness golden TB: 30/30 task đạt với golden RTL (kiểm thử harness, không phải kết quả model)

Chạy:  python docs/build_paper_pdf.py
Ra:    VerilogDB_TKLLS_IEEE_COMPLETE.pdf (ở thư mục gốc repo)
Lưu ý: email tác giả để trống "[to be added]" để nhóm tự điền trước khi nộp.
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, NextPageTemplate, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "VerilogDB_TKLLS_IEEE_COMPLETE.pdf")
FIG_ARCH = os.path.join(ROOT, "docs", "images", "pipeline_architecture_horizontal.png")

PAGE_W, PAGE_H = LETTER
MARGIN = 48
COL_GAP = 14
COL_W = (PAGE_W - 2 * MARGIN - COL_GAP) / 2  # ~251 pt


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 8)
    canvas.drawCentredString(PAGE_W / 2, 30, str(doc.page))
    canvas.restoreState()


styles = getSampleStyleSheet()
def S(**kw):
    name = kw.pop("name", "custom")
    return ParagraphStyle(name, **kw)

stTitle = S(name="Title2", fontName="Times-Bold", fontSize=19, leading=23,
            alignment=TA_CENTER, spaceAfter=10)
stAuthor = S(name="Author", fontName="Times-Roman", fontSize=11, leading=14,
             alignment=TA_CENTER, spaceAfter=2)
stAffil = S(name="Affil", fontName="Times-Italic", fontSize=9.5, leading=12,
            alignment=TA_CENTER, spaceAfter=8)
stAbstract = S(name="Abstract", fontName="Times-Roman", fontSize=9.5, leading=12.5,
               alignment=TA_JUSTIFY, spaceAfter=5)
stBody = S(name="Body", fontName="Times-Roman", fontSize=9.5, leading=12.5,
           alignment=TA_JUSTIFY, spaceAfter=4)
stBodyIndent = S(name="BodyIndent", parent=stBody, leftIndent=14)
stH1 = S(name="H1", fontName="Times-Bold", fontSize=11, leading=14,
         alignment=TA_CENTER, spaceBefore=10, spaceAfter=4)
stH2 = S(name="H2", fontName="Times-BoldItalic", fontSize=10, leading=13,
         spaceBefore=7, spaceAfter=3)
stCaption = S(name="Caption", fontName="Times-Italic", fontSize=8, leading=10,
              alignment=TA_CENTER, spaceBefore=3, spaceAfter=7)
stCell = S(name="Cell", fontName="Times-Roman", fontSize=7.5, leading=9.5, alignment=TA_LEFT)
stCellC = S(name="CellC", parent=stCell, alignment=TA_CENTER)
stHead = S(name="Head", fontName="Times-Bold", fontSize=7.5, leading=9.5, alignment=TA_CENTER)
stRef = S(name="Ref", fontName="Times-Roman", fontSize=8.5, leading=11,
          alignment=TA_LEFT, leftIndent=14, firstLineIndent=-14, spaceAfter=2)


def P(text, style=stBody):
    return Paragraph(text, style)


def section(num, title):
    text = f"{num}.&nbsp;&nbsp;{title.upper()}" if num else title.upper()
    return P(text, stH1)


def subsection(label, title):
    return P(f"{label}&nbsp;&nbsp;{title}", stH2)


def fig(path, caption):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    width = COL_W
    height = width * h / w
    return [Image(path, width=width, height=height),
            P(caption, stCaption)]


def make_table(headers, rows):
    data = [[P(h, stHead) for h in headers]]
    for r in rows:
        data.append([P(str(c), stCellC if i > 0 else stCell) for i, c in enumerate(r)])
    widths = [COL_W * 0.42] + [COL_W * 0.58 / (len(headers) - 1)] * (len(headers) - 1)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9D9D9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


story = []

# ============================ TRANG ĐẦU ============================
story += [
    P("From Natural-Language Specifications to Verified FPGA Prototypes: "
      "A Bilingual Retrieval-Augmented Spec-to-RTL Pipeline With "
      "Closed-Loop EDA Verification", stTitle),
    P("Nguyen Trung Nam, Nguyen Lam Giang, Mo Bui Hai Yen, Tran Thu Phuong, "
      "Dao Ngoc Bich, and Do Thi Phuong Linh", stAuthor),
    P("Vietnam--Japan University (VJU) and University of Information Technology (UIT), "
      "Vietnam National University Ho Chi Minh City, Ho Chi Minh City, Vietnam<br/>"
      "e-mail: [to be added]", stAffil),
    Spacer(1, 6),
]

abstract_text = (
    "<b>Abstract</b>--Manual translation of natural-language requirements into synthesizable "
    "register-transfer level (RTL) code remains slow and error prone in digital logic design "
    "courses and small-scale FPGA prototyping. This paper presents a unified system that couples "
    "a rule-based Spec2RTL agent with a closed-loop ModelSim/Quartus II flow and a bilingual "
    "retrieval-augmented generation (RAG) layer over an EDA-verified Verilog knowledge base. A "
    "Vietnamese or English specification is first parsed into a machine-checkable port contract "
    "with domain and architectural guards; hybrid retrieval (BM25, character 3-gram, concept "
    "dictionary, and semantic vectors fused by reciprocal rank fusion) over a merged 4,178-design "
    "knowledge base then conditions a locally distilled Qwen2.5-Coder model (supervised "
    "fine-tuning plus direct preference optimization). Generated Verilog-2001 is forced to the "
    "port contract, linted by a static hardware checker, simulated with boundary-diversified "
    "self-checking testbenches, and repaired by an evidence-driven reflection loop (self-evolving "
    "repair cards plus deterministic Verilog-2001 repair rules) before complete Quartus II "
    "projects (project, symbol, schematic, waveform, and resource reports) are emitted. On a "
    "26-task end-to-end benchmark the distilled 14B model reaches 66.7% first-pass functional "
    "accuracy, rising to 70.8% after reflection, with both out-of-scope and oversized-architecture "
    "guards rejecting correctly; resource utilization is reported from fresh Quartus II synthesis "
    "runs. The evaluation harness itself was validated against upstream golden testbenches "
    "(30/30 tasks). Limitations, including retrieval degradation on a larger corpus and "
    "template designs that still fail synthesis, are reported explicitly."
)
story.append(P(abstract_text, stAbstract))
story.append(P(
    "<b>Index Terms</b>--spec-to-RTL generation, Verilog, large language model, "
    "retrieval-augmented generation, FPGA, closed-loop verification, Vietnamese specifications.",
    stAbstract))
story.append(NextPageTemplate("body"))
story.append(PageBreak())

# ============================ I. INTRODUCTION ============================
story.append(section("I", "Introduction"))
story.append(P(
    "Designing digital logic -- from a 7-segment decoder to a UART transmitter or a finite-state "
    "machine locking controller -- still requires a human to turn an informal requirement into "
    "synthesizable hardware description language (HDL), write a testbench, simulate, and iterate "
    "through electronic design automation (EDA) tools by hand. In teaching laboratories this cycle "
    "dominates student effort and is a frequent source of subtle errors: mismatched port widths, "
    "wrong reset polarity, incomplete case statements that infer latches, and testbenches that "
    "check \"nothing crashes\" rather than cycle-accurate behavior. At the same time, large language "
    "models (LLMs) can draft Verilog from text, yet unconstrained sampling frequently violates "
    "interface contracts, uses constructs outside the IEEE 1364-2001 synthesizable subset [1], or "
    "produces plausible-looking code whose outputs were never simulated."))
story.append(P(
    "Two failure modes motivate this work. First, purely template-driven generators are reliable "
    "only inside the families their authors anticipated: our baseline rule-based agent reaches a "
    "100%-pass rate on only about 38% of 100 standardized prompts, essentially the 25 classical "
    "families covered by hand-written templates; unfamiliar blocks degrade to generic placeholders "
    "or dangling inputs. Second, purely neural generators have no ground-truth anchor: bit-width "
    "arithmetic, reset style, and serial framing must be exact, not stylistically plausible. "
    "Recent systems attack parts of this problem -- Spec2RTL-Agent [4] decomposes complex "
    "specifications through C++ and high-level synthesis, CorrectHDL [5] uses an HLS-generated "
    "reference to repair errors, VeriSegue [6] couples a local reinforcement-learning verifier "
    "with cloud reasoning for large processors, and evidence-driven agents [7] repair code from "
    "normalized tool logs -- but none packages a fully local, tool-closed flow that starts from "
    "Vietnamese/English specifications of commodity blocks and ends with Quartus II projects a "
    "student can open, simulate, and synthesize."))
story.append(P(
    "This paper merges two complementary efforts into one methodology and makes three "
    "contributions. (i) We define a port contract extracted automatically from bilingual "
    "(Vietnamese/English) specifications -- module name, ports and widths -- guarded by domain "
    "and architectural-boundary checks that reject analog/RF and oversized SoC requests instead "
    "of hallucinating them. (ii) We couple contract-guided generation to a verified bilingual "
    "knowledge base (4,178 designs after merging two independently curated corpora) through "
    "hybrid retrieval, and to locally distilled Qwen2.5-Coder students trained by teacher "
    "distillation with a three-stage truth oracle (port matching, static linting, and ModelSim "
    "compilation/simulation), so inference runs fully offline and hardware IP never leaves the "
    "laboratory. (iii) We close the loop around industry tools: every candidate is forced to the "
    "port contract, linted, simulated with boundary-diversified self-checking testbenches, "
    "repaired by an evidence-driven reflection loop, and finally packaged as a complete Quartus "
    "II project whose verified designs are harvested back into the knowledge base. "
    "Section II reviews related work, Section III describes the architecture, Section IV reports "
    "experiments, and Section V concludes."))

# ============================ II. RELATED WORK ============================
story.append(section("II", "Related Work"))
story.append(P(
    "<b>Spec-to-RTL benchmarks.</b> VerilogEval [2] and RTLLM [3] established that LLMs solve "
    "textbook combinational and simple sequential problems at useful rates but degrade sharply on "
    "precise interface copying, uncommon widths, and multi-cycle protocols. VeriPrefer [8] argues "
    "for preference feedback derived from tool outcomes: a design that fails simulation provides a "
    "negative example and its repaired successor a positive one; our reflection loop and flywheel "
    "adopt this principle directly, using simulator logs -- not model self-assessment -- as the "
    "feedback signal."))
story.append(P(
    "<b>Agent systems.</b> Spec2RTL-Agent [4] generates synthesizable C++ refined through multiple "
    "representations and converts it with HLS, reporting large reductions in human intervention on "
    "three complex documents; the HLS intermediate representation, however, presumes an HLS flow "
    "that many teaching laboratories do not have. CorrectHDL [5] similarly uses HLS output as a "
    "functional reference for differential repair. VeriSegue [6] targets RISC-V-scale verification "
    "with a local-cloud oracle split, and evidence-driven C-to-HLS conversion [7] shows that "
    "normalized tool logs plus a repair-card pool generalize across generators. Our system borrows "
    "the boundary-diversified testbench and backward-slicing ideas from VeriSegue, deterministic "
    "Verilog-2001 repair rules in the spirit of CorrectHDL, and the evidence-driven repair-card "
    "discipline of [7], but applies them to direct Verilog generation for single-clock commodity "
    "blocks (counters, timers, FIFOs, UART/SPI, ALU, decoders, FSM controllers) -- the roughly "
    "70% infrastructure tier that dominates laboratory teaching -- with Vietnamese specifications "
    "as a first-class input."))
story.append(P(
    "<b>Retrieval and adaptation.</b> Retrieval-augmented generation (RAG) [12] grounds a "
    "generator in retrieved verified artifacts; for hardware, retrieval must respect structure, "
    "not only words: a synchronous-reset counter is not interchangeable with an asynchronous-reset "
    "one even if their descriptions are nearly identical. The VerilogDB corpus [9] supplies the "
    "large verified design pool such a pipeline needs. Low-rank adaptation (LoRA) [11] offers a "
    "cheap way to specialize a frozen base model; we use supervised fine-tuning (SFT) followed by "
    "direct preference optimization (DPO) on EDA-verified specification/RTL pairs, with "
    "preference pairs mined from failed-versus-repaired attempts, in the spirit of VeriPrefer [8]."))

# ============================ III. SYSTEM ============================
story.append(section("III", "Proposed System Architecture"))
for el in fig(FIG_ARCH,
              "Fig. 1. Unified Spec2RTL architecture: specification analysis and guards, "
              "hybrid retrieval, contract-guided RTL generation, three-oracle verification "
              "(static linting, ModelSim simulation, port audit), evidence-driven reflection, "
              "Quartus II packaging, and harvesting of verified designs back into the "
              "knowledge base."):
    story.append(el)

story.append(subsection("A.", "Specification Analysis and Guards"))
story.append(P(
    "The specification analyzer folds Vietnamese diacritics to ASCII, extracts the module name, "
    "and parses port declarations from Markdown tables, bullet lists, or prose in three priority "
    "tiers, recording direction and bus width for each port. The result is a port contract that "
    "is enforced on every downstream artifact. Two guards run before any generation: an "
    "out-of-scope guard rejects analog/mixed-signal, high-speed PHY, and non-technical requests; "
    "an architectural-boundary guard rejects monolithic SoC/AI-accelerator requests, requiring "
    "decomposition into commodity blocks. Both guards are exercised in the evaluation (Section "
    "IV) and reject with an explicit reason rather than producing a plausible but wrong design."))

story.append(subsection("B.", "Hybrid Retrieval over a Merged Knowledge Base"))
story.append(P(
    "The knowledge base merges two independently curated corpora -- the laboratory's EDA-verified "
    "designs and the VerilogDB-AI corpus of the 14B branch -- into 4,178 designs keyed by module "
    "id; entries carry specification text, golden RTL, and structural metadata (sequential "
    "classification, clock edge, reset type, parameter presence, and EDA-verification flags). "
    "Retrieval fuses four signals with reciprocal rank fusion: a hardware-concept dictionary, "
    "BM25 over folded tokens, character 3-gram Jaccard similarity, and a semantic vector branch "
    "(multilingual embeddings when available, with a TF-IDF + truncated SVD fallback that needs "
    "no GPU). Hard structural filters exclude candidates that contradict the contract (sequential "
    "versus combinational class, synchronous versus asynchronous reset, target-name collision). "
    "At most two reference designs, truncated to 45 lines each and only above a confidence "
    "threshold, are injected into the generation prompt. A TF-IDF family-centroid index over "
    "trained circuit families complements the general retriever. Verified designs produced by the "
    "pipeline itself are harvested back into the knowledge base (deduplicated by code hash), "
    "closing the data flywheel."))

story.append(subsection("C.", "RTL Generation: Distilled Models and Fallback"))
story.append(P(
    "Offline, a teacher model (Gemini) generates a structured analysis -- a short chain of "
    "thought -- and Verilog-2001 RTL for each specification. Every teacher output must pass a "
    "three-stage truth oracle (port-contract match, static linting, ModelSim compilation, with "
    "simulation whenever a testbench is available) and one self-correction round; first-attempt "
    "failures repaired by the teacher become genuine preference pairs. The resulting corpus "
    "(1,637 teacher samples; 2,724 SFT examples; 1,794 preference pairs after merging) trains "
    "Qwen2.5-Coder [10] students (3B and 14B) with LoRA SFT (rank 16) followed by DPO. At inference, "
    "the distilled model generates RTL conditioned on the contract and retrieved references; a "
    "port enforcer then rewrites the module header to match the contract exactly, and a "
    "deterministic template generator (27 hand-verified circuit families) serves as fallback "
    "when no model output is usable -- a case we report separately rather than counting template "
    "output as model success. Safety guards in the enforcer skip rewriting for legacy "
    "non-ANSI headers and for implausible extracted port lists, which prevents a parser error "
    "from destroying a correct interface."))

story.append(subsection("D.", "Verification: Linting, Testbenches, and Port Audit"))
story.append(P(
    "Every candidate passes the same gates in the same order. The static linter sanitizes common "
    "LLM artifacts, normalizes a SystemVerilog subset (typedef-enum state declarations, function "
    "headers, port kinds) down to Verilog-2001, and checks structural rules: dangling inputs and "
    "unassigned outputs, inferred latches, blocking/non-blocking assignment misuse, "
    "SystemVerilog keywords that Quartus II 13.0sp1 rejects, impossible width comparisons (for "
    "example an 8-bit signal compared against 255 with '&gt;'), unused input ports, multiple "
    "always-block drivers of one signal (the classic Quartus error 10028), duplicate FSM state "
    "encodings, over-wide binary literals, and reset-style agreement with the design contract. "
    "The latter checks were ported from the 14B branch after it was observed that several "
    "template-generated designs in this repository still fail synthesis for exactly the "
    "multi-driver reason."))
story.append(P(
    "Simulation uses ModelSim (preferred) or Icarus Verilog, executing self-checking testbenches "
    "with a verification scoreboard and a watchdog timeout. Testbenches are generated per circuit "
    "family and diversified over five boundary regions -- zero/minimum, interior, mode contrast, "
    "upper/maximum, and signed-edge -- so that saturation, wrap-around, and sign boundaries are "
    "exercised rather than only nominal values. For benchmark evaluation the same harness accepts "
    "upstream golden testbenches: VerilogEval testbenches compare the candidate (renamed to "
    "TopModule) against the golden RefModule cycle by cycle, and RTLLM testbenches (including "
    "their $readmemh data files) check produced outputs directly. As a harness sanity check, "
    "feeding the golden RTL itself through this path passes 30/30 tasks, which separates harness "
    "bugs from generator bugs. Finally, a port auditor verifies the invariant "
    "spec = RTL = symbol (BSF) = schematic (BDF), now checking case-sensitive names, directions, "
    "and widths rather than name presence alone."))

story.append(subsection("E.", "Evidence-Driven Reflection"))
story.append(P(
    "On failure, the reflection agent normalizes the simulator/linter log into a "
    "path-independent error signature, extracts a backward RTL slice (up to three dependency "
    "hops) around the offending signal or line, and matches the signature against a pool of "
    "repair cards (15 cards: normalized signature, repair action, source, verification count). "
    "Deterministic Verilog-2001 repair rules (SystemVerilog int to integer, duplicated parameter "
    "declarations, wire driven inside always, clocked sensitivity lists on clock-less "
    "combinational modules) complement the cards. At most three repair rounds run per design; "
    "repairs verified by re-simulation increment their card's success count, so the pool evolves "
    "from tool evidence rather than model opinion."))

story.append(subsection("F.", "Quartus II Packaging"))
story.append(P(
    "A passing design is packaged automatically: a Quartus II 13.0sp1 [13] project targeting Cyclone "
    "II (EP2C35F672C6) with .qpf/.qsf files, a block symbol (.bsf) generated from the RTL header, "
    "a wired schematic (.bdf) instantiating that symbol, and a vector waveform (.vwf). The "
    "synthesis profiler parses .map.summary for logic elements (LEs), registers, and pins after "
    "an Analysis and Synthesis run. Scope is enforced honestly: the flow generates one "
    "Verilog-2001 module (combinational, or single-clock sequential); Tier-4 systems such as "
    "multi-core SoCs are decomposed into blocks and wired in the block editor, which is also how "
    "the laboratory teaches hierarchy."))

# ============================ IV. EVALUATION ============================
story.append(section("IV", "Evaluation"))
story.append(subsection("A.", "Experimental Setup"))
story.append(P(
    "Three evaluations are reported. (1) End-to-end generation: 26 tasks (24 RTL designs across "
    "nine families plus two guard tests) generated by the distilled Qwen2.5-Coder-14B (SFT+DPO) "
    "and driven through port enforcement, linting, boundary-diversified testbenches, ModelSim, "
    "reflection (at most three rounds), and Quartus II synthesis. (2) Retrieval: 28 "
    "keyword-avoiding natural-language queries (14 Vietnamese, 14 English) over the merged "
    "5,815-sample retrieval corpus (4,178 knowledge-base designs plus 1,637 teacher samples held "
    "in RAM), comparing keyword, BM25, hybrid RRF, and vector-only modes by Recall@1, Recall@3, "
    "and MRR@3. (3) Synthesis: fresh quartus_map runs on Cyclone II for a representative set of "
    "repository designs. A design counts as passed only if it compiles, every testbench scenario "
    "passes, and synthesis completes; token likelihood is never used as a correctness metric."))

story.append(subsection("B.", "End-to-End Generation Results"))
story.append(P(
    "Table I summarizes the 26-task benchmark. The distilled model extracts a syntactically valid "
    "module on all 24 RTL tasks and passes 16/24 (66.7%) on the first simulation; reflection "
    "rescues one additional design (an ALU testbench port mismatch), for 17/24 (70.8%) final "
    "pass, and the two guard tests are rejected correctly, giving 19/26 (73.1%) whole-pipeline "
    "success. Generated testbenches average 150 lines with 7 scenarios each (3,608 lines and 168 "
    "scenarios in total; 136 passed versus 17 failed assertions), cover all five boundary regions "
    "in 22/24 cases (95.8%), and always include watchdog and scoreboard logic. Of the 17 passing "
    "designs, 15 were synthesized directly by quartus_map (312 LEs and 97 FFs in total) and two "
    "fell back to static structural estimation after a multiple-driver elaboration error, which "
    "we count separately rather than as synthesis success."))
rows1 = [
    ["Basic digital", "4", "4/4", "4/4"],
    ["Combinational and ALU", "4", "1/4", "2/4"],
    ["Sequential and FSM", "4", "3/4", "3/4"],
    ["Memory", "2", "0/2", "0/2"],
    ["Peripheral and communication", "3", "3/3", "3/3"],
    ["Security and crypto", "1", "1/1", "1/1"],
    ["Clock and error handling", "3", "2/3", "2/3"],
    ["External benchmarks", "3", "2/3", "2/3"],
    ["Guard tests (rejected)", "2", "--", "2/2"],
    ["<b>Total (RTL tasks)</b>", "<b>24</b>", "<b>16/24</b>", "<b>17/24</b>"],
]
story.append(Spacer(1, 4))
story.append(P("TABLE I. End-to-end results by category (26 tasks = 24 RTL + 2 guards)", stCaption))
story.append(make_table(["Category", "Tasks", "Pass@1", "Final"], rows1))
story.append(Spacer(1, 2))
story.append(P(
    "Failure analysis attributes the seven failures to three root causes: genuine logic errors "
    "in three model outputs (barrel-shifter staging, digital-lock transition timing, a missing "
    "output assignment); port-extraction/enforcement interactions in three (signed ports, "
    "parameterized headers, a missed address port); and one testbench classification mismatch. "
    "Memory designs (synchronous FIFO, dual-port RAM) fail outright and are the clearest "
    "remaining weakness. Reflection's measurable gain on this benchmark is modest (+1 design); "
    "its larger value is diagnostic -- two further designs had compile errors repaired into "
    "simulatable form, exposing genuine logic bugs instead of hiding them behind syntax noise. "
    "A controlled four-configuration ablation (base model, distilled, distilled+RAG, full "
    "pipeline) scored by upstream golden testbenches has been implemented and sanity-checked "
    "(30/30 golden references pass the harness); running it on GPU is the immediate next step "
    "and is not claimed here."))

story.append(subsection("C.", "Retrieval Results"))
story.append(P(
    "Table II reports retrieval on the merged corpus. BM25 is the strongest single mode "
    "(Recall@1 46.4%, MRR@3 0.536), ahead of hybrid RRF (32.1%, 0.458), keyword (28.6%, 0.387), "
    "and vector-only (28.6%, 0.345). Two observations matter. First, enlarging the corpus from "
    "643 to 5,815 samples <i>degraded</i> hybrid precision relative to the earlier measurement "
    "(MRR 0.655 on the smaller corpus): more near-duplicate candidates compete for the top "
    "ranks, and the offline TF-IDF/SVD semantic branch is too weak to disambiguate them. Second, "
    "the language split is asymmetric -- Vietnamese queries reach MRR 0.81 under BM25 while "
    "English keyword-avoiding queries stay below 0.27 for every mode, because the offline "
    "semantic index does not align English paraphrases with Vietnamese-written reference specs. "
    "We report this regression deliberately: corpus growth without a multilingual embedding "
    "model is not a free win, and replacing the LSA fallback with multilingual embeddings is "
    "the top retrieval priority."))
rows2 = [
    ["Keyword", "28.6%", "50.0%", "0.387"],
    ["BM25", "46.4%", "64.3%", "0.536"],
    ["Hybrid RRF", "32.1%", "64.3%", "0.458"],
    ["Vector only (LSA)", "28.6%", "42.9%", "0.345"],
]
story.append(Spacer(1, 4))
story.append(P("TABLE II. Retrieval (28 keyword-avoiding queries, merged 5,815-sample corpus)", stCaption))
story.append(make_table(["Mode", "Recall@1", "Recall@3", "MRR@3"], rows2))

story.append(subsection("D.", "FPGA Resource Results"))
story.append(P(
    "Table III reports fresh quartus_map runs (Analysis and Synthesis, Cyclone II "
    "EP2C35F672C6) executed for this paper on repository projects. Four of seven attempted "
    "designs synthesize cleanly; the traffic-light FSM, the only sequential controller in the "
    "set, costs 28 LEs and 8 registers. The three failures (UART transmitter, digital-lock FSM, "
    "and an ALU project whose schematic top-level no longer elaborates) fail with multiple-"
    "constant-driver errors in template-generated RTL -- precisely the defect class the ported "
    "multi-driver lint check now flags before synthesis. We list only measured successes in the "
    "table and treat the synthesis failure rate of template code as a finding, not as an "
    "inconvenience to hide. No timing (Fmax) numbers are claimed, as only Analysis and Synthesis "
    "(no fitting or timing analysis) was run for this table."))
rows3 = [
    ["Priority encoder 8-to-3", "Combinational", "7", "0", "12"],
    ["Mux 8-to-1", "Combinational", "5", "0", "19"],
    ["Counter 4-bit", "Sequential", "4", "4", "7"],
    ["Traffic-light FSM", "Sequential FSM", "28", "8", "9"],
]
story.append(Spacer(1, 4))
story.append(P("TABLE III. Measured Quartus II resources (Cyclone II EP2C35F672C6, quartus_map)", stCaption))
t3 = make_table(["Design", "Type", "LEs", "FFs", "Pins"], rows3)
story.append(t3)

story.append(subsection("E.", "Regression Testing and Limitations"))
story.append(P(
    "The merged codebase is protected by five regression suites, all passing at the time of "
    "writing: the static-linter suite (5 checks), a 20-case robustness battery over "
    "specification formats and pin styles, a 33-case scenario suite ported from the 14B branch "
    "(contract oracles, strict pulse rejection, multi-driver and reset-gate linting, strict port "
    "audit), and the model-flow and Python-oracle suites (6 and 5 tests). Porting the 14B "
    "modules required three compatibility adaptations -- rebuilding the retriever index after "
    "filtering, post-filtering search results by reset/sequential class, and enforcing "
    "case/width-sensitive port audits -- each guarded by the suites above. Remaining limitations "
    "are explicit: (i) memory and protocol-heavy blocks still defeat the distilled model; "
    "(ii) retrieval precision fell when the corpus grew sevenfold under an offline semantic "
    "index; (iii) several template-generated designs fail synthesis with multiple drivers, "
    "which the new lint gate now catches pre-synthesis but does not auto-repair; (iv) the "
    "reflective gain measured so far is small (+1/24) and awaits the GPU ablation for a "
    "controlled estimate; and (v) English paraphrase queries need a genuinely multilingual "
    "embedding model. A rejected design with a precise log is, by construction, preferred over "
    "a plausible wrong one -- in a teaching laboratory that asymmetry is the point."))

# ============================ V. CONCLUSION ============================
story.append(section("V", "Conclusion"))
story.append(P(
    "This paper unified a deterministic, tool-closed Spec2RTL agent with a bilingual "
    "retrieval-augmented, distillation-trained local LLM over an EDA-verified Verilog database "
    "into a single pipeline that turns Vietnamese or English text into simulation-passing, "
    "synthesizable Verilog-2001 and complete Quartus II projects. The port contract with domain "
    "guards, hybrid retrieval over 4,178 merged designs, distilled Qwen2.5-Coder students, "
    "enhanced linting (including multi-driver detection), boundary-diversified testbenches "
    "complemented by upstream golden testbenches, evidence-driven reflection, strict port "
    "auditing, and flywheel harvesting are jointly responsible for the measured behavior: 70.8% "
    "final pass on the 26-task benchmark with both safety guards correct, an honest mixed "
    "retrieval result on the enlarged corpus (BM25 MRR 0.536), and directly measured FPGA "
    "resources for representative combinational and sequential blocks. Equally important is what "
    "the pipeline refuses to do: out-of-scope and oversized requests are rejected with reasons, "
    "and unverified candidates are never silently promoted. Future work follows the repositories' "
    "roadmaps: complete the GPU ablation (base vs. distilled vs. +RAG vs. full pipeline) under "
    "golden testbenches; replace the offline LSA semantic branch with multilingual embeddings "
    "and re-measure retrieval at the 5,815-sample scale; repair multi-driver template defects "
    "at the generator level; generate SystemVerilog assertions from contracts for formal "
    "verification of FSM safety properties; and extend golden-reference datasets with "
    "parameterized Vietnamese specifications."))

story.append(P("ACKNOWLEDGMENT", stH1))
story.append(P(
    "The authors thank the maintainers of the open VerilogEval, RTLLM, VeriPrefer, VerilogDB, "
    "Spec2RTL-Agent, CorrectHDL, and VeriSegue efforts whose datasets, benchmarks, and systems "
    "made this integration possible, and the laboratory staff for access to Quartus II and "
    "ModelSim-Altera toolchains. Source code, datasets, and the evaluation harness will be "
    "made available upon publication."))

# ============================ REFERENCES ============================
story.append(section("", "References"))
refs = [
    "[1] IEEE Standard for Verilog Hardware Description Language, IEEE Std. 1364-2005, IEEE, 2005.",
    "[2] M. Liu, N. Pinckney, B. Khailany, and H. Ren, \"VerilogEval: Evaluating large language "
    "models for Verilog code generation,\" in <i>Proc. IEEE/ACM Int. Conf. Comput.-Aided Design "
    "(ICCAD)</i>, San Francisco, CA, USA, 2023, pp. 1-8.",
    "[3] Y. Lu, S. Liu, Q. Zhang, and Z. Xie, \"RTLLM: An open-source benchmark for design RTL "
    "generation with a large language model,\" in <i>Proc. Asia South Pacific Design Automation "
    "Conf. (ASP-DAC)</i>, Incheon, Korea, 2024, pp. 434-440.",
    "[4] Z. Yu, M. Liu, M. Zimmer, Y. C. Lin, Y. Liu, and H. Ren, \"Spec2RTL-Agent: Automated "
    "hardware code generation from complex specifications using LLM agent systems,\" "
    "arXiv:2506.13905, 2025.",
    "[5] K. Xu et al., \"CorrectHDL: Agentic HDL design with LLMs leveraging high-level synthesis "
    "as reference,\" arXiv:2511.16395, 2025.",
    "[6] \"VeriSegue: Local RL and cloud LLM collaborative verification across RISC-V processors "
    "and AI accelerators,\" arXiv:2611.38811, 2026.",
    "[7] \"Evidence-driven LLM agent for C-to-synthesizable-C conversion and verification,\" "
    "arXiv:2606.28409, 2026.",
    "[8] \"VeriPrefer: Preference feedback for LLM-based Verilog generation,\" arXiv:2504.15804, 2025.",
    "[9] \"VerilogDB: A verified database for LLM-based RTL design,\" arXiv:2507.13369, 2025.",
    "[10] Qwen Team, \"Qwen2.5-Coder technical report,\" arXiv:2409.12186, 2024.",
    "[11] E. J. Hu, Y. Shen, P. Wallis, et al., \"LoRA: Low-rank adaptation of large language "
    "models,\" in <i>Proc. Int. Conf. Learn. Representations (ICLR)</i>, 2022.",
    "[12] P. Lewis, E. Perez, A. Piktus, et al., \"Retrieval-augmented generation for "
    "knowledge-intensive NLP tasks,\" in <i>Adv. Neural Inf. Process. Syst.</i>, vol. 33, 2020.",
    "[13] Altera Corporation, <i>Quartus II Handbook</i>, version 13.0, San Jose, CA, USA, 2013.",
]
for r in refs:
    story.append(P(r, stRef))


def build():
    doc = BaseDocTemplate(
        OUT, pagesize=LETTER,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=42, bottomMargin=48,
        title="From Natural-Language Specifications to Verified FPGA Prototypes",
        author="Nguyen Trung Nam et al.",
    )
    frame_title = Frame(MARGIN, 48, PAGE_W - 2 * MARGIN, PAGE_H - 48 - 42,
                        id="title", showBoundary=0)
    frame_l = Frame(MARGIN, 48, COL_W, PAGE_H - 48 - 42, id="left", showBoundary=0)
    frame_r = Frame(MARGIN + COL_W + COL_GAP, 48, COL_W, PAGE_H - 48 - 42,
                    id="right", showBoundary=0)
    doc.addPageTemplates([
        PageTemplate(id="title", frames=[frame_title], onPage=footer),
        PageTemplate(id="body", frames=[frame_l, frame_r], onPage=footer),
    ])
    doc.build(story)
    print("WROTE", OUT)


if __name__ == "__main__":
    build()
