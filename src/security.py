from ultralytics import YOLO
from pathlib import Path
import shutil

BASE_DIR = Path(r"D:\DivineSphere")

DATASET = BASE_DIR / "dataset" / "data.yaml"
BASE_MODEL = BASE_DIR / "yolo11n.pt"

if not DATASET.exists():
    print("ERROR: data.yaml nahi mila:")
    print(DATASET)
    raise SystemExit(1)

if not BASE_MODEL.exists():
    print("ERROR: yolo11n.pt nahi mila.")
    print("Pehle yolo11n.pt download karo.")
    raise SystemExit(1)

print("Loading YOLO model...")
model = YOLO(str(BASE_MODEL))

print("Starting security model training...")

model.train(
    data=str(DATASET),
    epochs=50,
    imgsz=640,
    batch=8,
    device="cpu",
    project=str(BASE_DIR / "runs"),
    name="security",
    workers=2,
    cache=False
)

best_model = (
    BASE_DIR
    / "runs"
    / "security"
    / "weights"
    / "best.pt"
)

if best_model.exists():

    output = BASE_DIR / "security.pt"

    shutil.copy2(best_model, output)

    print()
    print("======================================")
    print(" SECURITY MODEL CREATED")
    print("======================================")
    print(output)

else:

    print()
    print("ERROR: best.pt nahi mila.")
    print("Training output check karo:")
    print(BASE_DIR / "runs" / "security")