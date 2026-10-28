import torch
import torch.nn.functional as F


def build_model(pretrained=True):
    import segmentation_models_pytorch as smp

    model = smp.Unet(
        encoder_name="resnet18",
        encoder_weights=None,
        in_channels=3,
        classes=2,
        activation=None,
    )
    if pretrained:
        # Same ImageNet ResNet-18 encoder, using the official Torchvision checkpoint.
        from torchvision.models import resnet18, ResNet18_Weights

        state = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1).state_dict()
        state.pop("fc.weight")
        state.pop("fc.bias")
        model.encoder.load_state_dict(state, strict=True)
    return model


def segmentation_loss(logits, target, containment_weight=0.1):
    # Each channel is independent: contact pixels are also component pixels.
    bce = F.binary_cross_entropy_with_logits(logits, target)
    p = logits.sigmoid()
    dims = (-2, -1)
    intersection = (p * target).sum(dims)
    denom = p.sum(dims) + target.sum(dims)
    present = target.sum(dims) > 0
    dice = (2 * intersection + 1e-6) / (denom + 1e-6)
    dl = (1 - dice)[present].mean() if present.any() else logits.sum() * 0
    containment = F.relu(p[:, 1] - p[:, 0]).mean()
    return bce + dl + containment_weight * containment


def choose_device(name="auto"):
    if name == "auto":
        name = (
            "cuda"
            if torch.cuda.is_available()
            else ("mps" if torch.backends.mps.is_available() else "cpu")
        )
    if name == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")
    if name == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS is not available")
    return torch.device(name)
