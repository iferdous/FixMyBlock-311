"""Fit the first two low-risk Stage 6 challengers on frozen OpenCLIP features."""

from collections import Counter

import torch
from torch.nn import functional as F

from .datasets import SEED

MIN_VAL_GAIN = 0.05
MIN_TEST_GAIN = 0.10
MIN_TEST_TOP3 = 0.85
MAX_PUBLIC_TOP1_DROP = 0.05


def probe_logits(features, weights):
    return F.linear(features, weights["weight"], weights["bias"])


def fit_probe(
    features: torch.Tensor, labels: torch.Tensor, n_classes: int, *, c: float = 1.0
) -> dict[str, torch.Tensor]:
    """Full-batch multinomial logistic regression with L2 and an unpenalized intercept."""
    weight = torch.zeros(n_classes, features.shape[1], requires_grad=True)
    bias = torch.zeros(n_classes, requires_grad=True)
    optimizer = torch.optim.LBFGS([weight, bias], max_iter=1000, line_search_fn="strong_wolfe")

    def closure():
        optimizer.zero_grad()
        logits = F.linear(features, weight, bias)
        loss = F.cross_entropy(logits, labels) + weight.square().sum() / (2 * c * len(labels))
        loss.backward()
        return loss

    optimizer.step(closure)
    return {"weight": weight.detach(), "bias": bias.detach()}


def clip_logits(features, projection, text, scale):
    return scale * F.normalize(features @ projection, dim=-1) @ text.T


def accuracy_hits(logits: torch.Tensor, labels: torch.Tensor) -> int:
    return int((logits.argmax(dim=1) == labels).sum())


def fit_projection(train, val, original, text, scale, *, epochs=20, batch_size=32, patience=3):
    """A ProLIP-style fit of the final vision projection with a frozen text tower."""
    projection = original.detach().clone().requires_grad_(True)
    optimizer = torch.optim.AdamW([projection], lr=1e-4, weight_decay=0.01)
    rng = torch.Generator().manual_seed(SEED)
    visuals, labels = train
    val_visuals, val_labels = val
    amounts = Counter(labels.tolist())
    # Sample by class without consuming held-out labels. Features stay photometrically fixed.
    weights = torch.tensor([1 / amounts[index] for index in labels.tolist()])
    best_hits = -1
    best = original
    best_epoch = 0
    log = []
    for epoch in range(1, epochs + 1):
        batches = torch.multinomial(weights, len(labels), replacement=True, generator=rng)
        loss_sum = 0.0
        for batch in batches.split(batch_size):
            optimizer.zero_grad()
            logits = clip_logits(visuals[batch], projection, text, scale)
            penalty = 0.1 * (projection - original).square().sum()
            loss = F.cross_entropy(logits, labels[batch]) + penalty
            loss.backward()
            optimizer.step()
            loss_sum += float(loss.detach()) * len(batch)

        with torch.no_grad():
            val_hits = accuracy_hits(clip_logits(val_visuals, projection, text, scale), val_labels)
        log.append(
            {"epoch": epoch, "loss": loss_sum / len(labels), "val_top1": val_hits / len(val_labels)}
        )
        if val_hits > best_hits:
            best_hits = val_hits
            best = projection.detach().clone()
            best_epoch = epoch
        if epoch - best_epoch >= patience:
            break
    return {"projection": best}, log, best_epoch
