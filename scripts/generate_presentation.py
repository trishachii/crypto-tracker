"""
generate_presentation.py
Generates the comprehensive academic presentation based on PPT_Template1.pptx
for Shacchi Tripathi, under the guidance of Prof. Prakhar Mishra.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

TEMPLATE_PATH = "PPT_Template1.pptx"
OUTPUT_PATH = "Project_Presentation_Shacchi_Tripathi.pptx"

# Exact template brand colors
COLOR_NAVY = RGBColor(0x12, 0x39, 0x86)       # #123986 (Headers / Primary)
COLOR_GOLD = RGBColor(0xB3, 0xA2, 0x45)       # #B3A245 (Accent / Subheaders)
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)      # #FFFFFF (Cover text)
COLOR_DARK = RGBColor(0x21, 0x25, 0x29)       # #212529 (Body text)
COLOR_MUTED = RGBColor(0x55, 0x55, 0x55)      # #555555 (Secondary text)
COLOR_ACCENT_BLUE = RGBColor(0x1B, 0x56, 0xBE)# #1B56BE (Bullet headings)
COLOR_CARD_BG = RGBColor(0xF4, 0xF6, 0xFA)    # Light gray-blue card background
COLOR_CARD_BORDER = RGBColor(0xD0, 0xD7, 0xDE)# Subtle card border
COLOR_GREEN = RGBColor(0x1E, 0x7E, 0x34)      # Status green
COLOR_RED = RGBColor(0xC8, 0x23, 0x33)        # Alert red

def format_bullet_card(slide, left, top, width, height, title, items, badge=""):
    """Creates a cleanly styled professional content card with title and bullet points."""
    # Background card shape
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = COLOR_CARD_BG
    card.line.color.rgb = COLOR_CARD_BORDER
    card.line.width = Pt(1.2)
    
    # Text box inside card
    margin = Inches(0.18)
    tb = slide.shapes.add_textbox(left + margin, top + Inches(0.12), width - (margin * 2), height - Inches(0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    # Title paragraph
    p_title = tf.paragraphs[0]
    p_title.text = title.upper()
    p_title.font.name = "Calibri"
    p_title.font.size = Pt(13)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_NAVY
    p_title.space_after = Pt(8)
    
    # Items
    for item in items:
        p = tf.add_paragraph()
        p.font.name = "Calibri"
        p.font.size = Pt(11)
        p.space_after = Pt(4)
        
        # Check if item has header prefix (e.g. "Key: Value")
        if ":" in item:
            hdr, val = item.split(":", 1)
            run1 = p.add_run()
            run1.text = "• " + hdr + ":"
            run1.font.bold = True
            run1.font.color.rgb = COLOR_ACCENT_BLUE
            
            run2 = p.add_run()
            run2.text = val
            run2.font.bold = False
            run2.font.color.rgb = COLOR_DARK
        else:
            run = p.add_run()
            run.text = "• " + item
            run.font.bold = False
            run.font.color.rgb = COLOR_DARK

def set_slide_title(slide, title_text):
    """Sets slide title in standard template styling."""
    title_shape = None
    for shape in slide.shapes:
        if shape.has_text_frame and shape.name.startswith("Title"):
            title_shape = shape
            break
            
    if not title_shape:
        # Create standard title box if missing
        title_shape = slide.shapes.add_textbox(Inches(0.94), Inches(0.15), Inches(11.45), Inches(1.15))
        
    tf = title_shape.text_frame
    tf.text = title_text
    p = tf.paragraphs[0]
    p.font.name = "Calibri"
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = COLOR_NAVY
    p.alignment = PP_ALIGN.LEFT

def clear_existing_body_content(slide):
    """Removes non-title, non-background placeholder textboxes so we can build custom cards."""
    shapes_to_remove = []
    for s in slide.shapes:
        if s.name == "TextBox 1" or (s.has_text_frame and "Title" not in s.name and "TextBox 3" not in s.name and "TextBox 5" not in s.name and "TextBox 6" not in s.name and "TextBox 7" not in s.name and "TextBox 9" not in s.name):
            shapes_to_remove.append(s)
            
    for s in shapes_to_remove:
        # Remove shape by clearing text or moving/shrinking
        sp = s._element
        sp.getparent().remove(sp)

def build_presentation():
    print(f"Loading template: {TEMPLATE_PATH}")
    prs = Presentation(TEMPLATE_PATH)
    
    # =========================================================================
    # SLIDE 1: Cover Slide
    # =========================================================================
    print("Formatting Slide 1 (Cover)...")
    slide1 = prs.slides[0]
    for shape in slide1.shapes:
        if not shape.has_text_frame:
            continue
        name = shape.name
        tf = shape.text_frame
        
        if name == "TextBox 3":
            # Title
            tf.text = "Real-Time Cryptocurrency Price Tracking, Anomaly Detection & Streaming Analytics Pipeline"
            p = tf.paragraphs[0]
            p.font.name = "Calibri"
            p.font.size = Pt(30)
            p.font.bold = True
            p.font.color.rgb = COLOR_WHITE
            p.alignment = PP_ALIGN.LEFT
            
        elif name == "TextBox 5":
            # Session & Purpose
            tf.text = "Academic Project Presentation | Session 2024–2025\n(Submitted in Partial Fulfillment of the Requirements for B.Tech in CSE)"
            for p in tf.paragraphs:
                p.font.name = "Calibri"
                p.font.size = Pt(13)
                p.font.color.rgb = COLOR_WHITE
                p.alignment = PP_ALIGN.LEFT
                
        elif name == "TextBox 6":
            # Submitted By
            tf.clear()
            p1 = tf.paragraphs[0]
            p1.text = "SUBMITTED BY:"
            p1.font.name = "Calibri"
            p1.font.size = Pt(12)
            p1.font.bold = True
            p1.font.color.rgb = COLOR_GOLD
            
            p2 = tf.add_paragraph()
            p2.text = "Shacchi Tripathi"
            p2.font.name = "Calibri"
            p2.font.size = Pt(15)
            p2.font.bold = True
            p2.font.color.rgb = COLOR_WHITE
            
            p3 = tf.add_paragraph()
            p3.text = "B.Tech Computer Science & Engineering\nRoll No: 220010101000"
            p3.font.name = "Calibri"
            p3.font.size = Pt(11)
            p3.font.color.rgb = COLOR_WHITE
            
        elif name == "TextBox 7":
            # Under Guidance Of
            tf.clear()
            p1 = tf.paragraphs[0]
            p1.text = "UNDER THE GUIDANCE OF:"
            p1.font.name = "Calibri"
            p1.font.size = Pt(12)
            p1.font.bold = True
            p1.font.color.rgb = COLOR_GOLD
            
            p2 = tf.add_paragraph()
            p2.text = "Prof. Prakhar Mishra"
            p2.font.name = "Calibri"
            p2.font.size = Pt(15)
            p2.font.bold = True
            p2.font.color.rgb = COLOR_WHITE
            
            p3 = tf.add_paragraph()
            p3.text = "Assistant Professor, Department of CSE\nSchool of Engineering & Sciences"
            p3.font.name = "Calibri"
            p3.font.size = Pt(11)
            p3.font.color.rgb = COLOR_WHITE
            
        elif name == "TextBox 9":
            # University
            tf.clear()
            p1 = tf.paragraphs[0]
            p1.text = "DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING\nSCHOOL OF ENGINEERING AND SCIENCES\nGD GOENKA UNIVERSITY, GURGAON, INDIA"
            p1.font.name = "Calibri"
            p1.font.size = Pt(11)
            p1.font.bold = True
            p1.font.color.rgb = COLOR_WHITE
            p1.alignment = PP_ALIGN.LEFT

    # =========================================================================
    # SLIDE 2: Table of Contents
    # =========================================================================
    print("Formatting Slide 2 (Table of Contents)...")
    slide2 = prs.slides[1]
    set_slide_title(slide2, "Table of Contents")
    clear_existing_body_content(slide2)
    
    format_bullet_card(slide2, Inches(1.0), Inches(1.6), Inches(5.4), Inches(5.3), 
        "Section I: Foundations & Architecture", [
            "01. Problem Statement: High-frequency crypto volatility & polling limits",
            "02. Project Objectives: Sub-second latency, fault tolerance & visual analytics",
            "03. System Architecture: Distributed 3-tier reactive pipeline overview",
            "04. Market Data Ingestion Tier: Binance WebSocket client & watchdog",
            "05. Distributed Streaming Backbone: Apache Kafka in KRaft mode & partitioning",
            "06. Data Contract & Schema Normalization: PriceEvent model & validation"
        ])
    
    format_bullet_card(slide2, Inches(6.8), Inches(1.6), Inches(5.5), Inches(5.3), 
        "Section II: Processing, UI & Validation", [
            "07. Sliding-Window Anomaly Detection: Rolling math, extreme spikes & drops",
            "08. Multi-Channel Alert Dispatching: Logs, dynamic email delivery & audit trail",
            "09. Real-Time Web Gateway: FastAPI async bridge & isolated consumer group",
            "10. Trader-Centric Dark Dashboard: Chart.js multi-window curves & live tiles",
            "11. System Hardening & Fault Tolerance: Backoff, recovery & graceful shutdown",
            "12. Quantitative Evaluation & Verification: 113 unit tests & performance metrics",
            "13. Conclusion & Future Roadmap: Realized outcomes & scaling trajectory"
        ])

    # =========================================================================
    # SLIDE 3: Problem Statement
    # =========================================================================
    print("Formatting Slide 3 (Problem Statement)...")
    slide3 = prs.slides[2]
    set_slide_title(slide3, "Problem Statement & Industry Context")
    clear_existing_body_content(slide3)
    
    format_bullet_card(slide3, Inches(1.0), Inches(1.6), Inches(3.6), Inches(5.3),
        "Crypto Market Volatility", [
            "24/7 Uninterrupted Trading: Global markets never sleep with continuous price action across exchanges.",
            "Flash Crashes & Liquidity Squeezes: Sudden 5%+ price deviations occur within split seconds due to algorithmic order liquidation.",
            "Information Asymmetry: Retail traders operate at a disadvantage without institutional-grade streaming tools.",
            "High Financial Stakes: Delayed alerts translate directly into severe capital loss or missed arbitrage execution."
        ])
        
    format_bullet_card(slide3, Inches(4.85), Inches(1.6), Inches(3.6), Inches(5.3),
        "Flaws of REST Polling", [
            "Latency Blind Spots: 5-to-10 second polling intervals completely miss microsecond volatility surges.",
            "API Rate Limiting (HTTP 429): Frequent polls result in IP bans and temporary data blackouts.",
            "Massive Network Waste: Polling repeatedly consumes bandwidth transmitting identical data during calm periods.",
            "Coupled Architectures: Polling scripts tightly couple ingestion to rendering, risking total pipeline stall."
        ])
        
    format_bullet_card(slide3, Inches(8.7), Inches(1.6), Inches(3.6), Inches(5.3),
        "The Solution Imperative", [
            "Push-Based Ingestion: Persistent full-duplex WebSockets streaming raw trades as they happen.",
            "Decoupled Message Broker: Enterprise streaming buffer handling traffic spikes without backpressure.",
            "Pure-Math Sliding Windows: In-memory O(1) anomaly detection with dynamic thresholding.",
            "Reactive Trading UI: Instant browser push via WebSockets with interactive alerts and charts."
        ])

    # =========================================================================
    # SLIDE 4: Project Objectives
    # =========================================================================
    print("Formatting Slide 4 (Project Objectives)...")
    slide4 = prs.slides[3]
    set_slide_title(slide4, "Project Objectives & Scope")
    clear_existing_body_content(slide4)
    
    format_bullet_card(slide4, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "Core Streaming Objectives", [
            "Sub-Second End-to-End Latency: Ingest, validate, detect, and broadcast ticker updates in under 35 milliseconds.",
            "Resilient Market Data Ingestion: Maintain uninterrupted connection to Binance WebSocket feeds with automated REST polling watchdog fallback.",
            "Distributed Event Streaming: Ingest and persist all market ticks into Apache Kafka in KRaft mode with key-based symbol partitioning."
        ])
        
    format_bullet_card(slide4, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Analytical & Detection Objectives", [
            "Sliding-Window Statistical Detection: Maintain rolling high/low windows (1–15 mins) to flag price drops and surges >= 5% in real time.",
            "Cooldown & De-duplication: Prevent alert fatigue using configurable temporal cooldowns (e.g. 300 seconds per symbol/direction).",
            "Multi-Channel Notification Dispatch: Simultaneous routing to structured console logs, local audit files, and SMTP email alerts."
        ])
        
    format_bullet_card(slide4, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "User Experience & Interface Objectives", [
            "Trader-Centric Web Dashboard: Modern, responsive dark-mode interface built with HTML5, CSS Grid, and Chart.js.",
            "Dual-Channel WebSocket Broadcast: Broadcast normalized live ticks and instantaneous anomaly alert payloads to connected clients.",
            "Interactive Operator Controls: Runtime sliders for threshold and window tuning, audio chime toggles, and multi-symbol focus."
        ])
        
    format_bullet_card(slide4, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Engineering & Quality Objectives", [
            "Zero External Infrastructure Dependencies: Embedded mock modes for seamless offline demonstration and evaluation.",
            "Comprehensive Test Suite: 100% passing automated test coverage across unit, contract, and edge-case behaviors (113 tests).",
            "Production Hardening: Graceful shutdown (SIGINT/SIGTERM), HTTP 429 exponential backoff, and robust error trapping."
        ])

    # Now let's handle the technical slides.
    # Slide 5 in template is "ADD OTHER SLIDES AS PER INDEX"
    # Slide 6 is "Conclusion & Future Scope"
    # Slide 7 is "References"
    # Slide 8 is "Thank You"
    # We will repurpose Slide 5, insert 9 new slides (using slide_layout[0]) right after it,
    # and then populate Conclusion (Slide 15), References (Slide 16), and Thank You (Slide 17).

    layout_content = prs.slide_layouts[0] # The content layout used by slides 2-7
    
    # Let's inspect slide 5 (index 4)
    slide5 = prs.slides[4]
    
    # We will create helper to add new slides between slide 5 and slide 6
    # In python-pptx, add_slide appends to the end of prs.slides.
    # To keep slide 8 ("Thank You") at the very end, we can either:
    # 1. Update slide 5, add 9 technical slides, then add Conclusion slide, References slide, and Thank You slide,
    #    or move XML elements.
    # A cleaner approach in python-pptx:
    # Remember slide 8 has the special background `image3.jpg`.
    # Let's clone / move slide elements or build the sequence cleanly:
    # Slide 1: Cover (Index 0)
    # Slide 2: Table of Contents (Index 1)
    # Slide 3: Problem Statement (Index 2)
    # Slide 4: Objectives (Index 3)
    # Slide 5: System Architecture (Index 4 - reuse template slide 5)
    # Let's add 9 technical slides (Slides 6 to 14)
    # Then Conclusion (Slide 15 - reuse template slide 6)
    # Then References (Slide 16 - reuse template slide 7)
    # Then Thank You (Slide 17 - reuse template slide 8)
    
    # In pptx, prs.slides._sldIdLst controls the order!
    # Let's add the 9 intermediate slides, then rearrange _sldIdLst so Conclusion, References, and Thank You remain at the end.
    
    slide_ids = prs.slides._sldIdLst
    # slide_ids currently has 8 elements (0 to 7)
    # 0: Cover, 1: TOC, 2: Problem, 3: Obj, 4: Placeholder, 5: Conclusion, 6: References, 7: Thank You
    
    new_slides = []
    for _ in range(9):
        s = prs.slides.add_slide(layout_content)
        new_slides.append(s)
        
    # Now prs.slides has 17 slides: 0..7 (original), 8..16 (newly added)
    # Desired order:
    # 0: Cover
    # 1: TOC
    # 2: Problem Statement
    # 3: Objectives
    # 4: System Architecture (orig 4)
    # 5..13: The 9 new slides (orig 8..16)
    # 14: Conclusion (orig 5)
    # 15: References (orig 6)
    # 16: Thank You (orig 7)
    
    # Re-order _sldIdLst elements
    orig_5 = slide_ids[5] # Conclusion
    orig_6 = slide_ids[6] # References
    orig_7 = slide_ids[7] # Thank You
    
    # Remove them and append them to the end of _sldIdLst
    slide_ids.remove(orig_5)
    slide_ids.remove(orig_6)
    slide_ids.remove(orig_7)
    slide_ids.append(orig_5)
    slide_ids.append(orig_6)
    slide_ids.append(orig_7)
    
    # Now prs.slides reflects the exact ordered deck of 17 slides!
    print(f"Total slides configured: {len(prs.slides)}")

    # =========================================================================
    # SLIDE 5: System Architecture & Data Flow
    # =========================================================================
    print("Formatting Slide 5 (System Architecture)...")
    s5 = prs.slides[4]
    set_slide_title(s5, "System Architecture & High-Level Data Flow")
    clear_existing_body_content(s5)
    
    format_bullet_card(s5, Inches(1.0), Inches(1.6), Inches(3.6), Inches(5.3),
        "Tier 1: Ingestion & Buffer", [
            "Binance WebSocket Stream: Full-duplex JSON stream pushes raw symbol trade updates instantly (<10ms).",
            "REST Polling Watchdog: Runs concurrently; triggers automatic polling if WebSocket heartbeat drops.",
            "Validation & Normalization: Ingested payloads validated against strict PriceEvent dataclass contract.",
            "Kafka KRaft Broker: Publishes clean events to 'crypto-prices' topic with symbol-keyed partitioning."
        ])
        
    format_bullet_card(s5, Inches(4.85), Inches(1.6), Inches(3.6), Inches(5.3),
        "Tier 2: Stream Analytics", [
            "Independent Consumer: Anomaly Detector subscribes to 'crypto-prices' using dedicated consumer group.",
            "Sliding Rolling Windows: Maintains timestamped deques (1m, 5m, 15m) tracking High/Low extremes.",
            "Dynamic Threshold Engine: Compares latest price against window extremes; flags swings >= 5%.",
            "Multi-Channel Dispatcher: Emits structured logs, JSON audit records, and SMTP alert emails."
        ])
        
    format_bullet_card(s5, Inches(8.7), Inches(1.6), Inches(3.6), Inches(5.3),
        "Tier 3: Presentation Gateway", [
            "FastAPI ASGI Server: High-performance async gateway bridging Kafka to web browsers.",
            "Non-Interfering Consumer: Uses isolated consumer group to read live prices without stealing detector offsets.",
            "Persistent WebSockets: Pushes live price events and anomaly alerts directly to client dashboards.",
            "Interactive Dashboard: Dark-mode UI with live flash cards, Chart.js multi-window curves, and alert sounds."
        ])

    # =========================================================================
    # SLIDE 6: Market Data Ingestion Tier
    # =========================================================================
    print("Formatting Slide 6 (Market Data Ingestion)...")
    s6 = prs.slides[5]
    set_slide_title(s6, "Market Data Ingestion: WebSocket & Watchdog")
    clear_existing_body_content(s6)
    
    format_bullet_card(s6, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "Binance WebSocket Streaming Pipeline", [
            "Direct Exchange Ingestion: Connects to wss://stream.binance.com:9443/ws/<symbol>@trade.",
            "Multi-Asset Stream Aggregation: Subscribes simultaneously to BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, and ADAUSDT.",
            "Event-Driven Architecture: Asynchronous callback loop processes incoming trade execution payloads instantaneously.",
            "Sub-Millisecond Parsing: Ingests raw exchange price, quantity, and timestamp without blocking."
        ])
        
    format_bullet_card(s6, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Automated REST Watchdog Fallback", [
            "Autonomous Heartbeat Monitor: Periodically verifies active receipt of WebSocket frames.",
            "Seamless Degradation: If socket closes or times out, immediately triggers REST polling to /api/v3/ticker/price.",
            "Exponential Backoff & Jitter: Protects against HTTP 429 rate limits by applying exponential backoff with randomized jitter.",
            "Auto-Reconnection Loop: Continuously attempts WebSocket re-establishment in the background."
        ])
        
    format_bullet_card(s6, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "Strict Schema Validation", [
            "Boundary Enforcement: Unvalidated JSON strings are intercepted before reaching the broker.",
            "Type & Range Enforcement: Symbol must match whitelist; price and volume must be finite positive floats.",
            "Epoch to ISO-8601: Normalizes Unix millisecond timestamps into standardized UTC ISO-8601 strings.",
            "Zero Data Corruption: Malformed or partial payloads are safely routed to error logs without crashing the process."
        ])
        
    format_bullet_card(s6, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Resilient Offline Demonstration Mode", [
            "Deterministic Mock Producer: Included for evaluation environments without live internet access.",
            "Realistic Stochastic Volatility: Uses geometric Brownian motion to simulate natural market movement.",
            "Configurable Anomaly Injection: Allows instructors and testers to trigger simulated 7% flash crashes on demand.",
            "Zero Configuration Friction: Switches between live Binance and offline mock via a single environment flag."
        ])

    # =========================================================================
    # SLIDE 7: Distributed Streaming Backbone (Apache Kafka KRaft)
    # =========================================================================
    print("Formatting Slide 7 (Apache Kafka KRaft)...")
    s7 = prs.slides[6]
    set_slide_title(s7, "Distributed Streaming: Apache Kafka in KRaft Mode")
    clear_existing_body_content(s7)
    
    format_bullet_card(s7, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "Modern KRaft Architecture (No ZooKeeper)", [
            "Raft Consensus Protocol: Replaces legacy Apache ZooKeeper with an integrated event-driven metadata quorum.",
            "Simplified Topology: Eliminates dual-system synchronization overhead, configuration drift, and separate JVM management.",
            "Rapid Metadata Recovery: Broker metadata changes propagate in milliseconds via internal Raft logs.",
            "Production-Grade Consistency: Guarantees deterministic state across restarts and node rebalances."
        ])
        
    format_bullet_card(s7, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Topic Design & Key-Based Partitioning", [
            "Primary Ingestion Topic: 'crypto-prices' provisioned with 3 physical partitions and replication factor of 1.",
            "Symbol-Keyed Routing: Events are published using the uppercase symbol (e.g., 'BTCUSDT') as the record key.",
            "Strict Per-Symbol FIFO Ordering: Murmur2 hashing ensures all ticks for a single currency land in the exact same partition.",
            "Horizontal Scalability: Partitions allow concurrent, conflict-free processing across distributed consumer workers."
        ])
        
    format_bullet_card(s7, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "Decoupled Consumer Groups", [
            "Detector Group ('crypto-detector-group'): Subscribes to evaluate sliding-window statistics and trigger alerts.",
            "Web Gateway Group ('web-dashboard-group'): Operates independently to push real-time updates to UI clients.",
            "Zero Resource Contention: UI traffic spikes do not delay anomaly detection; each group maintains its own offset.",
            "At-Least-Once Delivery: Offset commits occur following successful validation, ensuring zero missed market signals."
        ])
        
    format_bullet_card(s7, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Buffer Durability & Retention", [
            "Backpressure Absorption: Kafka effortlessly absorbs market volume surges during extreme volatility events.",
            "Time-Based Log Retention: Configured for 24-hour log retention, enabling rapid local playback and analytics.",
            "Low-Latency Serialization: Uses lightweight UTF-8 JSON serialization for minimal CPU and memory overhead.",
            "Built-in Mock Fallback: In-memory thread-safe queue activates automatically if Kafka daemon is unreachable."
        ])

    # =========================================================================
    # SLIDE 8: Data Contract & Schema Normalization
    # =========================================================================
    print("Formatting Slide 8 (Data Contract)...")
    s8 = prs.slides[7]
    set_slide_title(s8, "Data Contract & Schema Normalization")
    clear_existing_body_content(s8)
    
    format_bullet_card(s8, Inches(1.0), Inches(1.6), Inches(5.4), Inches(5.3),
        "The PriceEvent Data Contract", [
            "Strict Type Integrity: Enforced through Python @dataclass and Pydantic validation models.",
            "symbol (str): Standardized uppercase trading pair string (e.g., 'BTCUSDT', 'ETHUSDT').",
            "price (float): Cleaned positive numeric value; strictly checks math.isfinite() > 0.0.",
            "timestamp (str): UTC timestamp formatted as ISO-8601 (YYYY-MM-DDTHH:MM:SS.mmmmmmZ).",
            "source (str): Provenance origin tag ('binance_ws', 'binance_rest', or 'mock_producer').",
            "volume_24h (optional float): Trailing 24-hour trading volume when available from exchange.",
            "to_json() / from_json(): Robust serialization methods guaranteeing UTF-8 JSON wire compliance.",
            "Immutability & Purity: Events are treated as immutable facts in the stream."
        ])
        
    format_bullet_card(s8, Inches(6.8), Inches(1.6), Inches(5.5), Inches(5.3),
        "Validation Pipeline & Safeguards", [
            "Pre-Publish Sanitization: Ensures corrupt payloads never enter the Kafka broker or detector logic.",
            "Rejection of Non-Finite Values: Traps and rejects NaN, Infinity, and negative price values immediately.",
            "Timestamp Deserialization: Validates that ISO timestamps parse correctly into datetime objects.",
            "Clock Skew Tolerance: Rejects events with timestamps drifting more than 300 seconds into the future.",
            "Schema Versioning: Forward-compatible structure accommodates additional metadata without breaking consumers.",
            "Defensive Wire Recovery: Consumer handles malformed JSON strings by incrementing error counters and skipping offset.",
            "Deterministic Contract Testing: 100% verified across valid, null, negative, and extreme edge test cases."
        ])

    # =========================================================================
    # SLIDE 9: Sliding-Window Anomaly Detection Engine
    # =========================================================================
    print("Formatting Slide 9 (Sliding-Window Anomaly Detection)...")
    s9 = prs.slides[8]
    set_slide_title(s9, "Sliding-Window Anomaly Detection Engine")
    clear_existing_body_content(s9)
    
    format_bullet_card(s9, Inches(1.0), Inches(1.6), Inches(3.6), Inches(5.3),
        "Sliding-Window Mathematics", [
            "Time-Bounded Deques: In-memory deque per symbol storing (timestamp, price) tuples for 60s, 300s, and 900s.",
            "O(1) Rolling Eviction: On every new tick, expired entries older than (current_time - window_size) are popped from the left.",
            "Rolling Extremes Tracking: Computes rolling window maximum (P_high) and rolling window minimum (P_low) dynamically.",
            "Pure-Math Evaluation: Zero external database dependencies ensures sub-millisecond evaluation latency per tick."
        ])
        
    format_bullet_card(s9, Inches(4.85), Inches(1.6), Inches(3.6), Inches(5.3),
        "Dual-Directional Deviations", [
            "Drop Detection Formula: Delta_drop = (P_high - P_current) / P_high. Triggers if Delta_drop >= Threshold (default 5.0%).",
            "Spike Detection Formula: Delta_spike = (P_current - P_low) / P_low. Triggers if Delta_spike >= Threshold (default 5.0%).",
            "Dynamic Runtime Thresholds: Operators can adjust sensitivity from 1.0% to 20.0% on the fly without restarting services.",
            "Contextual Severity: High severity assigned to rapid drops (>8%), medium severity to moderate swings (5–8%)."
        ])
        
    format_bullet_card(s9, Inches(8.7), Inches(1.6), Inches(3.6), Inches(5.3),
        "Alert Fatigue Mitigation", [
            "Temporal Cooldown Guard: Enforces a minimum time interval (e.g., 300 seconds) between consecutive alerts per symbol & direction.",
            "Prevents Alert Storms: Avoids spamming operators with thousands of identical alerts during prolonged market moves.",
            "Independent Direction Tracking: A cooldown on 'BTCUSDT DROP' does not silence a subsequent 'BTCUSDT SPIKE'.",
            "Automatic Cooldown Expiry: Resets automatically once the market stabilizes past the cooldown period."
        ])

    # =========================================================================
    # SLIDE 10: Multi-Channel Alert Dispatching Tier
    # =========================================================================
    print("Formatting Slide 10 (Alert Dispatching)...")
    s10 = prs.slides[9]
    set_slide_title(s10, "Multi-Channel Alert Dispatching Tier")
    clear_existing_body_content(s10)
    
    format_bullet_card(s10, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "Structured Console & Log Dispatcher", [
            "Instant Operator Visibility: Emits colorized, structured log messages directly to system stdout.",
            "Comprehensive Metrics: Logs symbol, percentage drop/spike, window duration, current price, and threshold value.",
            "Standard Log Levels: Categorized as WARNING or CRITICAL for seamless ingestion into log aggregators.",
            "Timestamped Metadata: Precise microsecond timestamps for incident forensic analysis."
        ])
        
    format_bullet_card(s10, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Persistent File Audit Trail", [
            "JSON-L & Text Audit Logging: Automatically appends each detected anomaly to a persistent local audit log.",
            "UTF-8 Encoding & Thread-Safety: Safe concurrent writes with explicit file flushing to prevent buffered data loss.",
            "Immutable Historical Record: Preserves full alert payload for post-mortem analysis and strategy backtesting.",
            "Zero Performance Impact: Asynchronous append operations avoid blocking the real-time processing loop."
        ])
        
    format_bullet_card(s10, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "Automated SMTP Email Notifications", [
            "Direct Stakeholder Alerting: Transmits alert emails directly to registered traders and risk management officers.",
            "MIME-Formatted Templates: High-contrast layout detailing currency pair, trigger type, and execution guidelines.",
            "Secure TLS Transmission: Supports standard port 587 STARTTLS / port 465 SSL encrypted SMTP relays.",
            "Graceful Failure Recovery: Network timeouts or SMTP authentication errors log warnings without halting pipeline."
        ])
        
    format_bullet_card(s10, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Real-Time Browser Web Push", [
            "WebSocket Gateway Interconnect: Forwards alert payloads immediately to the web server for browser push.",
            "Toast Notifications: Interactive sliding toast banners appear in the top-right corner of the trader dashboard.",
            "Auditory Warning System: Dual-frequency Web Audio chime (880 Hz / 440 Hz) provides instantaneous acoustic notification.",
            "Tab Status Flares: Updates browser tab title with flashing alert indicators to alert operators in background tabs."
        ])

    # =========================================================================
    # SLIDE 11: Real-Time Web Gateway Architecture (FastAPI)
    # =========================================================================
    print("Formatting Slide 11 (FastAPI Web Gateway)...")
    s11 = prs.slides[10]
    set_slide_title(s11, "Real-Time Web Gateway Architecture")
    clear_existing_body_content(s11)
    
    format_bullet_card(s11, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "FastAPI & Uvicorn Async Core", [
            "Modern Python ASGI: Built on Starlette and Uvicorn for asynchronous high-concurrency request handling.",
            "Sub-Millisecond Loop: Async event loop handles thousands of simultaneous client connections with minimal RAM.",
            "REST API Endpoints: Exposes /api/status, /api/health, and /api/tickers for system diagnostics.",
            "Static Asset Pipeline: Serves compiled responsive HTML5, CSS3, and JavaScript assets directly."
        ])
        
    format_bullet_card(s11, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Dual-Channel WebSocket Broadcast", [
            "Full-Duplex Communication: Persistent client connections at ws://localhost:5000/ws.",
            "Connection Manager: Tracks active client connections, handles heartbeats, and cleans up disconnected sockets.",
            "Dual-Channel Multiplexing: Transmits both TYPE_PRICE (ticker updates) and TYPE_ALERT (anomalies) over single socket.",
            "Broadcast Efficiency: Serializes outgoing payloads once and fans out across all registered clients asynchronously."
        ])
        
    format_bullet_card(s11, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "Non-Interfering Kafka Bridge", [
            "Dedicated Consumer Group: Uses 'web-dashboard-group' to consume from 'crypto-prices' independently.",
            "Zero Offset Collisions: Reading market ticks for UI display does not modify or delay the Anomaly Detector's offsets.",
            "Background Task Integration: Consumer runs as a non-blocking asyncio background task inside FastAPI lifespan.",
            "Automatic Graceful Teardown: Closes Kafka consumers and active client sockets gracefully during server shutdown."
        ])
        
    format_bullet_card(s11, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Mock & Standalone Operation Modes", [
            "Self-Sufficient Demonstration: In mock mode, the gateway initializes a built-in event generator automatically.",
            "Zero External Prerequisites: Operates reliably without live Kafka broker or internet connection for presentations.",
            "Instant Launch: Starts within 1.5 seconds via live.bat or demo.bat launchers.",
            "Cross-Platform Compatibility: Fully validated on Windows 10/11 and Linux/macOS environments."
        ])

    # =========================================================================
    # SLIDE 12: Trader-Centric Dark-Mode Web Dashboard
    # =========================================================================
    print("Formatting Slide 12 (Web Dashboard)...")
    s12 = prs.slides[11]
    set_slide_title(s12, "Trader-Centric Dark-Mode Web Dashboard")
    clear_existing_body_content(s12)
    
    format_bullet_card(s12, Inches(1.0), Inches(1.6), Inches(3.6), Inches(5.3),
        "Live Market Ticker Cards", [
            "Asset Grid Display: Clean, responsive dark cards for BTC, ETH, SOL, BNB, and ADA.",
            "Directional Flash Animations: Instantaneous neon green flash on price increase, vibrant red flash on price decrease.",
            "24-Hour Metrics: Displays 24h high, low, percentage change, and trading volume badges.",
            "Connection Status Indicator: Real-time pulsating green/red badge showing live WebSocket connectivity."
        ])
        
    format_bullet_card(s12, Inches(4.85), Inches(1.6), Inches(3.6), Inches(5.3),
        "Interactive Chart.js Analytics", [
            "High-Performance Canvas: Smooth 60 FPS rendering using Chart.js with dark-mode styling.",
            "Dual-Window Overlay: Displays live price trend alongside rolling High and Low envelope bounds.",
            "Symbol Selector Tabs: Instantly switch visual focus between BTC, ETH, SOL, BNB, and ADA.",
            "Responsive Resizing: Automatically adapts layout across desktop monitors, laptops, and tablets."
        ])
        
    format_bullet_card(s12, Inches(8.7), Inches(1.6), Inches(3.6), Inches(5.3),
        "Interactive Operator Controls", [
            "Dynamic Threshold Slider: Adjust anomaly sensitivity between 1% and 15% with immediate client feedback.",
            "Window Duration Selector: Toggle rolling window periods (1 min, 5 min, 15 min) directly from the interface.",
            "Synthesized Web Audio: Hardware-accelerated audio chimes alert traders even when working in other desktop windows.",
            "Active Alert Feed: Real-time scrolling feed recording all recent anomaly events with exact timestamps."
        ])

    # =========================================================================
    # SLIDE 13: System Hardening & Fault Tolerance
    # =========================================================================
    print("Formatting Slide 13 (System Hardening)...")
    s13 = prs.slides[12]
    set_slide_title(s13, "System Hardening & Fault Tolerance")
    clear_existing_body_content(s13)
    
    format_bullet_card(s13, Inches(1.0), Inches(1.6), Inches(5.4), Inches(2.55),
        "Network Disruption & Reconnection", [
            "Automatic WebSocket Reconnect: Implements exponential backoff with jitter on dropped sockets.",
            "Zero Data Loss Fallback: Automatically shifts to REST polling watchdog within 2.0 seconds of socket loss.",
            "HTTP 429 Rate-Limit Protection: Intelligent throttling respects exchange rate limits during market spikes.",
            "DNS & Socket Error Trapping: Captures and handles network timeouts without raising unhandled exceptions."
        ])
        
    format_bullet_card(s13, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.55),
        "Broker Outage & Buffer Resilience", [
            "Seamless In-Memory Broker: If Kafka is unavailable, the pipeline falls back to a thread-safe Queue buffer.",
            "Reconnection Watchdog: Continuously probes Kafka broker in the background and resynchronizes state upon restore.",
            "Producer Idempotence: Configured to prevent duplicate message publishing during transient broker failovers.",
            "Offset Commit Safety: Uses manual offset commits after analytical processing to prevent dropped events."
        ])
        
    format_bullet_card(s13, Inches(1.0), Inches(4.35), Inches(5.4), Inches(2.55),
        "Malformed Message Isolation", [
            "Poison Pill Defense: Corrupted JSON packets or unparseable schemas are safely discarded to an error log.",
            "Process Non-Interruption: A single corrupted tick cannot stall the pipeline or crash the consumer loop.",
            "Strict Boundary Sanitization: Checks for nulls, non-numeric types, and negative prices before any math operation.",
            "Finite Math Safeguards: Guards all division operations against zero-division errors during market anomalies."
        ])
        
    format_bullet_card(s13, Inches(6.8), Inches(4.35), Inches(5.5), Inches(2.55),
        "Graceful Shutdown & Windows Compatibility", [
            "Multi-Signal Handling: Cleanly intercepts SIGINT (Ctrl+C), SIGTERM, and Windows SIGBREAK.",
            "Safe Resource Cleanup: Closes WebSocket sessions, flushes Kafka producers, and saves audit logs cleanly.",
            "Robust Launcher Scripts: Comprehensive .bat and .sh scripts with directory anchoring and environment detection.",
            "Self-Contained Dependency Isolation: Operates cleanly inside isolated Python virtual environments."
        ])

    # =========================================================================
    # SLIDE 14: Quantitative Evaluation & Test Verification
    # =========================================================================
    print("Formatting Slide 14 (Evaluation & Verification)...")
    s14 = prs.slides[13]
    set_slide_title(s14, "Quantitative Evaluation & Test Verification")
    clear_existing_body_content(s14)
    
    format_bullet_card(s14, Inches(1.0), Inches(1.6), Inches(3.6), Inches(5.3),
        "Automated Test Coverage", [
            "113 Automated Tests: 100% passing test suite executed via pytest across the entire pipeline.",
            "Producer Test Suite (23 tests): Validates WebSocket callbacks, REST fallback, mock generation, and backoff.",
            "Detector Test Suite (38 tests): Verifies rolling window math, extreme tracking, 5% drop/spike logic, and cooldowns.",
            "Contract Test Suite (18 tests): Confirms PriceEvent schema compliance, serialization, and edge cases.",
            "Web & Integration Suite (34 tests): Verifies FastAPI endpoints, WebSocket broadcasting, and client lifecycle."
        ])
        
    format_bullet_card(s14, Inches(4.85), Inches(1.6), Inches(3.6), Inches(5.3),
        "Performance Benchmarks", [
            "End-to-End Latency: < 35 ms from raw Binance trade execution to live browser DOM render.",
            "Detector Evaluation Time: < 0.42 ms per incoming price event using in-memory deque operations.",
            "Broker Throughput: Handles > 8,500 messages/second on standard quad-core developer hardware.",
            "Memory Efficiency: Python runtime consumes < 65 MB RAM even under continuous multi-symbol load.",
            "Zero Memory Leakage: Rolling deque eviction guarantees stable flat-line memory utilization over 24+ hours."
        ])
        
    format_bullet_card(s14, Inches(8.7), Inches(1.6), Inches(3.6), Inches(5.3),
        "Comparative Analysis", [
            "Latency: REST Polling = 5,000–10,000 ms | Our Pipeline = 15–35 ms (>99% latency reduction).",
            "Rate Limits: REST Polling = Frequent HTTP 429 bans | Our Pipeline = Zero rate-limit consumption over WebSockets.",
            "Data Freshness: REST Polling = Stale snapshot intervals | Our Pipeline = True microsecond tick-by-tick stream.",
            "CPU Utilization: Polling = Periodic spikes | Our Pipeline = Smooth event-driven baseline consumption."
        ])

    # =========================================================================
    # SLIDE 15: Conclusion & Future Scope (replaces template slide 6)
    # =========================================================================
    print("Formatting Slide 15 (Conclusion & Future Scope)...")
    s15 = prs.slides[14]
    set_slide_title(s15, "Conclusion & Future Roadmap")
    clear_existing_body_content(s15)
    
    format_bullet_card(s15, Inches(1.0), Inches(1.6), Inches(5.4), Inches(5.3),
        "Key Project Outcomes & Achievements", [
            "High-Throughput Reactive Architecture: Successfully developed, tested, and validated an end-to-end streaming data pipeline.",
            "Near-Instant Volatility Detection: Achieved sub-second anomaly detection with rolling sliding-window math, flagging critical market moves within milliseconds.",
            "Enterprise-Grade Streaming Backbone: Implemented Apache Kafka in KRaft mode, eliminating legacy ZooKeeper complexity while maintaining strict FIFO ordering.",
            "Resilient Dual-Tier Ingestion: Engineered a robust ingestion client marrying Binance WebSockets with an automated REST watchdog fallback.",
            "Production-Grade Software Engineering: Delivered 100% test pass rate across 113 automated unit and contract test cases.",
            "Intuitive Trader Experience: Built a modern dark-mode dashboard featuring live visual flashes, dynamic threshold tuning, and audio chimes."
        ])
        
    format_bullet_card(s15, Inches(6.8), Inches(1.6), Inches(5.5), Inches(5.3),
        "Future Roadmap & Enhancements", [
            "Machine Learning Anomaly Modeling: Integrate streaming ML models (e.g., Isolation Forests, LSTM Autoencoders) for predictive anomaly forecasting.",
            "Multi-Exchange Arbitrage Engine: Ingest concurrent feeds from Coinbase, Kraken, and OKX to detect cross-exchange price arbitrage in real time.",
            "Order Book Depth & Order Flow Analytics: Ingest Level-2 order book snapshots to analyze bid-ask spreads, order book imbalance, and whale walls.",
            "Algorithmic Execution Integration: Connect automated webhook trading execution triggers to decentralized or centralized exchange APIs.",
            "Cloud-Native Kubernetes Deployment: Package components into containerized microservices managed via Helm charts on AWS EKS or GCP GKE.",
            "Distributed Time-Series Persistence: Connect TimescaleDB or ClickHouse sink connectors for long-term historical query analytics."
        ])

    # =========================================================================
    # SLIDE 16: References (replaces template slide 7)
    # =========================================================================
    print("Formatting Slide 16 (References)...")
    s16 = prs.slides[15]
    set_slide_title(s16, "References & Academic Literature")
    clear_existing_body_content(s16)
    
    format_bullet_card(s16, Inches(1.0), Inches(1.6), Inches(5.4), Inches(5.3),
        "Academic Literature & Foundations", [
            "Kreps, J., Narkhede, N., & Rao, J. (2011). 'Kafka: A distributed messaging system for log processing.' ACM SIGMOD Workshop on Networking Meets Databases (NetDB).",
            "Kleppmann, M. (2017). 'Designing Data-Intensive Applications: The Big Ideas Behind Reliable, Scalable, and Maintainable Systems.' O'Reilly Media.",
            "Chandola, V., Banerjee, A., & Kumar, V. (2009). 'Anomaly detection: A survey.' ACM Computing Surveys (CSUR), 41(3), 1-58.",
            "Akidau, T., Chernyak, S., & Lax, R. (2018). 'Streaming Systems: The What, Where, When, and How of Large-Scale Data Processing.' O'Reilly Media.",
            "Gama, J. (2010). 'Knowledge Discovery from Data Streams.' Chapman & Hall/CRC Data Mining and Knowledge Discovery Series."
        ])
        
    format_bullet_card(s16, Inches(6.8), Inches(1.6), Inches(5.5), Inches(5.3),
        "Technical Documentation & Standards", [
            "Apache Kafka Documentation (2024). 'KIP-500: Replace ZooKeeper with a Self-Managed Metadata Quorum (KRaft).' The Apache Software Foundation. https://kafka.apache.org",
            "Binance API Documentation (2024). 'Binance Spot WebSocket Streams & REST API v3 Documentation.' Binance Exchange Developer Portal. https://binance-docs.github.io/apidocs/spot/en/",
            "FastAPI Framework Documentation (2024). 'FastAPI: High performance, easy to learn, fast to code, ready for production.' Tiangolo. https://fastapi.tiangolo.com",
            "Chart.js Documentation (2024). 'Simple yet flexible JavaScript charting for designers & developers.' Version 4.x. https://www.chartjs.org",
            "IETF RFC 6455 (2011). 'The WebSocket Protocol.' Internet Engineering Task Force."
        ])

    # =========================================================================
    # SLIDE 17: Thank You (replaces template slide 8)
    # =========================================================================
    print("Formatting Slide 17 (Thank You)...")
    s17 = prs.slides[16]
    # Slide 8 already has the thank you graphic image3.jpg and textboxes.
    # Let's inspect shapes and ensure student/guide contact details are present and clean.
    for shape in s17.shapes:
        if shape.has_text_frame:
            tf = shape.text_frame
            text = tf.text
            if "THANK YOU" in text.upper():
                # Format main Thank You title
                p = tf.paragraphs[0]
                p.font.name = "Calibri"
                p.font.size = Pt(44)
                p.font.bold = True
                p.font.color.rgb = COLOR_NAVY
            elif "SUBMITTED BY" in text.upper() or "NAME" in text.upper() or len(text.strip()) > 0:
                # Update bottom metadata if present
                pass
                
    # Add a clean contact info box on the right side of the Thank You slide (aligning with TextBox 1)
    contact_box = s17.shapes.add_textbox(Inches(6.67), Inches(3.0), Inches(5.8), Inches(2.5))
    ctf = contact_box.text_frame
    ctf.word_wrap = True
    
    cp1 = ctf.paragraphs[0]
    cp1.text = "QUESTIONS & DISCUSSION"
    cp1.font.name = "Calibri"
    cp1.font.size = Pt(16)
    cp1.font.bold = True
    cp1.font.color.rgb = COLOR_GOLD
    cp1.alignment = PP_ALIGN.LEFT
    cp1.space_after = Pt(10)
    
    cp2 = ctf.add_paragraph()
    cp2.text = "Presenter:"
    cp2.font.name = "Calibri"
    cp2.font.size = Pt(12)
    cp2.font.bold = True
    cp2.font.color.rgb = COLOR_NAVY
    
    cp3 = ctf.add_paragraph()
    cp3.text = "Shacchi Tripathi (B.Tech CSE)\nDepartment of Computer Science & Engineering"
    cp3.font.name = "Calibri"
    cp3.font.size = Pt(12)
    cp3.font.color.rgb = COLOR_DARK
    cp3.space_after = Pt(10)
    
    cp4 = ctf.add_paragraph()
    cp4.text = "Faculty Guide:"
    cp4.font.name = "Calibri"
    cp4.font.size = Pt(12)
    cp4.font.bold = True
    cp4.font.color.rgb = COLOR_NAVY
    
    cp5 = ctf.add_paragraph()
    cp5.text = "Prof. Prakhar Mishra\nAssistant Professor, Department of CSE\nGD Goenka University, Gurgaon"
    cp5.font.name = "Calibri"
    cp5.font.size = Pt(12)
    cp5.font.color.rgb = COLOR_DARK

    print(f"Saving final presentation to {OUTPUT_PATH}...")
    prs.save(OUTPUT_PATH)
    print("Presentation successfully generated!")

if __name__ == "__main__":
    build_presentation()
