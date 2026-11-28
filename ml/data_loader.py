def collate_fn(batch):
    """Group images and their detection targets into two parallel lists."""
    images, targets = zip(*batch)
    return list(images), list(targets)