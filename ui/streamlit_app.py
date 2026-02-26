import httpx
import streamlit as st

API_BASE = "http://localhost:8000/api/v1/adr"

st.set_page_config(page_title="Architecture Decision Agent", layout="wide")
st.title("Architecture Decision Agent")
st.caption("A multi-agent pipeline that drafts, challenges, and judges Architecture Decision Records.")

# ── Sidebar: model config ─────────────────────────────────────────────────────
with st.sidebar:
    st.header("Configuration")
    model = st.selectbox("Model", ["llama3", "mistral", "deepseek-r1"], index=0)
    drafter_temp = st.slider("Drafter temperature", 0.0, 2.0, 0.7, 0.1)
    challenger_temp = st.slider("Challenger temperature", 0.0, 2.0, 0.9, 0.1)
    judge_temp = st.slider("Judge temperature", 0.0, 2.0, 0.2, 0.1)

# ── Input ─────────────────────────────────────────────────────────────────────
st.subheader("Describe your architectural problem")
problem = st.text_area(
    label="Problem statement",
    placeholder="e.g. We need to choose a messaging system for our microservices that handles 5k events/sec...",
    height=120,
    label_visibility="collapsed",
)

run_button = st.button("Generate ADRs", type="primary", disabled=not problem or len(problem) < 20)

if problem and len(problem) < 20:
    st.caption("Problem statement must be at least 20 characters.")

# ── Pipeline execution ────────────────────────────────────────────────────────
if run_button:
    payload = {
        "problem": problem,
        "config": {
            "model": model,
            "drafter_temperature": drafter_temp,
            "challenger_temperature": challenger_temp,
            "judge_temperature": judge_temp,
        },
    }

    with st.status("Running pipeline...", expanded=True) as status:
        st.write("Agent 1 (Drafter) — generating Option A...")
        st.write("Agent 2 (Challenger) — generating Option B...")
        st.write("Agent 3 (Judge) — evaluating both options...")

        try:
            with httpx.Client(timeout=300.0) as client:
                response = client.post(f"{API_BASE}/generate", json=payload)
                response.raise_for_status()
                data = response.json()
            status.update(label="Pipeline complete!", state="complete")
        except httpx.HTTPStatusError as e:
            status.update(label="Pipeline failed.", state="error")
            st.error(f"API error {e.response.status_code}: {e.response.text}")
            st.stop()
        except Exception as e:
            status.update(label="Pipeline failed.", state="error")
            st.error(str(e))
            st.stop()

    st.session_state["result"] = data

# ── Results ───────────────────────────────────────────────────────────────────
if "result" in st.session_state:
    data = st.session_state["result"]
    verdict = data["verdict"]

    st.divider()

    # ADR columns
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Option A")
        st.markdown(data["adr_a"])
        st.download_button(
            "Download ADR A",
            data=data["adr_a"],
            file_name="adr_option_a.md",
            mime="text/markdown",
        )

    with col_b:
        st.subheader("Option B")
        st.markdown(data["adr_b"])
        st.download_button(
            "Download ADR B",
            data=data["adr_b"],
            file_name="adr_option_b.md",
            mime="text/markdown",
        )

    st.divider()

    # Verdict
    st.subheader("Judge Verdict")

    score_a = verdict["option_a"]["score"]
    score_b = verdict["option_b"]["score"]

    vcol1, vcol2 = st.columns(2)
    with vcol1:
        st.metric("Option A score", f"{score_a:.1f} / 10")
        st.progress(score_a / 10)
        st.markdown("**Pros**")
        for p in verdict["option_a"]["pros"]:
            st.markdown(f"- {p}")
        st.markdown("**Cons**")
        for c in verdict["option_a"]["cons"]:
            st.markdown(f"- {c}")

    with vcol2:
        st.metric("Option B score", f"{score_b:.1f} / 10")
        st.progress(score_b / 10)
        st.markdown("**Pros**")
        for p in verdict["option_b"]["pros"]:
            st.markdown(f"- {p}")
        st.markdown("**Cons**")
        for c in verdict["option_b"]["cons"]:
            st.markdown(f"- {c}")

    rec = verdict["recommendation"]
    confidence = verdict.get("confidence", "high")
    confidence_label = "High confidence (3/3 runs agreed)" if confidence == "high" else "Medium confidence (2/3 runs agreed)"
    st.success(f"**Recommendation: Option {rec}** — {verdict['summary']}")
    st.caption(f"Verdict confidence: {confidence_label}")

    # Dimension scores table
    st.divider()
    st.subheader("Dimension Scores")
    dims = verdict["dimension_scores"]
    dim_data = {
        "Dimension": list(dims.keys()),
        "Option A": [dims[d]["option_a"] for d in dims],
        "Option B": [dims[d]["option_b"] for d in dims],
    }
    st.dataframe(dim_data, use_container_width=True)

    st.caption(f"Run ID: `{data['run_id']}` | Model: `{data['metadata']['model_used']}` | Duration: {data['metadata']['total_duration_ms']}ms")
