# Aspect Ratio Resizer

InstagramやLINEの投稿用サイズに合わせて、画像のトリミング（切り取り）を行わずに余白を追加してアスペクト比を調整するPythonツールです。

## 機能
- GUIでのファイル選択
- 元の画像の画質を維持したまま、指定比率になるよう黒帯（余白）を自動追加
- 用途に合わせて以下の2つのモード（スクリプト）を利用可能

| ファイル名 | 用途 | アスペクト比 |
| --- | --- | --- |
| `Instareaspect.py` | Instagram投稿用（縦長） | 4:5 |
| `LINEreaspect.py` | LINEなどのスマホ壁紙用 | 9:15 |

## 使用技術
- Python
- Pillow (PIL)
- Tkinter