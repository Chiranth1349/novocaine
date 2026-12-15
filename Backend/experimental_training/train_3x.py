from ultralytics import YOLO
from multiprocessing import freeze_support

def main():

    print("Loading YOLOv8 Nano model...")

    model = YOLO("yolov8n.pt")

    print("Training started...")

    model.train(
        data="dataset/data.yaml",
        epochs=25,
        imgsz=416,
        batch=12,
        device=0,
        workers=2,
        cache=False,
        amp=True,
        project="runs",
        name="drone_nano"
    )

    print("Training complete!")

if __name__ == "__main__":
    freeze_support()
    main()