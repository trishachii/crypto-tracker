"""Script to generate academic Progress Report and Viva Preparation documents in .docx format.

Follows college progress report guidelines:
- A4 size, 1-inch margins
- Times New Roman: 12 pt body, 14 pt bold headings, 1.15 line spacing, justified
- Exact 4 sections in order:
  1. Project/Internship Title
  2. Introduction and Objectives
  3. Work Completed So Far
  4. Current Progress and Future Plan
- Target page count: strictly between 2 and 4 pages
"""

from __future__ import annotations

import pathlib
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


def set_cell_background(cell, fill_hex: str):
    """Set background color of a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set cell margins in dxa (twips). 20 dxa = 1 pt."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tc_pr.append(tc_mar)


def add_footer_page_number(footer_para):
    """Add 'Page X of Y' field in the footer."""
    footer_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = footer_para.add_run("Page ")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10)
    r1.font.color.rgb = RGBColor(100, 100, 100)

    r_page = footer_para.add_run()
    r_page.font.name = "Times New Roman"
    r_page.font.size = Pt(10)
    r_page.font.color.rgb = RGBColor(100, 100, 100)
    fld1 = OxmlElement("w:fldSimple")
    fld1.set(qn("w:instr"), "PAGE")
    r_page._r.append(fld1)

    r2 = footer_para.add_run(" of ")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10)
    r2.font.color.rgb = RGBColor(100, 100, 100)

    r_total = footer_para.add_run()
    r_total.font.name = "Times New Roman"
    r_total.font.size = Pt(10)
    r_total.font.color.rgb = RGBColor(100, 100, 100)
    fld2 = OxmlElement("w:fldSimple")
    fld2.set(qn("w:instr"), "NUMPAGES")
    r_total._r.append(fld2)


def set_doc_geometry(doc: docx.Document):
    """Set page to A4 and 1-inch margins."""
    for section in doc.sections:
        section.page_width = Inches(8.27)   # A4 width
        section.page_height = Inches(11.69) # A4 height
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)


def create_progress_report(target_path: pathlib.Path):
    doc = docx.Document()
    set_doc_geometry(doc)

    # Configure Normal Style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(20, 20, 20)

    # Footer
    footer = doc.sections[0].footer
    add_footer_page_number(footer.paragraphs[0])

    # ---------------------------------------------------------
    # SECTION 1: PROJECT / INTERNSHIP TITLE & DETAILS BLOCK
    # ---------------------------------------------------------
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(6)
    run_inst = title_p.add_run("GD GOENKA UNIVERSITY\n")
    run_inst.font.name = "Times New Roman"
    run_inst.font.size = Pt(15)
    run_inst.font.bold = True
    run_rep = title_p.add_run("PROJECT PROGRESS REPORT")
    run_rep.font.name = "Times New Roman"
    run_rep.font.size = Pt(13)
    run_rep.font.bold = True

    # Section 1 Heading
    s1_h = doc.add_paragraph()
    s1_h.paragraph_format.space_before = Pt(8)
    s1_h.paragraph_format.space_after = Pt(4)
    r_s1 = s1_h.add_run("1. Project Title and Student Particulars")
    r_s1.font.name = "Times New Roman"
    r_s1.font.size = Pt(14)
    r_s1.font.bold = True

    # Title Table (6 rows)
    details = [
        ("Project Title", "Real-Time Cryptocurrency Price Tracker and Anomaly Alerting Pipeline"),
        ("Student Name", "Shachi Tripathi"),
        ("Roll / Enrollment No.", "230160203107"),
        ("Programme & Semester", "B.Tech Computer Science and Engineering, Semester VII"),
        ("Project Type & Team", "Individual Project (Role: Architecture, Pipeline Development & Testing)"),
        ("Timeline & Date", "Project Start: 04 October 2026 | Submission Date: 13 October 2026"),
    ]

    table = doc.add_table(rows=len(details), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    for idx, (label, val) in enumerate(details):
        row = table.rows[idx]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        cell_lbl.width = Inches(2.2)
        cell_val.width = Inches(4.07)

        set_cell_background(cell_lbl, "F3F4F6")
        set_cell_background(cell_val, "FAFAFA")
        set_cell_margins(cell_lbl, top=60, bottom=60, left=100, right=100)
        set_cell_margins(cell_val, top=60, bottom=60, left=100, right=100)

        p_lbl = cell_lbl.paragraphs[0]
        p_lbl.paragraph_format.space_before = Pt(0)
        p_lbl.paragraph_format.space_after = Pt(0)
        r_lbl = p_lbl.add_run(label)
        r_lbl.font.name = "Times New Roman"
        r_lbl.font.size = Pt(10.5)
        r_lbl.font.bold = True

        p_val = cell_val.paragraphs[0]
        p_val.paragraph_format.space_before = Pt(0)
        p_val.paragraph_format.space_after = Pt(0)
        r_val = p_val.add_run(val)
        r_val.font.name = "Times New Roman"
        r_val.font.size = Pt(10.5)

    # ---------------------------------------------------------
    # SECTION 2: INTRODUCTION AND OBJECTIVES
    # ---------------------------------------------------------
    s2_h = doc.add_paragraph()
    s2_h.paragraph_format.space_before = Pt(12)
    s2_h.paragraph_format.space_after = Pt(4)
    r_s2 = s2_h.add_run("2. Introduction and Objectives")
    r_s2.font.name = "Times New Roman"
    r_s2.font.size = Pt(14)
    r_s2.font.bold = True

    p_intro = doc.add_paragraph()
    p_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_intro.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p_intro.paragraph_format.line_spacing = 1.15
    p_intro.paragraph_format.space_after = Pt(5)
    p_intro.add_run(
        "Cryptocurrency markets operate 24 hours a day with severe volatility, sudden liquidity shocks, "
        "and rapid flash crashes. Market participants require immediate visibility into sharp price movements "
        "without suffering from alert fatigue caused by transient fluctuations or redundant notifications. "
        "Conventional batch processing architectures and monolithic polling scripts fail to provide deterministic "
        "sub-second sliding-window anomaly detection, suffer from single points of failure, and struggle to scale "
        "across expanding ticker catalogs. To address this challenge, this project implements a resilient, "
        "event-driven streaming data pipeline that ingests live market data from the Binance public REST API, "
        "publishes validated events into an Apache Kafka distributed message log, and evaluates a sliding-window "
        "detection algorithm in memory to dispatch actionable anomaly notifications for acute price drops and spikes."
    )

    p_obj_lead = doc.add_paragraph()
    p_obj_lead.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_obj_lead.paragraph_format.line_spacing = 1.15
    p_obj_lead.paragraph_format.space_after = Pt(3)
    p_obj_lead.add_run("The core objectives of this project are:")

    objectives = [
        ("Asynchronous Market Data Ingestion: ",
         "Construct a robust ingestion producer that polls public ticker endpoints at configurable cadences (5-second intervals) across target trading pairs (BTCUSDT, ETHUSDT, SOLUSDT) with automated exponential backoff and HTTP rate-limit compliance."),
        ("Distributed Message Log & Partition-Level Ordering: ",
         "Design an Apache Kafka messaging backbone operating in KRaft mode, employing symbol-keyed message partitioning across a multi-partition topic ('crypto-prices') to strictly guarantee per-symbol FIFO chronological order."),
        ("Deterministic Sliding-Window Anomaly Engine: ",
         "Develop a decoupled stream processing detector that maintains chronological price samples across a sliding temporal window (5-minute window) and calculates relative movements against historical window highs and lows."),
        ("Intelligent Alert Suppression & Cooldown: ",
         "Formulate a direction-aware cooldown mechanism ensuring ALERT_COOLDOWN_SECONDS >= WINDOW_SECONDS, thereby eliminating duplicate alert cascades when a depressed or elevated price persists inside the sliding window."),
        ("Fault Tolerance, Verification & Synthetic Simulation: ",
         "Incorporate strict schema validation, defensive handling of malformed payloads without consumer stalling, and a deterministic synthetic price generator to thoroughly verify pipeline resilience and alarm triggering without requiring live market collapses."),
    ]

    for title, desc in objectives:
        p_obj = doc.add_paragraph()
        p_obj.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_obj.paragraph_format.line_spacing = 1.15
        p_obj.paragraph_format.space_after = Pt(3)
        p_obj.paragraph_format.left_indent = Inches(0.25)
        r_t = p_obj.add_run(f"•  {title}")
        r_t.font.name = "Times New Roman"
        r_t.font.bold = True
        r_d = p_obj.add_run(desc)
        r_d.font.name = "Times New Roman"

    # ---------------------------------------------------------
    # SECTION 3: WORK COMPLETED SO FAR
    # ---------------------------------------------------------
    s3_h = doc.add_paragraph()
    s3_h.paragraph_format.space_before = Pt(12)
    s3_h.paragraph_format.space_after = Pt(4)
    r_s3 = s3_h.add_run("3. Work Completed So Far")
    r_s3.font.name = "Times New Roman"
    r_s3.font.size = Pt(14)
    r_s3.font.bold = True

    # 3.1 Tech Stack & Architecture Overview
    p_arch = doc.add_paragraph()
    p_arch.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_arch.paragraph_format.line_spacing = 1.15
    p_arch.paragraph_format.space_after = Pt(4)
    r_sub1 = p_arch.add_run("3.1 System Architecture and Technology Stack\n")
    r_sub1.font.bold = True
    p_arch.add_run(
        "The project is structured as an asynchronous event-driven streaming pipeline consisting of five primary "
        "subsystems: the Ingestion Producer, the Apache Kafka Broker, the Stream Consumer, the Pure Window Detector, "
        "and the Notification Dispatcher. The end-to-end data flow operates as follows:\n"
        "[Binance Public API / Synthetic Simulator]  -->  (HTTP Poller / Backoff Engine)  -->  "
        "[Producer: PricePublisher]  -->  {Kafka Topic: crypto-prices, 3 Partitions, Keyed by Symbol}  -->  "
        "[Consumer: Group crypto-alert-detector]  -->  (Pure In-Memory Detector)  -->  "
        "[Alert Dispatcher: Structured Logging + Mock Email + alerts.log]"
    )

    p_tech = doc.add_paragraph()
    p_tech.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_tech.paragraph_format.line_spacing = 1.15
    p_tech.paragraph_format.space_after = Pt(4)
    p_tech.add_run(
        "The technological stack was chosen specifically for low-latency streaming and high architectural reliability:\n"
        "• Language: Python 3.13 / 3.11+ utilizing typed dataclasses, type hints, and pure functional logic.\n"
        "• Messaging Infrastructure: Apache Kafka 3.7+ in KRaft mode (single-node, ZooKeeper-less) orchestrated via Docker Compose.\n"
        "• Kafka Client: confluent-kafka (v2.15.1), leveraging high-performance C-level librdkafka bindings.\n"
        "• HTTP Ingestion: requests (v2.32.3) with persistent Session connection pooling and User-Agent headers.\n"
        "• Configuration: python-dotenv (v1.0.1) paired with an immutable, strictly validated Settings dataclass.\n"
        "• Verification & Testing: pytest (v8.3.3) and pytest-cov (v7.1.0) with 108 unit and integration tests passing."
    )

    # 3.2 Key Implementation Details
    p_impl = doc.add_paragraph()
    p_impl.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_impl.paragraph_format.line_spacing = 1.15
    p_impl.paragraph_format.space_after = Pt(4)
    r_sub2 = p_impl.add_run("3.2 Key Implementation Details\n")
    r_sub2.font.bold = True
    p_impl.add_run(
        "1. Strict Data Contract (schema.py): Defined an immutable PriceEvent schema containing schema_version (int), "
        "symbol (str), price (finite positive float), currency ('USDT'), timestamp (ISO 8601 UTC with ms precision and 'Z' suffix), "
        "and source ('binance' or 'simulator'). Non-UTC timestamps, NaN/Inf prices, and non-object payloads are strictly rejected.\n"
        "2. Resilient Producer Loop (producer/__main__.py, binance_client.py): Queries Binance ticker endpoints in batch using "
        "compact JSON symbol lists. Employs exponential backoff doubling from 1s to 60s with +/-10% random jitter upon network failures. "
        "When HTTP 429 or 418 rate-limiting occurs, it extracts and respects Retry-After headers up to 300 seconds.\n"
        "3. Idempotent Kafka Publishing (publisher.py): Messages are published with acks='all', enable.idempotence=True, and linger.ms=50. "
        "Kafka message keys are assigned the coin symbol string (e.g., 'BTCUSDT'), ensuring that all events for a coin map to the same partition. "
        "Internal BufferError overflows are mitigated by draining callbacks via poll(1.0) before re-attempting delivery.\n"
        "4. Decoupled Sliding Window Algorithm (detector.py): The Detector class is entirely decoupled from Kafka, accepting pure "
        "PriceEvent objects. It maintains an in-memory deque of (timestamp, price) per symbol. As new events arrive, out-of-order or duplicate "
        "timestamps are discarded. Samples older than (event.timestamp - window_seconds) are evicted. Movement percentages are computed as:\n"
        "   Drop % = ((Window High - Current Price) / Window High) * 100\n"
        "   Spike % = ((Current Price - Window Low) / Window Low) * 100\n"
        "Thresholds apply floating-point tolerance (FLOAT_TOLERANCE = 1e-9). Alarms are fired only when the per-symbol cooldown has elapsed.\n"
        "5. Automated Simulation & E2E Harness (simulator.py, e2e_check.py): Created a synthetic price generator featuring bounded uniform "
        "random walk (+/-0.1%) and scripted anomaly events (a 3-tick ~6.5% drop in BTC and a 3-tick ~6.7% spike in ETH). An end-to-end "
        "runner verifies that exactly 1 DROP and 1 SPIKE alert occur within a 52-second demo run."
    )

    # 3.3 Module Status Table
    p_tbl_lbl = doc.add_paragraph()
    p_tbl_lbl.paragraph_format.space_before = Pt(4)
    p_tbl_lbl.paragraph_format.space_after = Pt(2)
    r_tbl_lbl = p_tbl_lbl.add_run("Table 1: Architectural Component Implementation and Verification Status")
    r_tbl_lbl.font.bold = True
    r_tbl_lbl.font.size = Pt(11)

    stat_table = doc.add_table(rows=6, cols=4)
    stat_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    stat_table.autofit = False

    table_data = [
        ("Subsystem / Module", "Primary Files", "Status", "Test Verification"),
        ("Data Ingestion & Client", "binance_client.py, __main__.py", "Completed", "Mocked HTTP, 429 backoff, 93% coverage"),
        ("Message Schema & Config", "schema.py, config.py", "Completed", "Strict types, ISO 8601 UTC, 61 unit tests"),
        ("Kafka Publisher", "publisher.py, scripts/*.ps1", "Completed", "Idempotent, BufferError retries, 81% cov"),
        ("Detection Engine", "detector.py, alerts.py", "Completed", "Sliding window, cooldown, 100% pure coverage"),
        ("Simulation & Hardening", "simulator.py, e2e_check.py", "Completed", "Deterministic crash/spike, broker outage verified"),
    ]

    col_widths = [Inches(1.8), Inches(2.2), Inches(1.0), Inches(1.27)]
    for r_idx, row_content in enumerate(table_data):
        row = stat_table.rows[r_idx]
        for c_idx, text in enumerate(row_content):
            cell = row.cells[c_idx]
            cell.width = col_widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            if r_idx == 0:
                set_cell_background(cell, "E5E7EB")
                r.font.bold = True
                r.font.size = Pt(10)
            else:
                set_cell_background(cell, "FFFFFF" if r_idx % 2 == 1 else "F9FAFB")
                r.font.size = Pt(9.5)

    # 3.4 Engineering Challenges & Resolutions
    p_chal = doc.add_paragraph()
    p_chal.paragraph_format.space_before = Pt(6)
    p_chal.paragraph_format.line_spacing = 1.15
    p_chal.paragraph_format.space_after = Pt(4)
    r_sub3 = p_chal.add_run("3.3 Technical Challenges Faced and Resolutions\n")
    r_sub3.font.bold = True
    p_chal.add_run(
        "• Challenge 1 (Alert Cascading During Prolonged Drops): When a coin crashes by 6%, the depressed price remains in the 5-minute "
        "sliding window. If cooldown is shorter than the window, every incoming tick continues to evaluate against the old window high, "
        "causing an alert blizzard. Resolution: Analyzed window dynamics and established the architectural invariant that "
        "ALERT_COOLDOWN_SECONDS must be >= WINDOW_SECONDS, ensuring alerts only re-trigger after the window completely flushes.\n"
        "• Challenge 2 (Poison-Pill Message Resilience): Corrupted or non-conforming messages on the Kafka topic could cause consumer "
        "crash loops. Resolution: Implemented a robust handle_message() pipeline that traps JSONDecodeError and ValueError, logs structured "
        "warnings, and commits the consumer offset, advancing the partition cursor safely without stalling the stream.\n"
        "• Challenge 3 (Cross-Platform Signal Handling): On Windows PowerShell/cmd consoles within process groups, standard SIGINT (Ctrl+C) "
        "was intercepted. Resolution: Configured dual signal traps for both SIGINT and SIGBREAK (CTRL_BREAK_EVENT) alongside threading.Event "
        "tokens to ensure clean consumer offset commits and producer flush() execution during shutdown."
    )

    # ---------------------------------------------------------
    # SECTION 4: CURRENT PROGRESS AND FUTURE PLAN
    # ---------------------------------------------------------
    s4_h = doc.add_paragraph()
    s4_h.paragraph_format.space_before = Pt(12)
    s4_h.paragraph_format.space_after = Pt(4)
    r_s4 = s4_h.add_run("4. Current Progress and Future Plan")
    r_s4.font.name = "Times New Roman"
    r_s4.font.size = Pt(14)
    r_s4.font.bold = True

    p_prog = doc.add_paragraph()
    p_prog.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_prog.paragraph_format.line_spacing = 1.15
    p_prog.paragraph_format.space_after = Pt(4)
    r_sub4 = p_prog.add_run("4.1 Current Progress Assessment (85% Completed)\n")
    r_sub4.font.bold = True
    p_prog.add_run(
        "The project has achieved approximately 85% completion. The core backend streaming architecture, real-time "
        "market data ingestion, Kafka broker setup, pure sliding-window anomaly detection engine, alert suppression logic, "
        "automated test suite (108 tests passing with 100% core coverage), and resilience hardening scripts (testing broker outages, "
        "bad URLs, malformed messages, and graceful shutdowns) are fully implemented and verified against the Definition of Done. "
        "The remaining 15% scope encompasses non-blocking stretch goals and visual monitoring enhancements."
    )

    p_curr = doc.add_paragraph()
    p_curr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_curr.paragraph_format.line_spacing = 1.15
    p_curr.paragraph_format.space_after = Pt(4)
    r_sub5 = p_curr.add_run("4.2 Work Currently in Progress\n")
    r_sub5.font.bold = True
    p_curr.add_run(
        "Current development focuses on: (1) Benchmarking consumer window evaluation throughput under high-frequency synthetic workloads; "
        "(2) Designing the message schema for a secondary Kafka output topic ('crypto-alerts') to decouple alert consumption; and "
        "(3) Formalizing unit test fixtures to validate window state replay mechanisms across consumer reboots."
    )

    p_fut = doc.add_paragraph()
    p_fut.paragraph_format.space_before = Pt(4)
    p_fut.paragraph_format.line_spacing = 1.15
    p_fut.paragraph_format.space_after = Pt(2)
    r_sub6 = p_fut.add_run("4.3 Remaining Tasks and Realistic Timeline")
    r_sub6.font.bold = True

    # Timeline Table
    time_data = [
        ("Phase / Milestone", "Planned Deliverables & Objectives", "Target Timeline"),
        ("Phase 1: Secondary Alert Topic", "Publish Alert dataclass to 'crypto-alerts' Kafka topic for downstream microservices.", "Weeks 1 - 2"),
        ("Phase 2: State Warmup Replay", "Implement Kafka offset rewind to reconstruct sliding window history upon consumer restart.", "Weeks 2 - 3"),
        ("Phase 3: Real Notification Channels", "Integrate SMTP/MailHog and Telegram/Discord webhook alert dispatchers.", "Weeks 3 - 4"),
        ("Phase 4: Final Report & Viva Defense", "Complete dissertation write-up, slide deck preparation, and final viva review.", "Weeks 5 - 6"),
    ]

    time_table = doc.add_table(rows=len(time_data), cols=3)
    time_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    time_table.autofit = False

    t_widths = [Inches(1.8), Inches(3.3), Inches(1.17)]
    for r_idx, row_content in enumerate(time_data):
        row = time_table.rows[r_idx]
        for c_idx, text in enumerate(row_content):
            cell = row.cells[c_idx]
            cell.width = t_widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            if r_idx == 0:
                set_cell_background(cell, "E5E7EB")
                r.font.bold = True
                r.font.size = Pt(10)
            else:
                set_cell_background(cell, "FFFFFF" if r_idx % 2 == 1 else "F9FAFB")
                r.font.size = Pt(9.5)

    doc.save(str(target_path))
    print(f"Generated: {target_path}")


def create_viva_prep(target_path: pathlib.Path):
    doc = docx.Document()
    set_doc_geometry(doc)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11.5)
    normal_style.font.color.rgb = RGBColor(20, 20, 20)

    footer = doc.sections[0].footer
    add_footer_page_number(footer.paragraphs[0])

    # Header
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(4)
    run_t = title_p.add_run("VIVA VOCE PREPARATION GUIDE\n")
    run_t.font.name = "Times New Roman"
    run_t.font.size = Pt(16)
    run_t.font.bold = True
    run_sub = title_p.add_run("Real-Time Cryptocurrency Price Tracker and Anomaly Detection Pipeline\n")
    run_sub.font.name = "Times New Roman"
    run_sub.font.size = Pt(12)
    run_sub.font.bold = True
    run_meta = title_p.add_run("Student: Shachi Tripathi | Enrollment No.: 230160203107 | GD Goenka University\n")
    run_meta.font.name = "Times New Roman"
    run_meta.font.size = Pt(10.5)
    run_meta.font.italic = True

    # 1. Plain-Language Architecture Explanation
    h1 = doc.add_paragraph()
    h1.paragraph_format.space_before = Pt(8)
    h1.paragraph_format.space_after = Pt(4)
    r1 = h1.add_run("1. Plain-Language End-to-End Walkthrough of the System")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(13.5)
    r1.font.bold = True

    p_walk = doc.add_paragraph()
    p_walk.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_walk.paragraph_format.line_spacing = 1.15
    p_walk.paragraph_format.space_after = Pt(6)
    p_walk.add_run(
        "Imagine you want to monitor Bitcoin, Ethereum, and Solana 24/7 and receive an instant alert if any coin "
        "suddenly crashes or pumps by more than 5% within 5 minutes. Here is how our project accomplishes this end-to-end:\n\n"
        "1. Ingestion (The Producer): Every 5 seconds, our Producer service wakes up and queries the Binance public REST API "
        "for current prices of BTCUSDT, ETHUSDT, and SOLUSDT. If Binance is temporarily down or rate-limiting us, the producer "
        "does not crash; it uses exponential backoff and jitter to retry cleanly. When running in Simulation Mode, the producer "
        "substitutes live API calls with a synthetic random-walk generator that executes scripted price crashes and spikes on demand.\n\n"
        "2. Messaging Backbone (Apache Kafka): The producer wraps each price into a strictly validated JSON message ('PriceEvent') "
        "with an ISO 8601 UTC timestamp and publishes it to Apache Kafka. The Kafka topic ('crypto-prices') has 3 partitions. "
        "Crucially, each message is keyed by its coin symbol (e.g. key='BTCUSDT'). Kafka hashes this key, guaranteeing that all "
        "events for a specific coin always land on the exact same partition in strictly chronological FIFO order.\n\n"
        "3. Stream Processing & In-Memory Sliding Window (The Consumer & Detector): The Consumer belongs to consumer group "
        "'crypto-alert-detector' and continuously reads messages from Kafka. For each valid message, it passes the event to our "
        "pure 'Detector' engine. The detector maintains an in-memory sliding deque of (timestamp, price) pairs for each coin. "
        "It automatically evicts any samples older than 5 minutes. It then identifies the highest and lowest prices in that window "
        "and computes whether the current price dropped >= 5% from the high or spiked >= 5% from the low.\n\n"
        "4. Spam Suppression & Alert Dispatching: To prevent a single 6% crash from firing 60 repeat alerts as the depressed price "
        "lingers in the window, our detector enforces an intelligent cooldown: ALERT_COOLDOWN_SECONDS >= WINDOW_SECONDS (300 seconds). "
        "Once verified, the alert is sent to an AlertDispatcher, which logs a structured WARNING, displays a formatted mock email in the "
        "terminal, and appends it to alerts.log. Finally, the consumer commits the Kafka offset, ensuring at-least-once reliability."
    )

    # 2. 15 Viva Questions and Model Answers
    h2 = doc.add_paragraph()
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(4)
    r2 = h2.add_run("2. Top 15 Viva Questions with Model Answers")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(13.5)
    r2.font.bold = True

    qa_list = [
        ("Q1: Why did you choose Apache Kafka over a standard message broker like RabbitMQ or Redis Pub/Sub?",
         "Model Answer: Apache Kafka was chosen because it is an immutable distributed commit log designed for high-throughput streaming. "
         "Unlike RabbitMQ, where messages are deleted once acknowledged, Kafka retains messages on disk across configured retention windows. "
         "This allows multiple independent consumers (e.g., our detector and a future dashboard) to read the same stream at their own pace, "
         "and enables replaying historical price events to warm up sliding windows after a consumer restart."),

        ("Q2: How do you guarantee that price events for a specific coin arrive in strict chronological order?",
         "Model Answer: In Kafka, message ordering is strictly guaranteed within a partition, but not across partitions. We configure our topic "
         "with 3 partitions and assign the coin symbol (e.g., 'BTCUSDT') as the Kafka message key. Kafka's default murmur2 partitioner hashes "
         "the key to the same partition index every time. Consequently, all BTC events flow into the same partition, preserving strict FIFO ordering."),

        ("Q3: Explain the sliding-window algorithm in detector.py. What is its time and space complexity?",
         "Model Answer: The Detector maintains a per-symbol deque of (timestamp, price). Upon receiving an event, it discards any duplicate or "
         "out-of-order timestamps (timestamp <= last_timestamp). It appends the new sample and evicts elements from the left whose timestamp is "
         "older than (event.timestamp - window_seconds). With a 5-second poll interval and a 300-second window, the deque stores at most 60 items. "
         "Finding min and max takes O(N) where N <= 60, which executes in microseconds, and space complexity is O(N) per symbol."),

        ("Q4: Why must the alert cooldown period (ALERT_COOLDOWN_SECONDS) be greater than or equal to the window size (WINDOW_SECONDS)?",
         "Model Answer: If a cryptocurrency drops by 6% in tick 1, the price stays depressed. In tick 2, tick 3, etc., comparing the current price "
         "against the historical window high still calculates a >= 5% drop. If cooldown is shorter than the window (e.g. 30s cooldown with a 300s window), "
         "the detector will re-alert repeatedly every 30 seconds for the exact same market move. Setting cooldown >= window ensures old high samples "
         "have completely aged out before a new DROP alert can fire."),

        ("Q5: How does your producer handle Binance API rate limits and network outages?",
         "Model Answer: In binance_client.py, we implement calculate_backoff(). On network timeouts or connection drops, the producer doubles its "
         "delay exponentially (1s -> 2s -> 4s -> ... up to 60s) with +/-10% random jitter to avoid thundering herd issues. If Binance returns HTTP 429 "
         "or 418 (rate-limited), our client parses the 'Retry-After' header and pauses for that exact duration (capped at 300s). The process never crashes."),

        ("Q6: What is Kafka KRaft mode and why did you use it instead of ZooKeeper?",
         "Model Answer: KRaft (Kafka Raft Metadata mode) is Kafka's modern consensus protocol that manages cluster metadata directly within Kafka brokers. "
         "We used KRaft because it eliminates the external ZooKeeper dependency, reducing container memory overhead, simplifying Docker Compose orchestration, "
         "and enabling sub-second metadata failover and topic creation on a developer laptop."),

        ("Q7: How does the simulation mode work, and why was it necessary for this project?",
         "Model Answer: Real cryptocurrency crashes of >= 5% happen unpredictably and might not occur during a 10-minute viva evaluation. In simulator.py, "
         "we built a deterministic synthetic price generator. It applies bounded uniform noise (+/-0.1%) during normal ticks and executes scripted scenarios: "
         "a 3-tick drop of ~2.2%/tick (~6.5% total drop) in BTC after tick 20, and a 3-tick spike of ~2.2%/tick (~6.7% total spike) in ETH after tick 60. "
         "This allows our automated test suite (e2e_check.py) to reliably verify detection in 52 seconds."),

        ("Q8: How does the consumer ensure at-least-once message processing without getting blocked by malformed messages?",
         "Model Answer: In consumer/__main__.py, we disable auto-commit (enable.auto.commit=False). In handle_message(), we wrap JSON deserialization "
         "and schema validation in a try-except block. If a poison-pill message (empty string, bad JSON, or missing field) arrives, we log a warning, "
         "skip processing, and return True to commit the offset. This advances the partition pointer past the bad message so the consumer never hangs."),

        ("Q9: Why did you enforce ISO 8601 UTC timestamps with millisecond precision, and why reject timezone-naive datetimes?",
         "Model Answer: Financial event logs across distributed systems must be unambiguous. Timezone-naive datetimes depend on local system clock "
         "settings, which causes subtle bugs during daylight saving shifts or across cloud servers. By enforcing UTC ISO 8601 strings with a 'Z' suffix, "
         "we ensure deterministic comparisons and reproducibility across any timezone."),

        ("Q10: Why did you decouple the Detector class entirely from Kafka?",
         "Model Answer: Decoupling follows the Single Responsibility Principle and hexagonal architecture. The Detector contains pure business logic: "
         "it takes a PriceEvent dataclass and returns a list of Alert dataclasses. Because it has zero Kafka imports, we can run fast, isolated unit tests "
         "with synthetic test tables in milliseconds without spinning up Docker or Kafka brokers, achieving 100% test coverage."),

        ("Q11: What challenges did you face with process shutdown and signal handling on Windows?",
         "Model Answer: On Windows, when child processes run in separate process groups, standard CTRL_C_EVENT signals are blocked by the OS console layer. "
         "We resolved this by registering signal handlers for both SIGINT and SIGBREAK (CTRL_BREAK_EVENT) and passing shutdown events to threading loops. "
         "This guarantees that when stopped, the producer flushes unflushed messages via publisher.flush(10.0) and the consumer cleanly leaves its group."),

        ("Q12: Why did you introduce a float tolerance (FLOAT_TOLERANCE = 1e-9) in price detection calculations?",
         "Model Answer: Binary floating-point arithmetic (IEEE 754) suffers from precision representation quirks (e.g. 5.000000000000001 or 4.999999999999999). "
         "If a price drop mathematically equals exactly 5.0%, a naive 'drop >= 5.0' check could fail due to float inaccuracies. Using 'drop >= (threshold - 1e-9)' "
         "guarantees robust, predictable boundary evaluation."),

        ("Q13: How does the producer handle Kafka buffer overflows (BufferError)?",
         "Model Answer: When Kafka brokers experience transient latency, the local librdkafka producer queue can fill up, raising a BufferError. "
         "In publisher.py, we catch BufferError, call poll(1.0) to serve pending delivery callbacks and drain queued messages, and then re-attempt "
         "the produce call. This prevents message drops during temporary broker pressure."),

        ("Q14: How did you verify the resilience and fault tolerance of the entire system?",
         "Model Answer: We wrote 4 dedicated hardening scripts: (1) hardening_broker.py stops and restarts the Kafka Docker container for 20s to verify "
         "producer/consumer reconnection; (2) hardening_bad_url.py tests exponential backoff against dead URLs; (3) hardening_malformed.py injects 6 "
         "corrupted message formats; and (4) hardening_shutdown.py confirms clean exit code 0 under SIGBREAK."),

        ("Q15: What are the key limitations of your current implementation, and what would you build next?",
         "Model Answer: Currently, consumer restart clears in-memory deque state, requiring a 5-minute warm-up window before new alerts can fire. "
         "Additionally, alerts are printed to console and appended to alerts.log rather than sent via real SMTP or webhooks. As outlined in our future plan, "
         "we will implement Kafka offset rewind to replay historical ticks on startup, publish alerts to a dedicated 'crypto-alerts' topic, and integrate "
         "production-grade SMTP and Discord/Telegram alert notification dispatchers."),
    ]

    for q, a in qa_list:
        p_q = doc.add_paragraph()
        p_q.paragraph_format.space_before = Pt(6)
        p_q.paragraph_format.space_after = Pt(2)
        r_q = p_q.add_run(q)
        r_q.font.name = "Times New Roman"
        r_q.font.size = Pt(11)
        r_q.font.bold = True
        r_q.font.color.rgb = RGBColor(15, 23, 42)

        p_a = doc.add_paragraph()
        p_a.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_a.paragraph_format.line_spacing = 1.15
        p_a.paragraph_format.space_after = Pt(4)
        r_a = p_a.add_run(a)
        r_a.font.name = "Times New Roman"
        r_a.font.size = Pt(10.5)

    doc.save(str(target_path))
    print(f"Generated: {target_path}")


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent

    # Generate Progress Report
    pr_shachi_path = root / "Progress_Report_Shachi_Tripathi.docx"
    pr_name_path = root / "Progress_Report_[NAME].docx"
    create_progress_report(pr_shachi_path)
    create_progress_report(pr_name_path)

    # Generate Viva Prep
    vp_shachi_path = root / "Viva_Prep_Shachi_Tripathi.docx"
    vp_name_path = root / "Viva_Prep_[NAME].docx"
    create_viva_prep(vp_shachi_path)
    create_viva_prep(vp_name_path)
