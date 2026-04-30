import streamlit as st
from PIL import Image
import io
import time
import zipfile

# ── Page Configuration ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Premium PNG to WebP Converter",
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="expanded"
)

# ── Premium Custom CSS ─────────────────────────────────────────────────────
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        /* Global Typography & Background */
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif !important;
        }
        .stApp {
            background-color: #0d0e12;
            background-image: radial-gradient(circle at 50% 0%, #1a1f35 0%, #0d0e12 40%);
            color: #f1f3f5;
        }
        
        /* Typography H1 - Gradient Title */
        h1 {
            background: linear-gradient(135deg, #f8fafc 0%, #a1a1aa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 800 !important;
            letter-spacing: -0.02em;
            margin-bottom: 0.5rem;
        }

        /* Beautiful Uploader Area */
        .stFileUploader section {
            background-color: rgba(255, 255, 255, 0.02);
            border: 2px dashed rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 30px;
            transition: all 0.3s ease;
        }
        .stFileUploader section:hover {
            border-color: rgba(99, 102, 241, 0.5);
            background-color: rgba(99, 102, 241, 0.02);
        }

        /* Style the Native Streamlit Container Boxes */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(30, 32, 40, 0.6) !important;
            backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(255, 255, 255, 0.06) !important;
            border-radius: 16px !important;
            padding: 4px !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 24px -4px rgba(0, 0, 0, 0.2) !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"]:hover {
            border-color: rgba(255, 255, 255, 0.15) !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.4) !important;
        }

        /* Image Preview rounding */
        [data-testid="stImage"] img {
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            object-fit: cover;
        }

        /* Buttons Styling Overrides */
        .stButton>button, .stDownloadButton>button {
            border-radius: 10px !important;
            font-weight: 600 !important;
            transition: all 0.2s ease !important;
        }
        
        /* Convert Button (Sleek Red/Rose) */
        .stButton>button[kind="primary"] {
            background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%) !important;
            border: none !important;
            color: white !important;
        }
        .stButton>button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(225, 29, 72, 0.35) !important;
        }

        /* Download Button (Glass Green) */
        .stDownloadButton>button {
            background: rgba(16, 185, 129, 0.1) !important;
            color: #34d399 !important;
            border: 1px solid rgba(16, 185, 129, 0.3) !important;
        }
        .stDownloadButton>button:hover {
            background: rgba(16, 185, 129, 0.15) !important;
            border: 1px solid rgba(16, 185, 129, 0.5) !important;
        }
        
        /* Custom Text elements inside boxes */
        .box-title { color: #ffffff; font-weight: 600; font-size: 1rem; margin-bottom: 4px; }
        .box-meta { color: #8b8d98; font-size: 0.85rem; }
        .success-text { color: #34d399; font-size: 0.85rem; font-weight: 600; margin-bottom: 8px;}
    </style>
""", unsafe_allow_html=True)

# ── Session State Management ───────────────────────────────────────────────
if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = str(time.time())
if 'converted_data' not in st.session_state:
    st.session_state['converted_data'] = {}

def clear_all():
    """Resets the file uploader and clears all converted data."""
    st.session_state['uploader_key'] = str(time.time())
    st.session_state['converted_data'] = {}

def format_bytes(size):
    power = 2**10
    n = 0
    power_labels = {0 : '', 1: 'KB', 2: 'MB', 3: 'GB', 4: 'TB'}
    while size > power:
        size /= power
        n += 1
    return f"{size:.1f} {power_labels[n]}"

def process_image(uploaded_file, scale_pct, qual, is_lossless, progress_bar=None):
    """Optimized core image processing function."""
    if progress_bar: progress_bar.progress(20, "Loading...")
    
    uploaded_file.seek(0)
    img = Image.open(uploaded_file)
    
    # Only convert to RGBA if necessary
    if img.mode not in ('RGBA', 'RGB'):
        img = img.convert("RGBA")
        
    if progress_bar: progress_bar.progress(50, "Resizing...")
    
    if scale_pct != 100:
        new_w = int(img.width * (scale_pct / 100))
        new_h = int(img.height * (scale_pct / 100))
        # Updated to modern Pillow Resampling Enum
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        
    if progress_bar: progress_bar.progress(80, "Compressing...")
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='WEBP', quality=qual, lossless=is_lossless)
    
    if progress_bar: progress_bar.progress(100, "Done!")
    return img_byte_arr.getvalue()

def create_zip_of_converted():
    """Creates a ZIP file in memory containing all converted WebP images."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for filename, file_bytes in st.session_state['converted_data'].items():
            webp_name = filename.rsplit('.', 1)[0] + '.webp'
            zip_file.writestr(webp_name, file_bytes)
    return zip_buffer.getvalue()

# ── UI Header & Sidebar ────────────────────────────────────────────────────
st.markdown("<h1>✨ Studio WebP Converter</h1>", unsafe_allow_html=True)
st.markdown("<div style='color: #a1a1aa; margin-bottom: 2rem;'>Drag and drop your PNGs to compress them beautifully.</div>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🎛️ Compression Engine")
    quality = st.slider("Quality", min_value=10, max_value=100, value=85, step=1)
    scale = st.slider("Scale (%)", min_value=10, max_value=100, value=100, step=1)
    lossless = st.checkbox("Lossless Encoding", value=False)

# ── Main Dropzone ──────────────────────────────────────────────────────────
uploaded_files = st.file_uploader(
    "Upload area", 
    type=['png'], 
    accept_multiple_files=True,
    label_visibility="collapsed",
    key=st.session_state['uploader_key']
)

# ── File Processing List ────────────────────────────────────────────────────
if uploaded_files:
    
    # ── Header Actions (Convert All / Clear All / Download All) ───────────
    col_header1, col_header2, col_header3 = st.columns([2.5, 1.5, 1], vertical_alignment="bottom")
    
    unconverted_files = [f for f in uploaded_files if f.name not in st.session_state['converted_data']]
    
    with col_header1:
        st.markdown("<h3 style='margin-bottom: 0.5rem; color: #f1f3f5;'>Your Files</h3>", unsafe_allow_html=True)
    
    with col_header2:
        if len(unconverted_files) > 1:
            if st.button("⚡ Convert All", type="primary", use_container_width=True):
                master_progress = st.progress(0, text="Processing batch...")
                total = len(unconverted_files)
                for idx, file in enumerate(unconverted_files):
                    try:
                        bytes_data = process_image(file, scale, quality, lossless)
                        st.session_state['converted_data'][file.name] = bytes_data
                        master_progress.progress((idx + 1) / total, text=f"Converted {file.name}...")
                    except Exception as e:
                        st.toast(f"Error on {file.name}: {e}")
                time.sleep(0.5) # Give user a moment to see 100% completion
                st.rerun()
                
        elif len(st.session_state['converted_data']) > 1:
            # If multiple files are converted, offer a bulk ZIP download
            zip_data = create_zip_of_converted()
            st.download_button(
                label="📦 Download All (ZIP)",
                data=zip_data,
                file_name="converted_images.zip",
                mime="application/zip",
                use_container_width=True
            )
            
    with col_header3:
        st.button("🗑️ Clear", on_click=clear_all, use_container_width=True)

    # ── Render Each File ───────────────────────────────────────────────────
    for uploaded_file in uploaded_files:
        file_key = uploaded_file.name
        original_size_str = format_bytes(uploaded_file.size)
        
        with st.container(border=True):
            col_img, col_info, col_action = st.columns([1, 4, 2], vertical_alignment="center")
            
            # 1. Preview
            with col_img:
                try:
                    img_preview = Image.open(uploaded_file)
                    st.image(img_preview, width=64)
                except Exception:
                    st.error("Err")

            # 2. Info
            with col_info:
                st.markdown(f"""
                    <div class="box-title">{uploaded_file.name}</div>
                    <div class="box-meta">PNG • {original_size_str}</div>
                """, unsafe_allow_html=True)

            # 3. Actions
            with col_action:
                new_filename = uploaded_file.name.rsplit('.', 1)[0] + '.webp'
                
                # Already converted
                if file_key in st.session_state['converted_data']:
                    converted_bytes = st.session_state['converted_data'][file_key]
                    converted_size_str = format_bytes(len(converted_bytes))
                    
                    st.markdown(f"<div class='success-text'>✓ WebP • {converted_size_str}</div>", unsafe_allow_html=True)
                    st.download_button(
                        label="⬇️ Download",
                        data=converted_bytes,
                        file_name=new_filename,
                        mime="image/webp",
                        key=f"dl_{file_key}",
                        use_container_width=True
                    )
                
                # Not converted yet
                else:
                    if st.button("✨ Convert", key=f"conv_{file_key}", type="primary", use_container_width=True):
                        # Create an empty placeholder to swap button with progress bar
                        action_placeholder = st.empty()
                        prog_bar = action_placeholder.progress(0, "Initializing...")
                        
                        try:
                            # Process and inject progress bar states
                            converted_data = process_image(uploaded_file, scale, quality, lossless, progress_bar=prog_bar)
                            st.session_state['converted_data'][file_key] = converted_data
                            
                            # Clean up and refresh UI
                            action_placeholder.empty()
                            st.rerun()
                            
                        except Exception as e:
                            action_placeholder.error(f"Failed: {e}")