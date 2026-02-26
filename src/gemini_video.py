import os
import time
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

def analyze_video_and_generate_manual(video_path, api_key, model_name="gemini-2.5-pro"):
    """
    Uploads a video to Gemini and generates a manual.
    """
    if not api_key:
        return "エラー: Google API Keyが設定されていません。"

    genai.configure(api_key=api_key)

    if not os.path.exists(video_path):
        return "エラー: 動画ファイルが見つかりません。"

    try:
        # 1. Upload Video
        print(f"Uploading video: {video_path}")
        video_file = genai.upload_file(path=video_path)
        
        # 2. Wait for processing
        while video_file.state.name == "PROCESSING":
            time.sleep(2)
            video_file = genai.get_file(video_file.name)
        
        if video_file.state.name == "FAILED":
            return "エラー: 動画の処理に失敗しました。"

        # 3. Generate Content
        # Using 1.5 Pro for best reasoning on video
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction="""
            あなたは熟練のフィールドエンジニア兼テクニカルライターです。
            提供された動画は、現場での作業手順を記録したものです。
            この動画を詳細に分析し、第三者が再現できるレベルの高品質な「業務マニュアル」を作成してください。
            
            # 出力フォーマット（必ずこの形式で出力すること）
            
            ```
            # [マニュアルタイトル]
            
            ## 01 [ステップタイトル]
            ①[最初のサブステップの操作説明]
            ②[次のサブステップの操作説明]
            ※[補足説明や注意点があれば記載]
            
            [TIMESTAMP: MM:SS]
            
            ## 02 [ステップタイトル]
            ①[操作説明]
            ②[操作説明]
            
            [TIMESTAMP: MM:SS]
            
            ## 03 [ステップタイトル]
            ...
            
            ---
            備考: [注意事項やトラブル時の連絡先など]
            ```
            
            # 要件
            - 動画内の動作を時系列順にステップ化すること。
            - ステップ番号は01, 02, 03...のゼロ埋め2桁形式で記載すること。
            - 各ステップは「## 番号 タイトル」の見出しで始め、その下に以下の形式で記述すること：
              - 操作内容を①②③のサブステップで段階的に説明する。1つのステップ内に複数の動作がある場合は必ず分割すること。
              - 画面上の位置を「赤枠部分」「左側メニュー」「画面上部のタブ」等、視覚的に特定できる表現で記述すること。
              - 具体的なUI要素名を使うこと（例：「受注入力ボタン」「顧客ステータスのプルダウン」「保存アイコン」）。
              - 重要な操作や間違えやすい点は「※」で始まる補足説明を追加すること（例：「※この時、納品日の時間帯に注意してください」）。
              - 前のステップとの関連がある場合は、「STEP 03の内容を確認しながら〜」等のクロスリファレンスを入れて文脈を繋げること。
            - 各ステップの最後には、その動作が行われている時間を `[TIMESTAMP: MM:SS]` 形式で記載すること。
            - タイムスタンプの精度:
                - 動作の開始直後や終了直前は避け、動作が最も明確に映っている（手が被写体を隠していない、ブレていない）瞬間の時間を選定すること。
                - 視聴者が「画像を見ただけで何をしているか分かる」タイミングを選ぶことが重要。
            - 空間認識の強化 (Chain of Thought):
                1. まず、映像内のメインとなる対象物（例：リモコン、機械盤）の向きを特定してください（上下逆さま、斜めなど）。
                2. 対象物にとっての「上」「下」「右」「左」を定義してください（例：文字が正しく読める方向を「上」とする）。
                3. その上で、ボタンや部品の位置を「対象物の右上」「画面上の左下」のように、基準を明確にして記述してください。
            - 誤認識の防止: 特に「右」と「左」は間違えやすいため、文字の向きや他のボタンとの位置関係を元に、論理的に確定させてください。
            - 「これ」「あれ」「ここ」「そのボタン」などの指示代名詞は絶対に使わず、映像から部品や工具の形状・色を見て具体的な名称で記述すること。
            - 注意点・警告: 安全確認、危険な箇所、よくある間違いなどがあれば、マニュアル末尾に `注意: [内容]` の形式で必ず記載すること。複数ある場合は複数行で記載。
            - 出力はマニュアルの本文のみとし、前置きや挨拶、分析の感想は一切記述しないこと。Markdownの太字強調（**）は使用しないこと。
            """
        )

        response = model.generate_content(
            [video_file, "この動画の手順書を作成してください。"],
            request_options={"timeout": 600}
        )
        
        return response.text

    except Exception as e:
        error_msg = str(e)
        if "404" in error_msg or "not found" in error_msg:
            # Fallback: List available models to help debug
            try:
                available_models = [m.name for m in genai.list_models() if "generateContent" in m.supported_generation_methods]
                return f"エラー: 指定されたモデル({model_name})が見つかりませんでした。\n現在利用可能なモデル一覧: {', '.join(available_models)}\n\n元のエラー: {error_msg}"
            except Exception as list_e:
                return f"モデルが見つからず、モデル一覧の取得にも失敗しました: {error_msg}"
        
        return f"システムエラーが発生しました: {error_msg}"
