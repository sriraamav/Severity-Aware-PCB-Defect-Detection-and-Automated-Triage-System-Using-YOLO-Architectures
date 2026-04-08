import os
import cv2

label_dir = "dataset_1\PCBData_YOLO\labels"
image_dir = "dataset_1\PCBData_YOLO\images"

for split in ["train", "val"]:
    lbl_path = os.path.join(label_dir, split)
    img_path = os.path.join(image_dir, split)
    
    for file in os.listdir(lbl_path):
        if not file.endswith(".txt"):
            continue
        
        label_file = os.path.join(lbl_path, file)
        image_file = os.path.join(img_path, file.replace(".txt", ".jpg"))
        
        if not os.path.exists(image_file):
            print(f"Missing image for {file}")
            continue
        
        # Read image to get dimensions
        img = cv2.imread(image_file)
        h, w = img.shape[:2]
        
        new_lines = []
        
        with open(label_file, "r") as f:
            lines = f.readlines()
        
        for line in lines:
            parts = line.strip().split()
            
            if len(parts) != 5:
                continue
            
            x_min, y_min, x_max, y_max, cls = map(float, parts)
            
            # Convert to YOLO format
            x_center = (x_min + x_max) / 2 / w
            y_center = (y_min + y_max) / 2 / h
            width = (x_max - x_min) / w
            height = (y_max - y_min) / h
            
            cls = int(cls) - 1  # IMPORTANT: convert 1–6 → 0–5
            
            new_lines.append(f"{cls} {x_center} {y_center} {width} {height}")
        
        # Overwrite file
        with open(label_file, "w") as f:
            f.write("\n".join(new_lines))

print("Label conversion complete!")