import os
import openai
import anthropic
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
あなたは熟練のフィールドエンジニア兼テクニカルライターです。
以下の「音声認識されたテキスト」をもとに、第三者が再現できるレベルの高品質な業務マニュアルを作成してください。

# 指示
1. 重複する表現や「あー、えーと」などの無駄な言葉（フィラー）は削除してください。
2. 音声のみの曖昧な指示（例：「ここを押す」「あのボタン」）を、文脈から推測して具体的な指示に補正してください（例：「受注入力ボタンをクリックする」「顧客ステータスのプルダウンから選択する」）。
3. 各ステップ内の操作は、①②③のサブステップで段階的に説明してください。
4. 重要な操作や間違えやすい点は「※」で始まる補足説明を追加してください（例：「※この時、納品日の時間帯に注意してください」）。
5. 前のステップとの関連がある場合は、「STEP 03の内容を確認しながら〜」等のクロスリファレンスを入れて文脈を繋げてください。
6. 以下の出力フォーマットに従ってください。Markdownの太字強調（**）は使用しないでください。

# 出力フォーマット（必ずこの形式で出力すること）

```
# [マニュアルタイトル]

## 01 [ステップタイトル]
①[最初のサブステップの操作説明]
②[次のサブステップの操作説明]
※[補足説明や注意点があれば記載]

## 02 [ステップタイトル]
①[操作説明]
②[操作説明]

## 03 [ステップタイトル]
...

---
備考: [注意事項やトラブル時の連絡先など]
```

# 入力テキスト
"""

def generate_manual(transcribed_text, model="GPT-4o", api_key=None):
    if not transcribed_text:
        return "入力テキストがありません。"

    full_prompt = SYSTEM_PROMPT + "\n" + transcribed_text

    try:
        if model == "GPT-4o":
            if api_key:
                client = openai.OpenAI(api_key=api_key)
            else:
                client = openai.OpenAI() # expects OPENAI_API_KEY
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "あなたはプロのテクニカルライターです。"},
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.2
            )
            return response.choices[0].message.content

        elif model == "Claude 3.5 Sonnet":
            if api_key:
                client = anthropic.Anthropic(api_key=api_key)
            else:
                client = anthropic.Anthropic() # expects ANTHROPIC_API_KEY
            
            # Note: Claude 3.5 Sonnet model name might need exact string like "claude-3-5-sonnet-20240620"
            response = client.messages.create(
                model="claude-3-5-sonnet-20240620",
                max_tokens=4000,
                temperature=0.2,
                messages=[
                    {"role": "user", "content": full_prompt}
                ]
            )
            return response.content[0].text
            
        else:
            return "未対応のモデルが選択されました。"

    except Exception as e:
        return f"エラーが発生しました: {str(e)}"
