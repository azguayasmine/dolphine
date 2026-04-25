import streamlit as st
import xml.etree.ElementTree as ET
import pandas as pd
import io

st.set_page_config(
    page_title="COPASI Vmax Converter",
    page_icon="🧬",
    layout="centered"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

h1, h2, h3 {
    font-family: 'Space Mono', monospace;
}

.stApp {
    background: #0a0a0f;
    color: #e8e8f0;
}

.hero {
    text-align: center;
    padding: 3rem 0 2rem 0;
}

.hero h1 {
    font-size: 2.2rem;
    color: #00ff9d;
    letter-spacing: -1px;
    margin-bottom: 0.5rem;
}

.hero p {
    color: #888;
    font-size: 1.1rem;
}

.card {
    background: #12121a;
    border: 1px solid #222230;
    border-radius: 12px;
    padding: 1.5rem;
    margin: 1rem 0;
}

.tag {
    display: inline-block;
    background: #00ff9d20;
    color: #00ff9d;
    border: 1px solid #00ff9d40;
    border-radius: 4px;
    padding: 2px 10px;
    font-size: 0.75rem;
    font-family: 'Space Mono', monospace;
    margin-bottom: 1rem;
}

.stButton > button {
    background: #00ff9d !important;
    color: #0a0a0f !important;
    font-family: 'Space Mono', monospace !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 2rem !important;
    width: 100%;
    font-size: 1rem !important;
    transition: all 0.2s !important;
}

.stButton > button:hover {
    background: #00cc7a !important;
    transform: translateY(-1px);
}

.stDataFrame {
    border-radius: 8px;
    overflow: hidden;
}

.step {
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    margin: 0.8rem 0;
    color: #aaa;
    font-size: 0.95rem;
}

.step-num {
    background: #00ff9d20;
    color: #00ff9d;
    border-radius: 50%;
    width: 24px;
    height: 24px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'Space Mono', monospace;
    font-size: 0.75rem;
    flex-shrink: 0;
}

hr {
    border-color: #222230;
}
</style>
""", unsafe_allow_html=True)

# Hero
st.markdown("""
<div class="hero">
    <div class="tag">COPASI TOOL</div>
    <h1>🧬 Vmax Converter</h1>
    <p>Switch metabolic conditions in your COPASI model — automatically.</p>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# Anleitung
with st.expander("📖 How it works"):
    st.markdown("""
    <div class="step"><div class="step-num">1</div><span>Upload your COPASI <b>.cps</b> file</span></div>
    <div class="step"><div class="step-num">2</div><span>The tool reads all Vf and Vr parameters automatically</span></div>
    <div class="step"><div class="step-num">3</div><span>Enter your new Vf values for each reaction</span></div>
    <div class="step"><div class="step-num">4</div><span>Vr is calculated proportionally — no manual math</span></div>
    <div class="step"><div class="step-num">5</div><span>Download your updated <b>.cps</b> file — ready for COPASI</span></div>
    """, unsafe_allow_html=True)

st.markdown("---")

# Datei Upload
st.markdown("### 📁 Upload your .cps file")
uploaded_file = st.file_uploader("", type=["cps"])

if uploaded_file:
    content = uploaded_file.read()
    
    try:
        tree = ET.parse(io.BytesIO(content))
        root = tree.getroot()
        ns = 'http://www.copasi.org/static/schema'

        # Alle Vf/Vr Parameter finden
        params = {}
        for elem in root.iter(f'{{{ns}}}Constant'):
            name = elem.get('name', '')
            if name.startswith('Vf_') or name.startswith('Vr_'):
                params[name] = float(elem.get('value', 0))

        # Enzyme extrahieren
        enzymes = sorted(set(
            name[3:] for name in params.keys() if name.startswith('Vf_')
        ))

        if not enzymes:
            st.error("No Vf/Vr parameters found in this file.")
        else:
            st.success(f"✅ Found {len(enzymes)} reactions with Vf/Vr parameters")

            # Aktuelle Werte anzeigen
            st.markdown("### 📊 Current parameters")
            df_current = pd.DataFrame([{
                "Reaction": e.upper(),
                "Vf (current)": params.get(f'Vf_{e}', '-'),
                "Vr (current)": params.get(f'Vr_{e}', '-'),
            } for e in enzymes])
            st.dataframe(df_current, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown("### ✏️ Enter new Vf values")
            st.caption("Leave unchanged to keep original value. Vr will be calculated automatically.")

            new_vf = {}
            cols = st.columns(2)
            for i, enzyme in enumerate(enzymes):
                col = cols[i % 2]
                vf_current = params.get(f'Vf_{enzyme}', 0)
                new_val = col.number_input(
                    f"Vf_{enzyme}",
                    value=float(vf_current),
                    min_value=0.0,
                    step=0.001,
                    format="%.4f",
                    key=f"vf_{enzyme}"
                )
                new_vf[enzyme] = new_val

            st.markdown("---")

            if st.button("⚡ Convert & Download"):
                # Neue Vr berechnen und Datei aktualisieren
                tree2 = ET.parse(io.BytesIO(content))
                root2 = tree2.getroot()

                preview_data = []

                for elem in root2.iter(f'{{{ns}}}Constant'):
                    name = elem.get('name', '')
                    for enzyme in enzymes:
                        if name == f'Vf_{enzyme}':
                            elem.set('value', str(new_vf[enzyme]))
                        elif name == f'Vr_{enzyme}':
                            vf_old = params.get(f'Vf_{enzyme}', 1)
                            vr_old = params.get(f'Vr_{enzyme}', 0)
                            if vf_old != 0:
                                ratio = vr_old / vf_old
                                vr_new = round(new_vf[enzyme] * ratio, 6)
                            else:
                                vr_new = vr_old
                            elem.set('value', str(vr_new))

                for enzyme in enzymes:
                    vf_old = params.get(f'Vf_{enzyme}', 1)
                    vr_old = params.get(f'Vr_{enzyme}', 0)
                    ratio = vr_old / vf_old if vf_old != 0 else 0
                    vr_new = round(new_vf[enzyme] * ratio, 6)
                    preview_data.append({
                        "Reaction": enzyme.upper(),
                        "Vf old": vf_old,
                        "Vf new": new_vf[enzyme],
                        "Vr old": vr_old,
                        "Vr new": vr_new
                    })

                # ModelParameter auch aktualisieren
                for elem in root2.iter(f'{{{ns}}}ModelParameter'):
                    cn = elem.get('cn', '')
                    for enzyme in enzymes:
                        if f'Vf_{enzyme}' in cn:
                            elem.set('value', str(new_vf[enzyme]))
                        elif f'Vr_{enzyme}' in cn:
                            vf_old = params.get(f'Vf_{enzyme}', 1)
                            vr_old = params.get(f'Vr_{enzyme}', 0)
                            if vf_old != 0:
                                vr_new = round(new_vf[enzyme] * (vr_old / vf_old), 6)
                                elem.set('value', str(vr_new))

                # Output
                output = io.BytesIO()
                tree2.write(output, encoding='UTF-8', xml_declaration=True)
                output.seek(0)

                # Vorschau
                st.markdown("### ✅ Summary of changes")
                df_preview = pd.DataFrame(preview_data)
                st.dataframe(df_preview, use_container_width=True, hide_index=True)

                # Download
                fname = uploaded_file.name.replace('.cps', '_converted.cps')
                st.download_button(
                    label="📥 Download converted .cps file",
                    data=output,
                    file_name=fname,
                    mime="application/xml"
                )

    except Exception as e:
        st.error(f"Error reading file: {e}")

else:
    st.markdown("""
    <div class="card" style="text-align:center; padding: 3rem; border: 2px dashed #222230;">
        <div style="font-size: 3rem; margin-bottom: 1rem;">📂</div>
        <div style="color: #555; font-family: 'Space Mono', monospace; font-size: 0.9rem;">
            Drop your .cps file here
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown("""
<div style="text-align:center; color: #333; font-size: 0.8rem; font-family: 'Space Mono', monospace; padding: 1rem;">
    Built for systems biologists 🧬
</div>
""", unsafe_allow_html=True)
