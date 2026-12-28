"""Project canvas settings shared by the editor, AI briefing and export workers."""
import os

SIZES = {'16:9': (1920, 1080), '9:16': (1080, 1920), '4:5': (1080, 1350)}
RATES = (24, 30, 60)
MODES = ('smart', 'fill', 'fit', 'blur')


def options(o):
    shape = o.get('format') or '9:16'
    mode = o.get('framing') or 'smart'
    fps = o.get('fps', 30)
    if shape not in SIZES or mode not in MODES or fps not in RATES:
        raise ValueError('Choose a supported format, framing mode and frame rate.')
    return shape, mode, int(fps)


def environment(o, preview=False):
    shape, mode, fps = options(o)
    return dict(REELFX_CANVAS=shape, REELFX_FRAMING=mode, REELFX_MEDIA_FPS=str(fps),
                REELFX_RENDER_FPS='15' if preview else str(fps))


def brief(o):
    shape, mode, fps = options(o)
    w, h = SIZES[shape]
    return dict(format=shape, width=w, height=h, fps=fps, framing=mode,
                safe_insets_percent=dict(left=6, right=12, top=12, bottom=21) if shape == '9:16'
                else dict(left=5, right=5, top=6, bottom=10))


def instruction(o):
    data = brief(o)
    return (f"Keep the chosen {data['format']} canvas ({data['width']} by {data['height']}, {data['fps']} fps). "
            f"Leave these safe margins in percent for text and icons {data['safe_insets_percent']}. "
            "Compose graphics and animation paths in canvas-relative coordinates. When a reference has another shape, "
            "adapt its layout and motion to this canvas while preserving pacing, type hierarchy and independent layers.")


def verify_export(path, o):
    """Validate the encoded stream, including templates which have their own composition stage."""
    import json
    import subprocess
    from fractions import Fraction
    from .util import run
    shape, _, fps = options(o)
    w, h = SIZES[shape]

    def matches():
        data = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                        'stream=codec_name,width,height,avg_frame_rate', '-of', 'json', path])
        v = json.loads(data)['streams'][0]
        return (v['codec_name'] == 'h264' and (v['width'], v['height']) == (w, h)
                and abs(float(Fraction(v['avg_frame_rate'])) - fps) < .01)

    if matches():
        return
    part = path + '.conform.mp4'
    try:
        run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-map', '0:v:0', '-map', '0:a?',
             '-vf', f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}',
             '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
             '-movflags', '+faststart', part], heavy=True)
        os.replace(part, path)
        if not matches():
            raise ValueError('The encoded video did not match the selected format.')
    finally:
        if os.path.isfile(part):
            os.remove(part)
