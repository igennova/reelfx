"""Body pose track for the X-ray effect. Runs under the optional pose venv (Python 3.12 + mediapipe):

    ~/.reelfx/pose/bin/python reelfx/pose_track.py CAM.mp4 OUT.json [fps]

Writes {"fps": f, "frames": [[ [x, y, visibility] * 33 ] | null, ...]} with x, y as 0..1 fractions of the frame.
Landmark order is MediaPipe Pose (0 nose, 7/8 ears, 11/12 shoulders, 13/14 elbows, 15/16 wrists, 23/24 hips...)."""
import json, os, subprocess, sys
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision
import mediapipe as mp

MODEL = os.path.expanduser(os.environ.get('REELFX_POSE_MODEL', '~/.reelfx/pose_landmarker_lite.task'))


def main(cam, out, fps=15):
    probe = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                       '-of', 'json', cam], capture_output=True, text=True).stdout)['streams'][0]
    W, H = probe['width'], probe['height']
    w = 384; h = int(round(H * w / W / 2)) * 2
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', cam, '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    opts = vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL), running_mode=vision.RunningMode.VIDEO,
                                        num_poses=1, min_pose_detection_confidence=0.4, min_tracking_confidence=0.4)
    frames = []
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        i = 0
        while True:
            buf = p.stdout.read(w * h * 3)
            if len(buf) < w * h * 3:
                break
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy())
            r = lm.detect_for_video(img, int(i * 1000 / fps))
            if r.pose_landmarks:
                frames.append([[round(q.x, 4), round(q.y, 4), round(q.visibility, 2)] for q in r.pose_landmarks[0]])
            else:
                frames.append(None)
            i += 1
    json.dump(dict(fps=fps, frames=frames), open(out, 'w'))
    print(f'pose: {sum(f is not None for f in frames)}/{len(frames)} frames tracked')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 15)
