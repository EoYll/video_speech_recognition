"""
生成科幻风应用图标
运行: python generate_icon.py
输出: icon.ico, icon.png
"""
from PIL import Image, ImageDraw
import math

SIZE = 256

def create_icon():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 背景圆
    cx, cy = SIZE // 2, SIZE // 2
    r_bg = SIZE // 2 - 8
    draw.ellipse([4, 4, SIZE - 5, SIZE - 5], fill=(6, 8, 13, 255), outline=None)

    # 外圈光环
    for i in range(3):
        r = r_bg - 6 * i
        alpha = 80 - i * 20
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline=(0, 255, 200, alpha),
            width=2,
        )

    # 中心六边形
    hex_r = 70
    hex_points = []
    for i in range(6):
        angle = math.radians(60 * i - 90)
        x = cx + hex_r * math.cos(angle)
        y = cy + hex_r * math.sin(angle)
        hex_points.append((x, y))
    draw.polygon(hex_points, outline=(0, 255, 200, 255), width=4)

    # 内圈小六边形
    hex_r2 = 40
    hex_points2 = []
    for i in range(6):
        angle = math.radians(60 * i - 60)  # 旋转 30 度
        x = cx + hex_r2 * math.cos(angle)
        y = cy + hex_r2 * math.sin(angle)
        hex_points2.append((x, y))
    draw.polygon(hex_points2, fill=(0, 255, 200, 60), outline=(0, 255, 200, 180), width=2)

    # 中心波形 / 声波纹
    wave_y = cy + 6
    for w in range(3):
        r_wave = 14 + w * 10
        alpha = 200 - w * 40
        arc_bbox = [cx - r_wave, wave_y - r_wave // 2, cx + r_wave, wave_y + r_wave // 2]
        draw.arc(arc_bbox, start=220, end=320, fill=(0, 255, 200, alpha), width=3)

    # 底部文字 "AI"
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("consola.ttf", 28)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "AI", font=font)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw // 2, cy + 58), "AI", fill=(0, 255, 200, 255), font=font)

    # 保存到脚本所在目录
    import os
    out_dir = os.path.dirname(os.path.abspath(__file__))
    png_path = os.path.join(out_dir, "icon.png")
    ico_path = os.path.join(out_dir, "icon.ico")

    img.save(png_path, "PNG")

    # 同时生成 ico（多尺寸）
    sizes = [256, 128, 64, 48, 32, 16]
    icons = []
    for s in sizes:
        resized = img.resize((s, s), Image.LANCZOS)
        icons.append(resized)
    icons[0].save(ico_path, format="ICO", sizes=[(s, s) for s in sizes], append_images=icons[1:])

    print(f"[OK] {ico_path}")
    print(f"[OK] {png_path}")

if __name__ == "__main__":
    create_icon()
