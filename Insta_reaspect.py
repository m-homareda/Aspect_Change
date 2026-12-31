from PIL import Image, ImageCms
import io
import os
import tkinter as tk
from tkinter import filedialog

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


def add_padding_to_5_4(input_path, output_path):
    """
    画像を読み込み、アスペクト比が5:4 (縦:横) になるように
    黒い余白を追加して保存する。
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
    r_target = 5 / 4    # 目標の縦横比 (1.25)

    pad_left = 0
    pad_top = 0

    if r_in > r_target:
        # 5:4 より「縦長」 -> 左右に余白 (ピラーボックス)
        h_out = h_in
        w_out = int(round(h_in * (4 / 5)))
        pad_total_w = w_out - w_in
        pad_left = pad_total_w // 2
        new_size = (w_out, h_out)
        paste_pos = (pad_left, 0)
        
    elif r_in < r_target:
        # 5:4 より「横長」 -> 上下に余白 (レターボックス)
        w_out = w_in
        h_out = int(round(w_in * (5 / 4)))
        pad_total_h = h_out - h_in
        pad_top = pad_total_h // 2
        new_size = (w_out, h_out)
        paste_pos = (0, pad_top)

    else:
        # 既に 5:4
        print("画像は既に 5:4 です。コピーを保存します。")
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
    print(f"5:4 に変換した画像を '{output_path}' に保存しました。")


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
        
        # 元のファイル名から拡張子を取得
        default_name = os.path.basename(input_file)
        name, ext = os.path.splitext(default_name)
        
        print("保存先のファイル名と場所を選択してください...")

        # 3. 「名前を付けて保存」ダイアログを表示
        output_file = filedialog.asksaveasfilename(
            title="保存先の指定",
            initialfile=f"{name}_5x4{ext}", # デフォルトのファイル名を提案
            defaultextension=ext, # デフォルトの拡張子
            filetypes=[("PNG 画像", "*.png"),
                       ("JPEG 画像", "*.jpg"),
                       ("すべてのファイル", "*.*")]
        )

        # ユーザーがキャンセルしなかった場合
        if output_file:
            # 4. メインの処理を実行
            add_padding_to_5_4(input_file, output_file)
        else:
            print("保存がキャンセルされました。")
    
    else:
        print("ファイル選択がキャンセルされました。")