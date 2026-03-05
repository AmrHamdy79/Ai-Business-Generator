import streamlit as st
import requests
import json
import base64
from datetime import datetime
import re

st.set_page_config(
    page_title="AI Business Model Generator",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

for key, default in {
    'api_url': "",
    'api_connected': False,
    'documents_processed': False,
    'canvas_data': None,
    'plan_data': None,
    'recommendations_data': None,
    'steps_data': None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.main-header {
    font-size: 2.6rem; font-weight: 700;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    text-align: center; padding: 1rem 0 0.3rem; margin: 0;
}
.sub-header { font-size: 1.05rem; color: #888; text-align: center; margin-bottom: 1.8rem; }

.section-title {
    font-size: 1.3rem; font-weight: 700;
    color: #ffffff !important;
    margin: 0.3rem 0 1rem;
}

.stButton > button {
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    color: white !important; border: none;
    padding: 0.55rem 1.8rem; font-size: 1rem;
    font-weight: 600; border-radius: 10px;
    transition: all 0.25s; width: 100%;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(102,126,234,0.45);
}

.canvas-table {
    width: 100%; border-collapse: collapse;
    font-size: 0.93rem; background: #ffffff;
}
.canvas-table th {
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    color: white; padding: 11px 16px; text-align: left;
    font-weight: 600; font-size: 0.88rem;
}
.canvas-table td {
    padding: 11px 16px; vertical-align: top;
    border-bottom: 1px solid #eef0f5;
    background: #ffffff; color: #333; line-height: 1.6;
}
.canvas-table tr:last-child td { border-bottom: none; }
.canvas-label { font-weight: 700; color: #667eea; white-space: nowrap; font-size: 0.88rem; }

.c-card {
    background: #ffffff;
    border: 1px solid #e0e4f0;
    border-left: 5px solid #667eea;
    border-radius: 0 12px 12px 0;
    padding: 1.2rem 1.6rem;
    margin: 0.8rem 0;
    box-shadow: 0 2px 8px rgba(102,126,234,0.07);
}
.c-card-title { font-size: 1rem; font-weight: 700; color: #222; margin: 0 0 0.7rem; }
.c-meta { display: flex; align-items: flex-start; gap: 8px; margin: 0.35rem 0; font-size: 0.92rem; color: #555; }
.c-meta-label { font-weight: 700; color: #667eea; min-width: 62px; flex-shrink: 0; }
.p-high   { color: #e53e3e; font-weight: 700; }
.p-medium { color: #d97706; font-weight: 700; }
.p-low    { color: #38a169; font-weight: 700; }
.c-body-line { font-size: 0.92rem; color: #555; line-height: 1.65; margin: 0.25rem 0; }
.step-badge {
    display: inline-block;
    background: linear-gradient(90deg, #667eea, #764ba2);
    color: white; border-radius: 20px;
    padding: 2px 14px; font-size: 0.78rem;
    font-weight: 700; margin-bottom: 8px;
}

#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


def clean_llm_output(text: str) -> str:
    if not text:
        return ""
    text = text.strip()
    noise = [
        r"^based on (the |your )?(document|pdf|text|content|file|uploaded)",
        r"^according to (the |your )?(document|pdf|text|content|file)",
        r"^from (the |your )?(document|pdf|text|content|file)",
        r"^the (document|pdf|text|file) (state|mention|show|contain|describe|say)",
        r"^i (have |will |am going to |can )?(read|analyze|process|look|review|examine)",
        r"^(reading|analyzing|processing|examining|reviewing)",
        r"^extracted text[:\-]",
        r"^(context|source|reference)[:\-]",
        r"^(let me|i will|i'll) (now |)(generate|create|provide|give|produce|write)",
        r"^(here is|here's|below is|below you'll find)",
    ]
    lines_out, skip = [], False
    for line in text.split("\n"):
        s = line.strip()
        if re.match(r'^[-=]{5,}$', s):
            continue
        if any(re.match(p, s.lower()) for p in noise):
            skip = True
            continue
        if skip and s:
            skip = False
        if not skip:
            lines_out.append(line)
    result = "\n".join(lines_out).strip()
    return result if result else text.strip()


def strip_md(text: str) -> str:
    text = re.sub(r'^#+\s*', '', text.strip())
    text = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', text)
    return text.strip()


def safe_generate(url, endpoint):
    try:
        resp = requests.post(f"{url}/generate/{endpoint}", json={}, timeout=300)
        if not resp.text or not resp.text.strip():
            return False, "Empty response — restart the Kaggle notebook and try again."
        try:
            data = resp.json()
        except Exception:
            return False, f"Invalid server response: {resp.text[:200]}"
        return True, data
    except requests.exceptions.Timeout:
        return False, "Timed out. Restart the Kaggle notebook and try again."
    except requests.exceptions.ConnectionError:
        return False, "Cannot reach server. Check your ngrok URL."
    except Exception as e:
        return False, str(e)


# ── CANVAS ──
CANVAS_SECTIONS = [
    ("🎯", "Customer Segments",      ["customer segment", "target customer", "target market"]),
    ("💎", "Value Propositions",     ["value proposition", "value prop", "unique value"]),
    ("📡", "Channels",               ["channel", "distribution channel", "delivery channel"]),
    ("🤝", "Customer Relationships", ["customer relationship", "relationship with customer"]),
    ("💰", "Revenue Streams",        ["revenue stream", "revenue source", "income stream", "monetization"]),
    ("🔑", "Key Resources",          ["key resource", "critical resource", "core resource"]),
    ("⚙️", "Key Activities",         ["key activit", "core activit", "main activit"]),
    ("🤲", "Key Partnerships",       ["key partner", "strategic partner", "alliance", "supplier"]),
    ("💸", "Cost Structure",         ["cost structure", "main cost", "fixed cost", "variable cost", "expense"]),
]

def parse_canvas(raw):
    results, seen = [], set()
    current_title = current_emoji = ""
    current_lines = []

    def flush():
        nonlocal current_title, current_emoji, current_lines
        if current_title and current_title not in seen:
            body = "\n".join(current_lines).strip()
            body = re.sub(r'^\*{1,3}|^#{1,3}\s*', '', body, flags=re.MULTILINE).strip()
            results.append((current_emoji, current_title, body))
            seen.add(current_title)

    for line in raw.split("\n"):
        s = line.strip()
        low = s.lower()
        clean = re.sub(r'^#+\s*', '', s)
        clean = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', clean)
        matched = False
        for emoji, title, keywords in CANVAS_SECTIONS:
            if any(kw in low for kw in keywords) and len(s) < 90:
                flush()
                current_title, current_emoji, current_lines = title, emoji, []
                matched = True
                break
        if not matched and current_title and clean:
            current_lines.append(clean)
    flush()
    return results


def render_canvas_table(raw):
    sections = parse_canvas(raw)
    if not sections:
        st.markdown(
            f'<div style="background:#fff;padding:1rem;border-radius:10px;color:#555">'
            f'{clean_llm_output(raw)}</div>',
            unsafe_allow_html=True)
        return

    rows_html = ""
    for emoji, title, body in sections:
        items = [l.strip().lstrip("-•*►▸").strip() for l in body.split("\n") if l.strip()]
        
        # ✅ FIX: Check if Key Partnerships is empty or just "—"
        if title == "Key Partnerships" and (not items or all(i.strip() in ["—", "-", ""] for i in items)):
            cell = "<span style='color:#999;font-style:italic'>The document does not contain information about key partnerships</span>"
        elif len(items) > 1:
            cell = ("<ul style='margin:4px 0 0 1rem;padding:0'>" +
                    "".join(f"<li style='margin:3px 0;color:#333'>{i}</li>" for i in items if i) +
                    "</ul>")
        else:
            cell = f"<span style='color:#333'>{items[0]}</span>" if items else "—"
        rows_html += f"<tr><td class='canvas-label'>{emoji}&nbsp;{title}</td><td>{cell}</td></tr>"

    st.markdown(
        f"<div style='background:#fff;border-radius:12px;overflow:hidden;"
        f"box-shadow:0 2px 12px rgba(0,0,0,0.06);margin:0.5rem 0'>"
        f"<table class='canvas-table'>"
        f"<thead><tr><th style='width:20%'>Section</th><th>Details</th></tr></thead>"
        f"<tbody>{rows_html}</tbody></table></div>",
        unsafe_allow_html=True)


# ── RECOMMENDATIONS ──
def render_recommendations(raw):
    text = clean_llm_output(raw)
    if not text:
        st.info("No content available.")
        return

    blocks = re.split(r'\n(?=\d+[\.\)]\s|Recommendation\s+\d+)', text, flags=re.IGNORECASE)
    if len(blocks) <= 1:
        blocks = [text]

    all_html = ""
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue

        title = strip_md(lines[0]).rstrip(":")
        rows_html = ""
        for bl in lines[1:]:
            bl = strip_md(bl)
            if not bl:
                continue
            kv = re.match(r'^(Priority|Why|Action|Category|Rationale|Steps?)[:\-]\s*(.+)', bl, re.IGNORECASE)
            if kv:
                label = kv.group(1).capitalize()
                value = kv.group(2).strip()
                if label.lower() == "priority":
                    pv = value.lower()
                    css = "p-high" if "high" in pv else "p-medium" if "medium" in pv else "p-low" if "low" in pv else ""
                    val_html = f"<span class='{css}'>{value}</span>"
                else:
                    val_html = f"<span>{value}</span>"
                rows_html += f"<div class='c-meta'><span class='c-meta-label'>{label}:</span>{val_html}</div>"
            else:
                clean_bl = bl.lstrip("-•*►▸").strip()
                if clean_bl:
                    rows_html += f"<p class='c-body-line'>{clean_bl}</p>"

        all_html += f"<div class='c-card'><div class='c-card-title'>{title}</div>{rows_html}</div>"

    st.markdown(all_html, unsafe_allow_html=True)


# ── ACTION STEPS ──
def render_steps(raw):
    text = clean_llm_output(raw)
    if not text:
        st.info("No content available.")
        return

    blocks = re.split(r'\n(?=\d+[\.\)]\s|Step\s+\d+)', text, flags=re.IGNORECASE)
    if len(blocks) <= 1:
        blocks = [text]

    all_html = ""
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue

        first = strip_md(lines[0])
        num_match = re.match(r'^(\d+)[\.\)]\s*(.*)', first)
        step_match = re.match(r'^Step\s+(\d+)[:\-]?\s*(.*)', first, re.IGNORECASE)

        if num_match:
            num   = num_match.group(1)
            title = num_match.group(2).strip().rstrip(":")
        elif step_match:
            num   = step_match.group(1)
            title = step_match.group(2).strip().rstrip(":")
        else:
            num   = ""
            title = first.rstrip(":")

        # ✅ FIX: Skip rendering blocks that are just "---" or similar separator lines
        if not title or title in ["---", "—", "-", "–"]:
            continue

        rows_html = ""
        for bl in lines[1:]:
            bl = strip_md(bl)
            if not bl:
                continue
            kv = re.match(r'^(When|What|Goal|Timeline|Resource|Description|Metric|Success)[:\-]\s*(.+)', bl, re.IGNORECASE)
            if kv:
                label = kv.group(1).capitalize()
                value = kv.group(2).strip()
                rows_html += f"<div class='c-meta'><span class='c-meta-label'>{label}:</span><span>{value}</span></div>"
            else:
                clean_bl = bl.lstrip("-•*►▸").strip()
                if clean_bl:
                    rows_html += f"<p class='c-body-line'>{clean_bl}</p>"

        badge = f"<div class='step-badge'>Step {num}</div>" if num else ""
        all_html += f"<div class='c-card'>{badge}<div class='c-card-title'>{title}</div>{rows_html}</div>"

    st.markdown(all_html, unsafe_allow_html=True)


# ── BUSINESS PLAN ──
def render_plan(raw):
    text = clean_llm_output(raw)
    if not text:
        st.info("No content available.")
        return

    blocks = re.split(r'\n(?=##\s|###\s)', text)
    if len(blocks) <= 1:
        blocks = re.split(r'\n(?=[A-Z][A-Z\s]{3,}:?\n)', text)
    if len(blocks) <= 1:
        blocks = [text]

    all_html = ""
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = [l for l in block.split("\n") if l.strip()]
        if not lines:
            continue

        title    = strip_md(lines[0]).rstrip(":")
        body_lines = lines[1:]
        body_html  = ""
        ul_open    = False

        for bl in body_lines:
            bl_clean = strip_md(bl)
            if not bl_clean:
                continue
            if bl.strip().startswith(("-", "•", "*", "►", "▸")):
                item = bl_clean.lstrip("-•*►▸").strip()
                if not ul_open:
                    body_html += "<ul style='margin:6px 0 0 1rem;padding:0'>"
                    ul_open = True
                body_html += f"<li style='margin:4px 0;color:#555;font-size:0.92rem;line-height:1.6'>{item}</li>"
            else:
                if ul_open:
                    body_html += "</ul>"
                    ul_open = False
                body_html += f"<p style='margin:4px 0;color:#555;font-size:0.92rem;line-height:1.6'>{bl_clean}</p>"
        if ul_open:
            body_html += "</ul>"

        if not title and not body_html:
            continue

        # ✅ FIX: Check if this is the Team section and if it has placeholder content
        is_team_section = "team" in title.lower()
        has_placeholder = any(placeholder in body_html.lower() for placeholder in [
            "[position]", "[person]", "role:", "name:"
        ])
        
        if is_team_section and has_placeholder:
            body_html = "<p style='margin:4px 0;color:#999;font-style:italic;font-size:0.92rem;line-height:1.6'>The document does not contain information about team members</p>"

        title_html = f"<div class='c-card-title'>{title}</div>" if title else ""
        all_html  += f"<div class='c-card'>{title_html}{body_html}</div>"

    st.markdown(all_html, unsafe_allow_html=True)


# ── API helpers ──
def test_api_connection(url):
    try:
        if 'NgrokTunnel' in url:
            m = re.search(r'https://[^\s"]+', url)
            url = m.group(0) if m else url
        r = requests.get(f"{url}/health", timeout=10)
        if r.status_code == 200:
            d = r.json()
            return d.get('status') == 'healthy', d
        return False, None
    except Exception as e:
        return False, None


def upload_to_api(url, files_data):
    try:
        r = requests.post(f"{url}/upload", json={"files": files_data}, timeout=60)
        if r.status_code == 200:
            return True, r.json()
        return False, r.text
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown('<h1 class="main-header">🚀 AI Business Model Generator</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Transform your business idea into a comprehensive strategy with AI</p>',
                unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### ⚙️ Kaggle API Connection")

    api_url_input = st.text_input(
        "Ngrok URL (from Kaggle notebook):",
        value=st.session_state.api_url,
        placeholder="https://xxxx-xxxx-xxxx.ngrok-free.dev"
    )

    if st.button("🔗 Connect to API", use_container_width=True):
        if not api_url_input:
            st.error("Please enter your ngrok URL!")
        else:
            with st.spinner("Testing connection…"):
                ok, data = test_api_connection(api_url_input)
                if ok:
                    st.session_state.api_url = api_url_input
                    st.session_state.api_connected = True
                    st.success("✅ Connected successfully!")
                    st.json(data)
                else:
                    st.error("❌ Connection failed. Check your URL and make sure the Kaggle notebook is running.")

    st.markdown("---")
    st.markdown("### 📋 Navigation")
    st.markdown("Select a section:")

    page = st.radio(
        "Navigation",
        [
            "📤 Upload Documents",
            "📊 Business Model Canvas",
            "📈 Business Plan",
            "💡 Recommendations",
            "🎯 Action Steps",
            "📥 Export"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("### 🎯 Progress")

    def render_progress_item(label, completed):
        icon = "✅" if completed else "⏳"
        color = "#2ecc71" if completed else "#95a5a6"
        st.markdown(
            f'<div style="background:{color}22;padding:0.6rem 1rem;border-radius:8px;'
            f'margin:0.3rem 0;border-left:4px solid {color}">'
            f'<span style="font-size:1.1rem">{icon}</span>&nbsp;&nbsp;'
            f'<span style="font-weight:600;color:{color}">{label}</span></div>',
            unsafe_allow_html=True
        )

    render_progress_item("API Connected", st.session_state.api_connected)
    render_progress_item("Documents Processed", st.session_state.documents_processed)
    render_progress_item("Canvas Generated", st.session_state.canvas_data is not None)
    render_progress_item("Plan Generated", st.session_state.plan_data is not None)


# ══════════════════════════════════════════════════════════════════
# MAIN CONTENT
# ══════════════════════════════════════════════════════════════════


# ════ UPLOAD ════
if page == "📤 Upload Documents":
    st.markdown('<p class="section-title">📤 Upload Your Business Documents</p>', unsafe_allow_html=True)
    if not st.session_state.api_connected:
        st.warning("⚠️ Please connect to the Kaggle API first (see sidebar)!")
    else:
        st.info("💡 Upload PDFs, Excel files, or text documents about your business idea, "
                "market research, or financial projections.")

        uploaded = st.file_uploader(
            "Choose files", type=['pdf', 'xlsx', 'xls', 'txt', 'docx'],
            accept_multiple_files=True
        )

        if uploaded:
            st.success(f"✅ {len(uploaded)} file(s) selected")
            for f in uploaded:
                st.markdown(f"- **{f.name}** ({f.size / 1024:.1f} KB)")

            if st.button("🚀 Process Documents", use_container_width=True):
                with st.spinner("📄 Processing documents…"):
                    files_data = []
                    for f in uploaded:
                        files_data.append({
                            "name": f.name,
                            "content": base64.b64encode(f.read()).decode('utf-8')
                        })

                    ok, result = upload_to_api(st.session_state.api_url, files_data)
                    if ok:
                        st.session_state.documents_processed = True
                        st.success(f"✅ {result.get('message', 'Processing complete!')}")
                        st.balloons()
                    else:
                        st.error(f"❌ Upload failed: {result}")


# ════ CANVAS ════
elif page == "📊 Business Model Canvas":
    st.markdown('<p class="section-title">📊 Business Model Canvas</p>', unsafe_allow_html=True)
    if not st.session_state.documents_processed:
        st.warning("⚠️ Please upload documents first!")
    else:
        if not st.session_state.canvas_data:
            st.info("Click the button to generate your Business Model Canvas.")
            if st.button("🎨 Generate Business Model Canvas"):
                with st.spinner("🤖 Generating canvas…"):
                    ok, data = safe_generate(st.session_state.api_url, "canvas")
                    if ok:
                        if data.get('success'):
                            st.session_state.canvas_data = clean_llm_output(data.get('canvas', ''))
                            st.rerun()
                        else:
                            st.error(f"❌ {data.get('error', 'Unknown error')}")
                    else:
                        st.error(f"❌ {data}")

        if st.session_state.canvas_data:
            render_canvas_table(st.session_state.canvas_data)
            st.markdown("---")
            a, b, c = st.columns(3)
            with a:
                st.download_button("📄 Download TXT", data=st.session_state.canvas_data,
                    file_name=f"canvas_{datetime.now().strftime('%Y%m%d')}.txt",
                    mime="text/plain", use_container_width=True)
            with b:
                st.download_button("📋 Download JSON",
                    data=json.dumps({"canvas": st.session_state.canvas_data}, indent=2),
                    file_name=f"canvas_{datetime.now().strftime('%Y%m%d')}.json",
                    mime="application/json", use_container_width=True)
            with c:
                if st.button("🔄 Regenerate", use_container_width=True):
                    st.session_state.canvas_data = None
                    st.rerun()


# ════ PLAN ════
elif page == "📈 Business Plan":
    st.markdown('<p class="section-title">📈 Comprehensive Business Plan</p>', unsafe_allow_html=True)
    if not st.session_state.documents_processed:
        st.warning("⚠️ Please upload documents first!")
    else:
        if not st.session_state.plan_data:
            st.info("Click the button to generate your Business Plan.")
            if st.button("📝 Generate Business Plan"):
                with st.spinner("🤖 Generating plan…"):
                    ok, data = safe_generate(st.session_state.api_url, "plan")
                    if ok:
                        if data.get('success'):
                            st.session_state.plan_data = clean_llm_output(data.get('plan', ''))
                            st.rerun()
                        else:
                            st.error(f"❌ {data.get('error', 'Unknown error')}")
                    else:
                        st.error(f"❌ {data}")

        if st.session_state.plan_data:
            render_plan(st.session_state.plan_data)
            st.markdown("---")
            a, b = st.columns(2)
            with a:
                st.download_button("📄 Download TXT", data=st.session_state.plan_data,
                    file_name=f"plan_{datetime.now().strftime('%Y%m%d')}.txt",
                    mime="text/plain", use_container_width=True)
            with b:
                if st.button("🔄 Regenerate", use_container_width=True):
                    st.session_state.plan_data = None
                    st.rerun()


# ════ RECOMMENDATIONS ════
elif page == "💡 Recommendations":
    st.markdown('<p class="section-title">💡 Strategic Recommendations</p>', unsafe_allow_html=True)
    if not st.session_state.documents_processed:
        st.warning("⚠️ Please upload documents first!")
    else:
        if not st.session_state.recommendations_data:
            st.info("Click the button to generate AI-powered recommendations.")
            if st.button("🧠 Generate Recommendations"):
                with st.spinner("🤖 Generating recommendations…"):
                    ok, data = safe_generate(st.session_state.api_url, "recommendations")
                    if ok:
                        if data.get('success'):
                            st.session_state.recommendations_data = clean_llm_output(
                                data.get('recommendations', ''))
                            st.rerun()
                        else:
                            st.error(f"❌ {data.get('error', 'Unknown error')}")
                    else:
                        st.error(f"❌ {data}")

        if st.session_state.recommendations_data:
            render_recommendations(st.session_state.recommendations_data)
            st.markdown("---")
            a, b = st.columns(2)
            with a:
                st.download_button("📥 Download TXT", data=st.session_state.recommendations_data,
                    file_name=f"recommendations_{datetime.now().strftime('%Y%m%d')}.txt",
                    mime="text/plain", use_container_width=True)
            with b:
                if st.button("🔄 Regenerate", use_container_width=True):
                    st.session_state.recommendations_data = None
                    st.rerun()


# ════ STEPS ════
elif page == "🎯 Action Steps":
    st.markdown('<p class="section-title">🎯 Step-by-Step Action Plan</p>', unsafe_allow_html=True)
    if not st.session_state.documents_processed:
        st.warning("⚠️ Please upload documents first!")
    else:
        if not st.session_state.steps_data:
            st.info("Click the button to generate your action roadmap.")
            if st.button("📋 Generate Action Plan"):
                with st.spinner("🤖 Building action plan…"):
                    ok, data = safe_generate(st.session_state.api_url, "steps")
                    if ok:
                        if data.get('success'):
                            st.session_state.steps_data = clean_llm_output(data.get('steps', ''))
                            st.rerun()
                        else:
                            st.error(f"❌ {data.get('error', 'Unknown error')}")
                    else:
                        st.error(f"❌ {data}")

        if st.session_state.steps_data:
            render_steps(st.session_state.steps_data)
            st.markdown("---")
            a, b = st.columns(2)
            with a:
                st.download_button("📥 Download TXT", data=st.session_state.steps_data,
                    file_name=f"action_plan_{datetime.now().strftime('%Y%m%d')}.txt",
                    mime="text/plain", use_container_width=True)
            with b:
                if st.button("🔄 Regenerate", use_container_width=True):
                    st.session_state.steps_data = None
                    st.rerun()


# ════ EXPORT ════
elif page == "📥 Export":
    st.markdown('<p class="section-title">📥 Export All Content</p>', unsafe_allow_html=True)
    if not st.session_state.documents_processed:
        st.warning("⚠️ No content to export yet.")
    else:
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ed = {
            "generated_at":    now,
            "canvas":          st.session_state.canvas_data          or "Not generated",
            "plan":            st.session_state.plan_data            or "Not generated",
            "recommendations": st.session_state.recommendations_data or "Not generated",
            "steps":           st.session_state.steps_data           or "Not generated",
        }
        st.markdown("#### 📋 Content Status")
        a, b, c, d = st.columns(4)
        a.metric("Canvas",          "✅ Ready" if st.session_state.canvas_data else "⏳ Pending")
        b.metric("Plan",            "✅ Ready" if st.session_state.plan_data else "⏳ Pending")
        c.metric("Recommendations", "✅ Ready" if st.session_state.recommendations_data else "⏳ Pending")
        d.metric("Action Steps",    "✅ Ready" if st.session_state.steps_data else "⏳ Pending")
        st.markdown("---")
        txt = (f"BUSINESS MODEL & PLAN\nGenerated: {now}\n{'='*70}\n\n"
               f"CANVAS\n{'='*70}\n{ed['canvas']}\n\n"
               f"{'='*70}\nPLAN\n{'='*70}\n{ed['plan']}\n\n"
               f"{'='*70}\nRECOMMENDATIONS\n{'='*70}\n{ed['recommendations']}\n\n"
               f"{'='*70}\nACTION PLAN\n{'='*70}\n{ed['steps']}")
        a, b = st.columns(2)
        with a:
            st.download_button("📄 Download Complete Report (TXT)", data=txt,
                file_name=f"complete_plan_{datetime.now().strftime('%Y%m%d')}.txt",
                mime="text/plain", use_container_width=True)
        with b:
            st.download_button("📋 Download as JSON", data=json.dumps(ed, indent=2),
                file_name=f"business_data_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json", use_container_width=True)


st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#aaa;font-size:0.85rem;padding:0.6rem'>"
    "🚀 Powered by AI &nbsp;•&nbsp; Mistral-7B on Kaggle GPU &nbsp;•&nbsp;"
    "Built with Streamlit &amp; LangChain<br>© 2026 Business Model Generator</div>",
    unsafe_allow_html=True)
