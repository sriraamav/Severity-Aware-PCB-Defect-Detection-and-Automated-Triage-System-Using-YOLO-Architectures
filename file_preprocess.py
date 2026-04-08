import os
import shutil
import random
from glob import glob

input_dir = r"dataset_1\PCBData"          
output_dir = r"dataset_1\PCBData_YOLO"

# Create folders
for split in ["train", "val"]:
    os.makedirs(f"{output_dir}/images/{split}", exist_ok=True)
    os.makedirs(f"{output_dir}/labels/{split}", exist_ok=True)

pairs = []

# Find all test images
test_images = glob(input_dir + "/**/*_test.jpg", recursive=True)

for img_path in test_images:
    base_name = os.path.basename(img_path).replace("_test.jpg", "")
    
    label_path = os.path.join(os.path.dirname(img_path), base_name + ".txt")
    
    if os.path.exists(label_path):
        pairs.append((img_path, label_path))

print(f"Total pairs found: {len(pairs)}")

# Shuffle and split
random.shuffle(pairs)
split_idx = int(0.8 * len(pairs))

train_pairs = pairs[:split_idx]
val_pairs = pairs[split_idx:]

def copy_data(pairs, split):
    for img_path, label_path in pairs:
        base_name = os.path.basename(img_path).replace("_test.jpg", "")
        
        new_img_name = base_name + "_test.jpg"
        new_label_name = base_name + "_test.txt"
        
        shutil.copy(img_path, f"{output_dir}/images/{split}/{new_img_name}")
        shutil.copy(label_path, f"{output_dir}/labels/{split}/{new_label_name}")

copy_data(train_pairs, "train")
copy_data(val_pairs, "val")

print("Conversion complete!")