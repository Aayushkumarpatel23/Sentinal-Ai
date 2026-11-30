# AI & ML Models Documentation

SENTINEL AI uses real neural inference across four specialized models stored locally in `models/`. GPU acceleration (`cuda:0`) is used automatically when PyTorch CUDA is available, falling back cleanly to CPU (`cpu` / `CPUExecutionProvider`).

| Module | Weight File | Source | Status | Supported Classes / Output |
|---|---|---|---|---|
| **Object Detection & ByteTrack** | `models/yolov8n.pt` | Ultralytics YOLOv8n | **Pretrained** | 80 COCO classes (`person`, `car`, `backpack`, `handbag`, `cell phone`, etc.) + persistent ByteTrack IDs |
| **Dedicated Weapon Detection** | `models/weapon_yolov8n.pt` | HuggingFace `Subh775/Threat-Detection-YOLOv8n` (`weights/best.pt`) | **Pretrained (Custom Fine-Tuned)** | `{0: 'Gun', 1: 'explosion', 2: 'grenade', 3: 'knife'}` |
| **Pose Estimation** | `models/yolov8n-pose.pt` | Ultralytics YOLOv8n-pose | **Pretrained** | 17 COCO human body keypoints per detected person (used for fall angle & limb velocity analysis) |
| **Face Recognition** | `models/insightface/models/buffalo_sc` | InsightFace `buffalo_sc` (RetinaFace + ArcFace) | **Pretrained** | Face bounding boxes, detection score, and L2-normalized 512-D facial embeddings |

## Notes on Custom Training & Limitations
- **Weapon Classes**: Only the four classes present in `weapon_yolov8n.pt` (`Gun`, `knife`, `grenade`, `explosion`) are claimed and detected by the weapon module. To add additional weapon classes (e.g., `bat`, `machete`), fine-tune YOLOv8 on a labeled dataset and point `YOLO_WEAPON_MODEL` in `.env` to your updated `best.pt`.
- **Activity Heuristics**: Fall detection, fighting/aggression, loitering, rapid running, crowd formation, and repeated zone entry combine pretrained YOLOv8-pose keypoints and ByteTrack trajectories with configurable thresholds in **AI Detection**.
