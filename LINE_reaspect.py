from PIL import Image, ImageCms
import io
import os
import tkinter as tk
from tkinter import filedialog

# --- LINE の仕様に合わせた設定 (2026-12-31 に実測) ---
# LINE の画面が変わったら、ここの数字だけを直す。
LINE_RATIO = 16 / 9       # 背景画像の枠の縦横比 (高 / 幅)
LINE_WHITE_LINE = 0.8922  # 枠の下のほうにある白線の位置 (枠の上端が 0、下端が 1)

# 写真の配置の選択肢 (上下に黒帯が付くときだけ使う)
LAYOUTS = {
    "白線合わせ": "写真の下端を白線に合わせる",
    "上下均等": "上下に同じ幅の黒帯を付ける",
    "上寄せ": "写真を枠の上端に付ける",
}
DEFAULT_LAYOUT = "白線合わせ"

def convert_to_srgb(img):
    """
    Display P3 などの写真を、見た目の色を保ったまま sRGB に変換する。
    戻り値は (画像, 保存時に埋め込む ICC プロファイル)。
    """
    icc = img.info.get("icc_profile")
    if not icc or img.mode != "RGB":
        return img, icc

    try:
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        dst = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
        converted = ImageCms.profileToProfile(img, src, dst, outputMode="RGB")
        return converted, dst.tobytes()
    except ImageCms.PyCMSError as e:
        print(f"注意: 色の変換ができなかったため、元の色情報のまま保存します。 {e}")
        return img, icc


def get_pad_top(layout, h_photo, h_frame):
    """
    選んだ配置に応じて、写真の上に付ける黒帯の高さを返す。
    """
    pad_total_h = h_frame - h_photo
    if layout == "上寄せ":
        return 0
    if layout == "上下均等":
        return pad_total_h // 2
    if layout == "白線合わせ":
        pad_top = int(round(h_frame * LINE_WHITE_LINE)) - h_photo
        # 写真が枠からはみ出さないようにする
        return min(max(pad_top, 0), pad_total_h)
    raise ValueError(f"配置の指定が正しくありません: {layout}")


def ask_layout(root):
    """
    写真の配置を選ぶ画面を表示する。キャンセルされたら None を返す。
    """
    window = tk.Toplevel(root)
    window.title("写真の配置を選択")
    window.resizable(False, False)
    window.attributes("-topmost", True)

    selected = tk.StringVar(window, value=DEFAULT_LAYOUT)
    result = {"layout": None}

    def decide(event=None):
        result["layout"] = selected.get()
        window.destroy()

    def cancel(event=None):
        window.destroy()

    for name, description in LAYOUTS.items():
        tk.Radiobutton(
            window, text=f"{name}  ({description})", value=name, variable=selected
        ).pack(anchor="w", padx=20, pady=4)

    buttons = tk.Frame(window)
    buttons.pack(pady=10)
    tk.Button(buttons, text="OK", width=10, command=decide).pack(side="left", padx=5)
    tk.Button(buttons, text="キャンセル", width=10, command=cancel).pack(side="left", padx=5)

    window.bind("<Return>", decide)
    window.bind("<Escape>", cancel)
    window.protocol("WM_DELETE_WINDOW", cancel)
    window.focus_force()
    root.wait_window(window)
    return result["layout"]


def add_padding_for_line(input_path, output_path, layout=DEFAULT_LAYOUT):
    """
    画像を読み込み、縦横比 (高 / 幅) が LINE_RATIO になるように
    黒い余白を追加して保存する。
    layout には LAYOUTS のどれかを指定する。
    """
    try:
        img = Image.open(input_path)
    except FileNotFoundError:
        print(f"エラー: ファイル '{input_path}' が見つかりません。")
        return
    except Exception as e:
        print(f"エラー: 画像を開けませんでした。 {e}")
        return

    # 色味が変わらないように sRGB にそろえる
    img, icc_profile = convert_to_srgb(img)

    w_in, h_in = img.size
    print(f"元画像サイズ (幅x高): {w_in} x {h_in}")

    r_in = h_in / w_in  # 元の縦横比 (高 / 幅)
    
    r_target = LINE_RATIO  # 目標の縦横比

    pad_left = 0
    pad_top = 0

    if r_in > r_target:
        # LINE の枠より「縦長」 (例: 1:2) -> 左右に余白 (ピラーボックス)
        # 高さを基準に、幅を計算する
        h_out = h_in
        w_out = int(round(h_in / r_target))
        pad_total_w = w_out - w_in
        pad_left = pad_total_w // 2
        new_size = (w_out, h_out)
        paste_pos = (pad_left, 0)
        
    elif r_in < r_target:
        # LINE の枠より「横長」 (例: 1:1, 3:2) -> 上下に余白 (レターボックス)
        # 幅を基準に、高さを計算する
        w_out = w_in
        h_out = int(round(w_in * r_target))
        pad_top = get_pad_top(layout, h_in, h_out)
        new_size = (w_out, h_out)
        paste_pos = (0, pad_top)

    else:
        # 既に LINE の枠と同じ比率
        print("画像は既に LINE 用の比率です。コピーを保存します。")
        img.save(output_path, icc_profile=icc_profile, quality=95)
        print(f"画像を '{output_path}' に保存しました。")
        return

    # 黒い背景の新しい画像を作成
    new_img = Image.new(img.mode, new_size, color=0)
    
    # 元の画像を貼り付け
    new_img.paste(img, paste_pos)
    
    # 保存
    new_img.save(output_path, icc_profile=icc_profile, quality=95)
    print(f"新画像サイズ (幅x高): {new_size[0]} x {new_size[1]}")
    print(f"LINE 用に変換した画像を '{output_path}' に保存しました。")


# --- 実行 ---
if __name__ == "__main__":
    
    # 1. Tkinterのルートウィンドウを作成し、非表示にする
    root = tk.Tk()
    root.withdraw()

    print("処理する画像ファイルを選択してください...")

    # 2. 「ファイルを開く」ダイアログを表示
    input_file = filedialog.askopenfilename(
        title="変換する画像を選択",
        filetypes=[("画像ファイル", "*.jpg *.jpeg *.png *.bmp *.gif"), 
                   ("すべてのファイル", "*.*")]
    )

    # ユーザーがキャンセルしなかった場合
    if input_file:
        print(f"選択されたファイル: {input_file}")
        
        # 3. 写真の配置を選ぶ
        print("写真の配置を選択してください...")
        layout = ask_layout(root)
        if layout is None:
            print("配置の選択がキャンセルされました。")
            raise SystemExit
        print(f"選択された配置: {layout}")

        # 元のファイル名から拡張子を取得
        default_name = os.path.basename(input_file)
        name, ext = os.path.splitext(default_name)
        
        print("保存先のファイル名と場所を選択してください...")

        # 4. 「名前を付けて保存」ダイアログを表示
        output_file = filedialog.asksaveasfilename(
            title="保存先の指定",
            initialfile=f"{name}_LINE_{layout}{ext}", # デフォルトのファイル名を提案
            defaultextension=ext,
            filetypes=[("PNG 画像", "*.png"),
                       ("JPEG 画像", "*.jpg"),
                       ("すべてのファイル", "*.*")]
        )

        # ユーザーがキャンセルしなかった場合
        if output_file:
            # 5. メインの処理を実行
            add_padding_for_line(input_file, output_file, layout)
        else:
            print("保存がキャンセルされました。")
    
    else:
        print("ファイル選択がキャンセルされました。")