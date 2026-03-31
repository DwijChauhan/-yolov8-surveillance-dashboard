# Ultralytics YOLO 🚀, GPL-3.0 license

import torch
import cv2
import torch
from numpy import random
from ultralytics.yolo.engine.predictor import BasePredictor
from ultralytics.yolo.engine.results import Results
from ultralytics.yolo.utils import DEFAULT_CFG, ROOT, ops
from ultralytics.yolo.utils.plotting import Annotator
import config
from data_logger import log_detections
import cv2
from ultralytics.yolo.v8.detect.deep_sort_pytorch.utils.parser import get_config
from ultralytics.yolo.v8.detect.deep_sort_pytorch.deep_sort import DeepSort
from collections import deque
import numpy as np
from os import getcwd

palette = (2 ** 11 - 1, 2 ** 15 - 1, 2 ** 20 - 1)
data_deque = {}

deepsort = None

object_counter = {}

object_counter1 = {}

line = [(100, 500), (1050, 500)]

cwd = getcwd()
cfg_deep = get_config()
cfg_deep.merge_from_file(cwd+"/ultralytics/yolo/v8/detect/deep_sort_pytorch/configs/deep_sort.yaml")

def create_deepsort_tracker():
    return DeepSort(
        cfg_deep.DEEPSORT.REID_CKPT,
        max_dist=cfg_deep.DEEPSORT.MAX_DIST,
        min_confidence=cfg_deep.DEEPSORT.MIN_CONFIDENCE,
        nms_max_overlap=cfg_deep.DEEPSORT.NMS_MAX_OVERLAP,
        max_iou_distance=cfg_deep.DEEPSORT.MAX_IOU_DISTANCE,
        max_age=cfg_deep.DEEPSORT.MAX_AGE,
        n_init=cfg_deep.DEEPSORT.N_INIT,
        nn_budget=cfg_deep.DEEPSORT.NN_BUDGET,
        use_cuda=torch.cuda.is_available(),
    )


deepsort = create_deepsort_tracker()


def reset_tracking_state():
    global deepsort

    data_deque.clear()
    object_counter.clear()
    object_counter1.clear()
    deepsort = create_deepsort_tracker()
    config.OBJECT_COUNTER = None
    config.OBJECT_COUNTER1 = None


def _resolve_class_name(names, class_id):
    if isinstance(names, dict):
        return str(names.get(class_id, class_id))
    if isinstance(names, list) and 0 <= class_id < len(names):
        return str(names[class_id])
    return str(class_id)


def _available_class_names(names):
    if isinstance(names, dict):
        return [str(value) for value in names.values()]
    if isinstance(names, list):
        return [str(value) for value in names]
    return []


def _to_list(data):
    if isinstance(data, torch.Tensor):
        return data.cpu().tolist()
    return data.tolist()


def _get_detection_rows(result):
    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return []

    xyxy_values = _to_list(boxes.xyxy.int())
    cls_values = _to_list(boxes.cls.int())
    conf_values = _to_list(boxes.conf)
    detections = []
    for box, cls_idx, conf in zip(xyxy_values, cls_values, conf_values):
        class_id = int(cls_idx)
        detections.append(
            {
                "box": [int(value) for value in box],
                "class_id": class_id,
                "class_name": _resolve_class_name(result.names, class_id),
                "confidence": float(conf),
            }
        )
    return detections


def _point_inside_box(point, box):
    x, y = point
    x1, y1, x2, y2 = box
    return x1 <= x <= x2 and y1 <= y <= y2


def _boxes_overlap(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    return min(ax2, bx2) > max(ax1, bx1) and min(ay2, by2) > max(ay1, by1)


def _get_intrusion_zone(orig_shape):
    height, width = orig_shape
    zone = config.INTRUSION_ZONE
    x1 = int(width * zone["x1_pct"] / 100)
    y1 = int(height * zone["y1_pct"] / 100)
    x2 = int(width * zone["x2_pct"] / 100)
    y2 = int(height * zone["y2_pct"] / 100)
    return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]


def _person_has_helmet(person_box, helmet_detections):
    x1, y1, x2, y2 = person_box
    head_height = max(1, int((y2 - y1) * 0.35))
    head_box = [x1, y1, x2, y1 + head_height]
    for helmet in helmet_detections:
        hx1, hy1, hx2, hy2 = helmet["box"]
        helmet_center = ((hx1 + hx2) // 2, (hy1 + hy2) // 2)
        if _point_inside_box(helmet_center, head_box) or _boxes_overlap(head_box, helmet["box"]):
            return True
    return False


def _update_surveillance_state(result):
    detections = _get_detection_rows(result)
    class_counts = {}
    for detection in detections:
        class_name = detection["class_name"]
        class_counts[class_name] = class_counts.get(class_name, 0) + 1

    analytics = {
        "use_case": config.ACTIVE_USE_CASE,
        "people_count": class_counts.get(config.PERSON_CLASS_NAME, 0),
        "threshold": int(config.PEOPLE_LIMIT_THRESHOLD),
        "total_detections": len(detections),
        "class_counts": class_counts,
        "alert_active": False,
        "message": "Monitoring the current surveillance feed.",
        "zone_hits": 0,
        "violations": 0,
        "support_warning": None,
        "zone": None,
        "alert_boxes": [],
    }

    if config.ACTIVE_USE_CASE == "People Counting with Limit":
        analytics["alert_active"] = analytics["people_count"] > analytics["threshold"]
        if analytics["alert_active"]:
            analytics["message"] = (
                f"Alert: people count {analytics['people_count']} exceeds limit {analytics['threshold']}."
            )
        else:
            analytics["message"] = (
                f"People count {analytics['people_count']} is within the configured limit."
            )

    elif config.ACTIVE_USE_CASE == "Intrusion Detection System":
        zone = _get_intrusion_zone(result.orig_shape)
        hits = []
        for detection in detections:
            x1, y1, x2, y2 = detection["box"]
            center = ((x1 + x2) // 2, (y1 + y2) // 2)
            if _point_inside_box(center, zone):
                hits.append(detection)
        analytics["zone"] = zone
        analytics["zone_hits"] = len(hits)
        analytics["alert_boxes"] = [item["box"] for item in hits]
        analytics["alert_active"] = len(hits) > 0
        if analytics["alert_active"]:
            analytics["message"] = f"Alert: {len(hits)} object(s) entered the restricted zone."
        else:
            analytics["message"] = "Restricted zone is currently clear."

    elif config.ACTIVE_USE_CASE == "Helmet Detection System":
        available_names = {name.lower() for name in _available_class_names(result.names)}
        helmet_aliases = {name.lower() for name in config.HELMET_CLASS_NAMES}
        supported = bool(helmet_aliases & available_names)
        persons = [item for item in detections if item["class_name"].lower() == config.PERSON_CLASS_NAME]
        helmets = [item for item in detections if item["class_name"].lower() in helmet_aliases]
        analytics["people_count"] = len(persons)
        if not supported:
            analytics["support_warning"] = (
                "Helmet detection requires a model with 'helmet' or 'hardhat' class labels."
            )
            analytics["message"] = analytics["support_warning"]
        else:
            violations = [person for person in persons if not _person_has_helmet(person["box"], helmets)]
            analytics["violations"] = len(violations)
            analytics["alert_boxes"] = [item["box"] for item in violations]
            analytics["alert_active"] = len(violations) > 0
            if analytics["alert_active"]:
                analytics["message"] = (
                    f"Alert: {len(violations)} person(s) detected without a helmet."
                )
            else:
                analytics["message"] = "All detected people appear to be wearing helmets."

    config.FRAME_ANALYTICS = analytics
    config.ALERT_STATE = {
        "active": analytics["alert_active"],
        "message": analytics["message"],
        "use_case": analytics["use_case"],
        "people_count": analytics["people_count"],
        "threshold": analytics["threshold"],
        "total_detections": analytics["total_detections"],
        "class_counts": analytics["class_counts"],
        "zone_hits": analytics["zone_hits"],
        "violations": analytics["violations"],
        "support_warning": analytics["support_warning"],
        "zone": analytics["zone"],
        "alert_boxes": analytics["alert_boxes"],
    }

    dashboard = config.DASHBOARD_ANALYTICS or {
        "frames_processed": 0,
        "total_objects_detected": 0,
        "violations_count": 0,
        "object_frequency": {},
        "detection_trend": [],
    }
    dashboard["frames_processed"] += 1
    dashboard["total_objects_detected"] += analytics["total_detections"]
    dashboard["violations_count"] += analytics["violations"]

    object_frequency = dashboard.setdefault("object_frequency", {})
    for class_name, count in analytics["class_counts"].items():
        object_frequency[class_name] = object_frequency.get(class_name, 0) + count

    trend = dashboard.setdefault("detection_trend", [])
    trend.append(
        {
            "frame": dashboard["frames_processed"],
            "detections": analytics["total_detections"],
            "violations": analytics["violations"],
        }
    )
    dashboard["detection_trend"] = trend[-config.MAX_ANALYTICS_HISTORY:]
    config.DASHBOARD_ANALYTICS = dashboard
##########################################################################################
def xyxy_to_xywh(xyxy):
    """" Calculates the relative bounding box from absolute pixel values. """
    x_c = (xyxy[..., 0] + xyxy[..., 2]) / 2  # x center
    y_c = (xyxy[..., 1] + xyxy[..., 3]) / 2  # y center
    w = xyxy[..., 2] - xyxy[..., 0]  # width
    h = xyxy[..., 3] - xyxy[..., 1]  # height
    return x_c, y_c, w, h

def xyxy_to_tlwh(bbox_xyxy):
    tlwh_bboxs = []
    for i, box in enumerate(bbox_xyxy):
        x1, y1, x2, y2 = [int(i) for i in box]
        top = x1
        left = y1
        w = int(x2 - x1)
        h = int(y2 - y1)
        tlwh_obj = [top, left, w, h]
        tlwh_bboxs.append(tlwh_obj)
    return tlwh_bboxs

def compute_color_for_labels(label):
    """
    Simple function that adds fixed color depending on the class
    """
    if label == 0: #person
        color = (85,45,255)
    elif label == 2: # Car
        color = (222,82,175)
    elif label == 3:  # Motobike
        color = (0, 204, 255)
    elif label == 5:  # Bus
        color = (0, 149, 255)
    else:
        color = [int((p * (label ** 2 - label + 1)) % 255) for p in palette]
    return tuple(color)

def draw_border(img, pt1, pt2, color, thickness, r, d):
    x1,y1 = pt1
    x2,y2 = pt2
    # Top left
    cv2.line(img, (x1 + r, y1), (x1 + r + d, y1), color, thickness)
    cv2.line(img, (x1, y1 + r), (x1, y1 + r + d), color, thickness)
    cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, color, thickness)
    # Top right
    cv2.line(img, (x2 - r, y1), (x2 - r - d, y1), color, thickness)
    cv2.line(img, (x2, y1 + r), (x2, y1 + r + d), color, thickness)
    cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, color, thickness)
    # Bottom left
    cv2.line(img, (x1 + r, y2), (x1 + r + d, y2), color, thickness)
    cv2.line(img, (x1, y2 - r), (x1, y2 - r - d), color, thickness)
    cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, color, thickness)
    # Bottom right
    cv2.line(img, (x2 - r, y2), (x2 - r - d, y2), color, thickness)
    cv2.line(img, (x2, y2 - r), (x2, y2 - r - d), color, thickness)
    cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, color, thickness)

    cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1, cv2.LINE_AA)
    cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r - d), color, -1, cv2.LINE_AA)
    
    cv2.circle(img, (x1 +r, y1+r), 2, color, 12)
    cv2.circle(img, (x2 -r, y1+r), 2, color, 12)
    cv2.circle(img, (x1 +r, y2-r), 2, color, 12)
    cv2.circle(img, (x2 -r, y2-r), 2, color, 12)
    
    return img

def UI_box(x, img, color=None, label=None, line_thickness=None):
    # Plots one bounding box on image img
    tl = line_thickness or round(0.002 * (img.shape[0] + img.shape[1]) / 2) + 1  # line/font thickness
    color = color or [random.randint(0, 255) for _ in range(3)]
    c1, c2 = (int(x[0]), int(x[1])), (int(x[2]), int(x[3]))
    cv2.rectangle(img, c1, c2, color, thickness=tl, lineType=cv2.LINE_AA)
    if label:
        tf = max(tl - 1, 1)  # font thickness
        t_size = cv2.getTextSize(label, 0, fontScale=tl / 3, thickness=tf)[0]

        img = draw_border(img, (c1[0], c1[1] - t_size[1] -3), (c1[0] + t_size[0], c1[1]+3), color, 1, 8, 2)

        cv2.putText(img, label, (c1[0], c1[1] - 2), 0, tl / 3, [225, 255, 255], thickness=tf, lineType=cv2.LINE_AA)


def intersect(A,B,C,D):
    return ccw(A,C,D) != ccw(B,C,D) and ccw(A,B,C) != ccw(A,B,D)

def ccw(A,B,C):
    return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])


def get_direction(point1, point2):
    direction_str = ""

    # calculate y axis direction
    if point1[1] > point2[1]:
        direction_str += "South"
    elif point1[1] < point2[1]:
        direction_str += "North"
    else:
        direction_str += ""

    # calculate x axis direction
    if point1[0] > point2[0]:
        direction_str += "East"
    elif point1[0] < point2[0]:
        direction_str += "West"
    else:
        direction_str += ""

    return direction_str
def draw_boxes(img, bbox, names, object_id, identities=None, offset=(0, 0)):
    cv2.line(img, line[0], line[1], (46,162,112), 3)
    height, width, _ = img.shape
    # remove tracked point from buffer if object is lost
    for key in list(data_deque):
      if key not in identities:
        data_deque.pop(key)

    for i, box in enumerate(bbox):
        x1, y1, x2, y2 = [int(i) for i in box]
        x1 += offset[0]
        x2 += offset[0]
        y1 += offset[1]
        y2 += offset[1]

        # code to find center of bottom edge
        center = (int((x2+x1)/ 2), int((y2+y2)/2))

        # get ID of object
        id = int(identities[i]) if identities is not None else 0

        # create new buffer for new object
        if id not in data_deque:  
          data_deque[id] = deque(maxlen= 64)
        color = compute_color_for_labels(object_id[i])
        obj_name = names[object_id[i]]
        label = '{}{:d}'.format("", id) + ":"+ '%s' % (obj_name)

        # add center to buffer
        data_deque[id].appendleft(center)
        if len(data_deque[id]) >= 2:
          direction = get_direction(data_deque[id][0], data_deque[id][1])
          if intersect(data_deque[id][0], data_deque[id][1], line[0], line[1]):
              cv2.line(img, line[0], line[1], (255, 255, 255), 3)
              if "South" in direction:
                if obj_name not in object_counter:
                    object_counter[obj_name] = 1
                else:
                    object_counter[obj_name] += 1
              if "North" in direction:
                if obj_name not in object_counter1:
                    object_counter1[obj_name] = 1
                else:
                    object_counter1[obj_name] += 1
        UI_box(box, img, label=label, color=color, line_thickness=2)
        # draw trail
        for i in range(1, len(data_deque[id])):
            # check if on buffer value is none
            if data_deque[id][i - 1] is None or data_deque[id][i] is None:
                continue
            # generate dynamic thickness of trails
            thickness = int(np.sqrt(64 / float(i + i)) * 1.5)
            # draw trails
            cv2.line(img, data_deque[id][i - 1], data_deque[id][i], color, thickness)

    #4. Display Count in top right corner
        for idx, (key, value) in enumerate(object_counter1.items()):
            cnt_str = str(key) + ":" +str(value)
            cv2.line(img, (width - 500,25), (width,25), [85,45,255], 40)
            cv2.putText(img, f'Number of Vehicles Entering', (width - 500, 35), 0, 1, [225, 255, 255], thickness=2, lineType=cv2.LINE_AA)
            cv2.line(img, (width - 150, 65 + (idx*40)), (width, 65 + (idx*40)), [85, 45, 255], 30)
            cv2.putText(img, cnt_str, (width - 150, 75 + (idx*40)), 0, 1, [255, 255, 255], thickness = 2, lineType = cv2.LINE_AA)

        for idx, (key, value) in enumerate(object_counter.items()):
            cnt_str1 = str(key) + ":" +str(value)
            cv2.line(img, (20,25), (500,25), [85,45,255], 40)
            cv2.putText(img, f'Numbers of Vehicles Leaving', (11, 35), 0, 1, [225, 255, 255], thickness=2, lineType=cv2.LINE_AA)    
            cv2.line(img, (20,65+ (idx*40)), (127,65+ (idx*40)), [85,45,255], 30)
            cv2.putText(img, cnt_str1, (11, 75+ (idx*40)), 0, 1, [225, 255, 255], thickness=2, lineType=cv2.LINE_AA)
    
    config.OBJECT_COUNTER = object_counter
    config.OBJECT_COUNTER1 = object_counter1

    return img

class DetectionPredictor(BasePredictor):

    def get_annotator(self, img):
        return Annotator(img, line_width=self.args.line_width, example=str(self.model.names))

    def postprocess(self, preds, img, orig_img):
        preds = ops.non_max_suppression(preds,
                                        self.args.conf,
                                        self.args.iou,
                                        agnostic=self.args.agnostic_nms,
                                        max_det=self.args.max_det)

        results = []
        for i, pred in enumerate(preds):
            orig_img = orig_img[i] if isinstance(orig_img, list) else orig_img
            if not isinstance(orig_img, torch.Tensor):
                pred[:, :4] = ops.scale_boxes(img.shape[2:], pred[:, :4], orig_img.shape)
            path = self.batch[0]
            img_path = path[i] if isinstance(path, list) else path
            result = Results(orig_img=orig_img, path=img_path, names=self.model.names, boxes=pred)
            results.append(result)
        return results
    
    def write_results(self, idx, results, batch):
        """Write inference results to a file or directory."""
        p, im, im0 = batch
        log_string = ''
        all_outputs = []
        if len(im.shape) == 3:
            im = im[None]  # expand for batch dim
        self.seen += 1
        im0 = im0.copy()
        if self.source_type.webcam or self.source_type.from_img:  # batch_size >= 1
            log_string += f'{idx}: '
            frame = self.dataset.count
        else:
            frame = getattr(self.dataset, 'frame', 0)
        self.data_path = p
        self.txt_path = str(self.save_dir / 'labels' / p.stem) + ('' if self.dataset.mode == 'image' else f'_{frame}')
        log_string += '%gx%g ' % im.shape[2:]  # print string
        result = results[idx]
        detection_rows = _get_detection_rows(result)
        log_string += result.verbose()

        if self.args.save or self.args.show:  # Add bbox to image
            plot_args = dict(line_width=self.args.line_width,
                             boxes=self.args.boxes,
                             conf=self.args.show_conf,
                             labels=self.args.show_labels)
            if not self.args.retina_masks:
                plot_args['im_gpu'] = im[idx]
            self.plotted_img = result.plot(**plot_args)
        self.annotator = self.get_annotator(im0)

        all_outputs.append(result)

        if len(result) == 0:
            return log_string
        for c in result.boxes.cls.unique():
            n = (result.boxes.cls == c).sum()  # detections per class
            log_string += f"{n} {self.model.names[int(c)]}{'s' * (n > 1)}, "
                
        # Write
        if self.args.save_txt:
            result.save_txt(f'{self.txt_path}.txt', save_conf=self.args.save_conf)
        if self.args.save_crop:
            result.save_crop(save_dir=self.save_dir / 'crops', file_name=self.data_path.stem)

        xywh_bboxs = []
        confs = []
        oids = []
        outputs = []
        for r in result:
            x_c, y_c, bbox_w, bbox_h = xyxy_to_xywh(r.boxes.xyxy)
            xywh_obj = [x_c, y_c, bbox_w, bbox_h]
            xywh_bboxs.append(xywh_obj)
            confs.append([r.boxes.conf.item()])
            oids.append(int(r.boxes.cls))
        xywhs = torch.Tensor(xywh_bboxs)
        confss = torch.Tensor(confs)
          
        outputs = deepsort.update(xywhs, confss, oids, im0)
        if len(outputs) > 0:
            bbox_xyxy = outputs[:, :4]
            identities = outputs[:, -2]
            object_id = outputs[:, -1]
            
            draw_boxes(im0, bbox_xyxy, self.model.names, object_id,identities)

        log_detections(
            detection_rows,
            tracked_outputs=outputs.tolist() if len(outputs) > 0 else None,
            use_case=config.ACTIVE_USE_CASE,
        )

        return log_string


def predict(cfg=DEFAULT_CFG, use_python=False):
    """Runs YOLO model inference on input image(s)."""
    model = cfg.model or 'yolov8n.pt'
    source = cfg.source if cfg.source is not None else ROOT / 'assets' if (ROOT / 'assets').exists() \
        else 'https://ultralytics.com/images/bus.jpg'

    args = dict(model=model, source=source)
    if use_python:
        from ultralytics import YOLO
        YOLO(model)(**args)
    else:
        predictor = DetectionPredictor(overrides=args)
        predictor.predict_cli()


if __name__ == "__main__":
    predict()
