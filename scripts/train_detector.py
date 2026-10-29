from pathlib import Path
import sys, argparse, json, time, shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gripper_cv.model import choose_device


def main():
    from ultralytics import YOLO

    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--model", default="yolo11n.pt")
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--size", type=int, default=768)
    p.add_argument("--device", default="auto")
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--resume", type=Path)
    p.add_argument("--no-pretrained", action="store_true")
    p.add_argument("--backup-dir", type=Path)
    p.add_argument("--lr", type=float)
    p.add_argument("--patience", type=int, default=20)
    a = p.parse_args()
    device = choose_device(a.device)
    dev = "0" if device.type == "cuda" else str(device)
    a.output.mkdir(parents=True, exist_ok=True)
    times = []
    clock = [0.0]
    model = YOLO(str(a.resume) if a.resume else a.model)

    def begin(trainer):
        clock[0] = time.perf_counter()

    def end(trainer):
        times.append(time.perf_counter() - clock[0])
        (a.output / "epoch_timing.json").write_text(
            json.dumps(
                {
                    "device": str(device),
                    "epoch_seconds": times,
                    "projected_100_epoch_minutes": sorted(times[1:] or times)[
                        len(times[1:] or times) // 2
                    ]
                    * 100
                    / 60,
                    "note": "Projection for this exact image count, size, batch and device; excludes setup/downloads.",
                },
                indent=2,
            )
        )

    def backup(trainer, force=False):
        if a.backup_dir and (
            force or (trainer.epoch + 1) % 5 == 0 or trainer.epoch + 1 == a.epochs
        ):
            a.backup_dir.mkdir(parents=True, exist_ok=True)
            for path in [trainer.last, trainer.best]:
                if Path(path).is_file():
                    shutil.copy2(path, a.backup_dir / Path(path).name)

    model.add_callback("on_model_save", backup)
    model.add_callback("on_train_end", lambda trainer: backup(trainer, True))
    model.add_callback("on_train_epoch_start", begin)
    model.add_callback("on_fit_epoch_end", end)
    learning_rate_options = (
        {"lr0": a.lr, "optimizer": "AdamW", "warmup_bias_lr": 0.0} if a.lr is not None else {}
    )
    model.train(
        data=str(a.data.resolve()),
        epochs=a.epochs,
        batch=a.batch,
        imgsz=a.size,
        device=dev,
        workers=a.workers,
        seed=a.seed,
        project=str(a.output.parent.resolve()),
        name=a.output.name,
        exist_ok=True,
        patience=a.patience,
        pretrained=not a.no_pretrained,
        resume=bool(a.resume),
        amp=device.type == "cuda",
        plots=True,
        save=True,
        save_period=10,
        mosaic=0.5,
        mixup=0.0,
        close_mosaic=10,
        **learning_rate_options,
    )


if __name__ == "__main__":
    main()
