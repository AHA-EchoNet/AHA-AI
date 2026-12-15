"""Opt-in initialization, not a trained long-context checkpoint."""


def positions(size, target):
    if size != 128 or target != 256:
        raise ValueError("expected 128 to 256")
    return list(range(size)) * 2


def extend(model):
    import torch
    old = model.position
    ids = positions(model.config["block"], 256)
    if old.num_embeddings != 128:
        raise ValueError("position size")
    weights = old.weight.detach()[ids].clone()
    model.position = torch.nn.Embedding.from_pretrained(weights, freeze=False)
    model.config = dict(model.config, block=len(ids))
    return model
