import streamlit as st
import os
import tempfile
from src.transcriber import transcribe_audio
from src.manual_generator import generate_manual
from src.utils import save_to_excel

st.set_page_config(page_title="マニュアル作成AI", page_icon="📝", layout="wide")

st.title("📝 マニュアル作成AI (Manual Creation AI)")
st.markdown("""
音声または動画をアップロードして、
見やすい業務マニュアルを自動生成しましょう。
""")

# Sidebar for Setup
from dotenv import load_dotenv
load_dotenv()

with st.sidebar:
    st.header("設定 (Settings)")
    
    st.subheader("API Keys Status")
    
    # Load keys from environment
    openai_api_key = os.getenv("OPENAI_API_KEY")
    google_api_key = os.getenv("GOOGLE_API_KEY")
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
    
    # Show status only
    if openai_api_key: st.success("OpenAI Key: Loaded ✅")
    else: st.error("OpenAI Key: Not Found ❌")
        
    if google_api_key: st.success("Google Key: Loaded ✅")
    else: st.error("Google Key: Not Found ❌")
        
    if anthropic_api_key: st.info("Anthropic Key: Loaded ✅")
    else: st.caption("Anthropic Key: Not Set (Optional)")

    st.subheader("Model Selection")
    mode = st.radio("作成モード", ["音声から作成 (Audio)", "動画から作成 (Video)"])
    
    if mode == "音声から作成 (Audio)":
        model_choice = st.selectbox("テキスト生成モデル", ["GPT-4o", "Claude 3.5 Sonnet"])
    else:
        model_choice = st.selectbox("動画解析モデル", ["gemini-2.5-pro", "gemini-2.5-flash"])
        st.info("※ 最新の Gemini 2.5 Pro を使用します。")

    st.caption("v1.1.0 - Video Support Added")

# Main Interface
col1, col2 = st.columns(2)

with col1:
    st.subheader("1. 素材入力 (Input)")
    
    input_file = None
    
    if mode == "音声から作成 (Audio)":
        audio_source = st.radio("入力方法", ["ファイルアップロード", "マイク録音"])
        if audio_source == "ファイルアップロード":
            input_file = st.file_uploader("音声ファイルをドロップ", type=["mp3", "wav", "m4a"])
        else:
            input_file = st.audio_input("録音ボタンを押して話してください")
            
        if input_file:
            st.audio(input_file)
            
    else: # Video Mode
        st.info("Gemini 1.5 Pro は1時間以上の動画も処理可能です。")
        input_file = st.file_uploader("作業動画をドロップ (mp4, mov, avi, webm)", type=["mp4", "mov", "avi", "webm"])
        if input_file:
            st.video(input_file)

    # Generate Button Logic
    can_generate = False
    if mode == "音声から作成 (Audio)":
        can_generate = input_file and openai_api_key
    else:
        can_generate = input_file and google_api_key

    if st.button("マニュアルを作成する (Generate)", type="primary", disabled=not can_generate):
        
        # --------------- AUDIO FLOW ---------------
        if mode == "音声から作成 (Audio)":
             with st.spinner("音声を処理中... (Transcribing)"):
                # Save uploaded file temporarily
                suffix = ".wav"
                if hasattr(input_file, "name"):
                    _, ext = os.path.splitext(input_file.name)
                    if ext: suffix = ext

                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
                    tmp_file.write(input_file.read())
                    tmp_path = tmp_file.name

                try:
                    # 1. Transcribe
                    transcribed_text = transcribe_audio(tmp_path, api_key=openai_api_key)
                    st.session_state["transcribed_text"] = transcribed_text
                    st.session_state["source_type"] = "audio"
                except Exception as e:
                     st.error(f"文字起こしエラー: {e}")
                     st.stop()
                finally:
                    try: os.remove(tmp_path) 
                    except: pass 

             with st.spinner("マニュアル生成中... (Generating Manual)"):
                try:
                    # 2. Generate Manual
                    manual_text = generate_manual(
                        st.session_state["transcribed_text"], 
                        model=model_choice, 
                        api_key=openai_api_key if "GPT" in model_choice else anthropic_api_key
                    )
                    st.session_state["manual_text"] = manual_text
                except Exception as e:
                    st.error(f"生成エラー: {e}")

        # --------------- VIDEO FLOW ---------------
        else:
            with st.spinner("動画をアップロード & 解析中... (Gemini Processing)"):
                from src.gemini_video import analyze_video_and_generate_manual


                # Save video temporarily
                suffix = ".mp4"
                if hasattr(input_file, "name"):
                    _, ext = os.path.splitext(input_file.name)
                    if ext: suffix = ext
                
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
                    tmp_file.write(input_file.read())
                    tmp_path = tmp_file.name
                
                try:
                    # 1. Generate Text Manual via Gemini
                    raw_manual_text = analyze_video_and_generate_manual(
                        tmp_path, 
                        api_key=google_api_key,
                        model_name=model_choice
                    )
                    
                    # 2. Extract Images using OpenCV based on timestamps
                    from src.video_utils import process_manual_and_extract_images
                    
                    st.info("画像を抽出しています... (Extracting Screenshots)")
                    final_manual_text, images = process_manual_and_extract_images(
                        raw_manual_text, 
                        tmp_path, 
                        output_dir="images"
                    )
                    
                    st.session_state["manual_text"] = final_manual_text
                    st.session_state["transcribed_text"] = "(動画解析のため文字起こしなし)"
                    st.session_state["source_type"] = "video"
                    st.session_state["generated_images"] = images # Store for cleanup later if needed
                    
                except Exception as e:
                    st.error(f"作成エラー: {e}")
                finally:
                    # Video file should be kept until image extraction is done (which is now done)
                    try: os.remove(tmp_path) 
                    except: pass

with col2:
    st.subheader("2. 生成結果 (Output)")
    st.markdown("---")
    
    if "transcribed_text" in st.session_state:
        if st.session_state.get("source_type") == "audio":
            with st.expander("文字起こし結果を見る"):
                st.text_area("", st.session_state["transcribed_text"], height=150)
        else:
            st.caption("※ 動画モードでは文字起こしテキストは表示されません (Geminiが直接映像を見ています)")

    if "manual_text" in st.session_state:
        st.markdown(st.session_state["manual_text"])
        
        # Download Buttons
        st.markdown("### ダウンロード")
        
        # Excel
        xlsx_file = "manual.xlsx"
        # 生成された画像リストを渡す
        images_list = st.session_state.get("generated_images", None)
        save_to_excel(st.session_state["manual_text"], xlsx_file, images=images_list)
        with open(xlsx_file, "rb") as f:
            st.download_button("Excel (.xlsx) で保存", f, file_name="manual.xlsx", type="primary")

st.markdown("---")
st.caption("Powered by OpenAI Whisper, GPT-4o, Claude 3.5 & Google Gemini")
