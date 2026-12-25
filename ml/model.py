from torch import nn
from torchvision.ops.misc import FrozenBatchNorm2d

from torchvision.models.detection import (
    FasterRCNN_MobileNet_V3_Large_FPN_Weights,
    fasterrcnn_mobilenet_v3_large_fpn,
)
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

def replace_batch_norm(module):
    for name, child in module.named_children():
        if isinstance(child, nn.BatchNorm2d):
            setattr(
                module,
                name,
                FrozenBatchNorm2d(
                    child.num_features,
                    eps=child.eps,
                ),
            )
        else:
            replace_batch_norm(child)


def build_model(pretrained=True, min_size=800, max_size=1333):
    weights = (
        FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT
        if pretrained
        else None
    )

    model = fasterrcnn_mobilenet_v3_large_fpn(
        weights=weights,
        weights_backbone=None,
        rpn_score_thresh=0.0,
        min_size=min_size,
        max_size=max_size,
    )

    if not pretrained:
        replace_batch_norm(model.backbone)

    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(
        in_features,
        num_classes=3,
    )

    return model