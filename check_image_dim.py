from PIL import Image
import sys

try:
    img_path = r"c:\Coding\BOM\expected_page-0001.jpg"
    with Image.open(img_path) as img:
        width, height = img.size
        dpi = img.info.get('dpi', (96, 96))
        print(f"Dimensions: {width}x{height} pixels")
        print(f"DPI: {dpi}")
        
        # Calculate size in inches
        width_in = width / dpi[0]
        height_in = height / dpi[1]
        print(f"Size (in): {width_in:.2f} x {height_in:.2f}")
        
        # Calculate size in mm
        width_mm = width_in * 25.4
        height_mm = height_in * 25.4
        print(f"Size (mm): {width_mm:.2f} x {height_mm:.2f}")
except Exception as e:
    print(f"Error: {e}")
