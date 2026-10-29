from pathlib import Path
import sys, argparse, json, time, random, platform, shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np, torch
from torch.utils.data import DataLoader
from gripper_cv.data import PadCropDataset
from gripper_cv.model import build_model, segmentation_loss, choose_device
from gripper_cv.metrics import counts, scores
from gripper_cv.checkpoints import load_checkpoint


def sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps":
        torch.mps.synchronize()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--size", type=int, default=256)
    p.add_argument("--device", default="auto")
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--patience", type=int, default=20)
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--limit", type=int)
    p.add_argument("--no-pretrained", action="store_true")
    start_weights = p.add_mutually_exclusive_group()
    start_weights.add_argument("--resume", type=Path)
    start_weights.add_argument("--init-checkpoint", type=Path)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--val-split", default="val_synthetic")
    p.add_argument("--selection-metric", choices=["mean_dice", "contact_dice"], default="mean_dice")
    p.add_argument("--backup-dir", type=Path)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    torch.set_num_threads(a.threads)
    device = choose_device(a.device)
    train = PadCropDataset(
        a.dataset, "train", a.size, True, include_hardware=True, limit=a.limit
    )
    val = PadCropDataset(
        a.dataset, a.val_split, a.size, False, include_hardware=True, limit=a.limit
    )
    loaders = [
        DataLoader(
            d,
            batch_size=a.batch,
            shuffle=i == 0,
            num_workers=a.workers,
            pin_memory=device.type == "cuda",
        )
        for i, d in enumerate([train, val])
    ]
    model = build_model(
        pretrained=not a.no_pretrained and not a.resume and not a.init_checkpoint
    ).to(device)
    if a.init_checkpoint:
        ck = load_checkpoint(a.init_checkpoint, device)
        model.load_state_dict(ck["model"])
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
    best = -1.0
    bad = 0
    start = 0
    history = []
    if a.resume:
        ck = load_checkpoint(a.resume, device)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["optimizer"])
        if ck.get("config", {}).get("selection_metric", "mean_dice") != a.selection_metric:
            raise ValueError("Resume must use the same checkpoint-selection metric")
        start = ck["epoch"]
        best = ck["best"]
        bad = ck.get("bad_epochs", 0)
        history = ck.get("history", [])
    config = {
        **vars(a),
        "device_used": str(device),
        "torch": torch.__version__,
        "platform": platform.platform(),
        "training_crops": len(train),
        "validation_crops": len(val),
    }
    config = json.loads(json.dumps(config, default=str))
    (a.output / "config.json").write_text(json.dumps(config, default=str, indent=2))
    for epoch in range(start, a.epochs):
        sync(device)
        t0 = time.perf_counter()
        model.train()
        train_loss = 0.0
        train_n = 0
        for x, y in loaders[0]:
            x = x.to(device)
            y = y.to(device)
            opt.zero_grad(set_to_none=True)
            logits = model(x)
            loss = segmentation_loss(logits, y)
            loss.backward()
            opt.step()
            train_loss += loss.item() * len(x)
            train_n += len(x)
        model.eval()
        val_loss = 0.0
        val_n = 0
        component = np.zeros(3, np.int64)
        contact = np.zeros(3, np.int64)
        raw_contact = np.zeros(3, np.int64)
        empty_contact = 0
        empty_with_prediction = 0
        leak = 0
        pred_contact = 0
        with torch.inference_mode():
            for x, y in loaders[1]:
                logits = model(x.to(device))
                val_loss += segmentation_loss(logits, y.to(device)).item() * len(x)
                val_n += len(x)
                pr = logits.sigmoid().cpu().numpy() >= 0.5
                gt = y.numpy().astype(bool)
                component += counts(pr[:, 0], gt[:, 0])
                raw_contact += counts(pr[:, 1], gt[:, 1])
                clipped = pr[:, 1] & pr[:, 0]
                contact += counts(clipped, gt[:, 1])
                leak += int((pr[:, 1] & ~pr[:, 0]).sum())
                pred_contact += int(pr[:, 1].sum())
                for k in range(len(x)):
                    if not gt[k, 1].any():
                        empty_contact += 1
                        empty_with_prediction += bool(clipped[k].any())
        sync(device)
        duration = time.perf_counter() - t0
        cs = scores(contact)
        bs = scores(component)
        value = cs["dice"] if a.selection_metric == "contact_dice" else np.mean([v for v in [cs["dice"], bs["dice"]] if v is not None])
        if value is None:
            raise ValueError("No validation contact pixels for checkpoint selection")
        improved = value > best
        if improved:
            best = float(value)
            bad = 0
        else:
            bad += 1
        row = {
            "epoch": epoch + 1,
            "seconds": duration,
            "train_loss": train_loss / train_n,
            "val_loss": val_loss / val_n,
            "component": bs,
            "contact_clipped": cs,
            "contact_raw": scores(raw_contact),
            "raw_contact_outside_body_fraction": (
                leak / pred_contact if pred_contact else 0.0
            ),
            "empty_contact_crops": empty_contact,
            "empty_contact_crops_with_prediction": empty_with_prediction,
        }
        history.append(row)
        checkpoint = {
            "model": model.state_dict(),
            "optimizer": opt.state_dict(),
            "epoch": epoch + 1,
            "best": best,
            "bad_epochs": bad,
            "config": config,
            "history": history,
        }
        torch.save(checkpoint, a.output / "last.pt")
        if improved:
            torch.save(
                {
                    "model": model.state_dict(),
                    "config": config,
                    "epoch": epoch + 1,
                    "best": best,
                },
                a.output / "best.pt",
            )
        if a.backup_dir and (
            (epoch + 1) % 5 == 0 or epoch + 1 == a.epochs or bad >= a.patience
        ):
            a.backup_dir.mkdir(parents=True, exist_ok=True)
            for name in ["last.pt", "best.pt"]:
                shutil.copy2(a.output / name, a.backup_dir / name)
        (a.output / "history.json").write_text(json.dumps(history, indent=2))
        print(json.dumps(row), flush=True)
        if bad >= a.patience:
            break
    timings = [r["seconds"] for r in history[1:]] or [r["seconds"] for r in history]
    (a.output / "timing.json").write_text(
        json.dumps(
            {
                "device": str(device),
                "epochs_completed": len(history),
                "median_epoch_seconds_excluding_first": float(np.median(timings)),
                "projected_100_epoch_minutes": float(np.median(timings) * 100 / 60),
                "note": "Projection, not a measured full run; same crop count, batch and hardware only. Excludes setup/downloads.",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
