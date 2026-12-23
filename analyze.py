"""Extrai sinais de rosto e corpo de um vídeo gravado.

Uso:  python analyze.py caminho/do/video.mp4 [--baseline 10]
Gera em outputs/<nome do vídeo>/: signals.csv, summary.json, timeline.png e annotated.mp4
"""
import argparse
import csv
import json
import os

import cv2
import matplotlib

matplotlib.use('Agg')  # gera o gráfico sem abrir janela
import matplotlib.pyplot as plt
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

from src import signals as sg

ROOT = os.path.dirname(os.path.abspath(__file__))
FACE_MODEL = os.path.join(ROOT, 'models', 'face_landmarker.task')
POSE_MODEL = os.path.join(ROOT, 'models', 'pose_landmarker_lite.task')

# Sinais comparados com o começo do vídeo e a menor variação considerada relevante
COMPARED = {
    'blink_rate': 5.0,     # piscadas por minuto
    'gaze_x': 0.08, 'gaze_y': 0.08,
    'brow_inner_up': 0.05, 'brow_down': 0.05,
    'smile': 0.05, 'frown': 0.05, 'lip_press': 0.05, 'jaw_open': 0.05,
    'head_speed': 5.0,     # graus por segundo
    'shoulder_tilt': 2.0,  # graus
    'hand_speed': 0.2,     # larguras de ombro por segundo
}
POSE_POINTS = {'left_shoulder': 11, 'right_shoulder': 12, 'left_wrist': 15, 'right_wrist': 16}
# Certeza mínima do modelo. Com as mãos fora do quadro ele "adivinha" o punho sobre o braço com até 0,85;
# nos vídeos de teste, punhos realmente visíveis ficaram em 0,94 ou mais.
MIN_VISIBILITY = {'left_shoulder': 0.5, 'right_shoulder': 0.5, 'left_wrist': 0.9, 'right_wrist': 0.9}


def landmarkers():
    for path in (FACE_MODEL, POSE_MODEL):
        if not os.path.isfile(path):
            raise SystemExit(f"Modelo não encontrado: {path}\nRode antes: python download_models.py")
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mp_tasks.BaseOptions(model_asset_path=FACE_MODEL),
        running_mode=vision.RunningMode.VIDEO, num_faces=1,
        output_face_blendshapes=True, output_facial_transformation_matrixes=True))
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=mp_tasks.BaseOptions(model_asset_path=POSE_MODEL),
        running_mode=vision.RunningMode.VIDEO, num_poses=1))
    return face, pose


def extract(video_path):
    """Lê o vídeo e devolve (fps, lista de medidas por quadro, caixas do rosto)."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit(f"Erro ao abrir o vídeo: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    face_model, pose_model = landmarkers()
    rows, boxes = [], []

    with face_model, pose_model:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            height, width = frame.shape[:2]
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            timestamp = int(len(rows) * 1000 / fps)
            face = face_model.detect_for_video(image, timestamp)
            pose = pose_model.detect_for_video(image, timestamp)

            row, box = {}, None
            if face.face_blendshapes:
                row.update(sg.face_signals({c.category_name: c.score for c in face.face_blendshapes[0]}))
                row.update(sg.head_angles(face.facial_transformation_matrixes[0]))
                xs = [p.x * width for p in face.face_landmarks[0]]
                ys = [p.y * height for p in face.face_landmarks[0]]
                box = (int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)))
            if pose.pose_landmarks:
                points = pose.pose_landmarks[0]
                for name, index in POSE_POINTS.items():
                    point = points[index]
                    inside = 0 <= point.x <= 1 and 0 <= point.y <= 1
                    if inside and point.visibility > MIN_VISIBILITY[name]:  # ignora pontos incertos
                        row[name] = (point.x * width, point.y * height)
            rows.append(row)
            boxes.append(box)

    cap.release()
    return fps, rows, boxes


def build_series(fps, rows):
    """Transforma as medidas por quadro em séries numéricas (NaN quando não detectado)."""
    def column(name):
        return np.array([row.get(name, np.nan) for row in rows], dtype=float)

    names = ['blink', 'gaze_x', 'gaze_y', 'head_yaw', 'head_pitch', 'head_roll', *sg.MUSCLES]
    series = {name: column(name) for name in names}

    series['head_speed'] = sg.speed(np.stack([series[n] for n in ('head_yaw', 'head_pitch', 'head_roll')], axis=1), fps)

    tilt = np.full(len(rows), np.nan)
    widths = np.full(len(rows), np.nan)
    for i, row in enumerate(rows):
        if 'left_shoulder' in row and 'right_shoulder' in row:
            tilt[i] = sg.shoulder_tilt(row['left_shoulder'], row['right_shoulder'])
            widths[i] = np.linalg.norm(np.subtract(row['left_shoulder'], row['right_shoulder']))
    series['shoulder_tilt'] = tilt

    wrists = []
    for side in ('left_wrist', 'right_wrist'):
        positions = np.array([row.get(side, (np.nan, np.nan)) for row in rows], dtype=float)
        wrists.append(sg.speed(positions, fps))
    wrists = np.stack(wrists)
    seen = ~np.isnan(wrists).all(axis=0)
    hand = np.full(len(rows), np.nan)
    if seen.any():
        hand[seen] = np.nanmean(wrists[:, seen], axis=0)
    shoulder_width = np.nanmedian(widths) if not np.isnan(widths).all() else np.nan
    series['hand_speed'] = hand / shoulder_width

    # Piscadas por minuto em uma janela móvel
    starts = sg.count_blinks(series['blink'])
    flags = np.zeros(len(rows))
    flags[starts] = 1
    window = max(1, round(fps * 10))
    rate = np.array([flags[max(0, i - window + 1):i + 1].sum() * 60 * fps / min(i + 1, window)
                     for i in range(len(rows))])
    rate[np.isnan(series['blink'])] = np.nan
    series['blink_rate'] = rate
    return series, len(starts)


def smooth(values, window):
    """Média móvel do último segundo, ignorando quadros sem detecção."""
    result = np.full(len(values), np.nan)
    for i in range(len(values)):
        part = values[max(0, i - window + 1):i + 1]
        part = part[~np.isnan(part)]
        if len(part):
            result[i] = part.mean()
    return result


def save_outputs(video_path, out_dir, fps, series, deviations, boxes, baseline_frames, summary):
    os.makedirs(out_dir, exist_ok=True)
    seconds = np.arange(len(boxes)) / fps

    with open(os.path.join(out_dir, 'signals.csv'), 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['second', *series])
        for i, second in enumerate(seconds):
            writer.writerow([f'{second:.3f}', *('' if np.isnan(v[i]) else f'{v[i]:.4f}' for v in series.values())])

    with open(os.path.join(out_dir, 'summary.json'), 'w', encoding='utf-8') as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)

    figure, axes = plt.subplots(len(deviations), 1, figsize=(12, 1.3 * len(deviations)), sharex=True)
    for axis, (name, values) in zip(axes, deviations.items()):
        axis.plot(seconds, values, linewidth=0.9)
        axis.axvspan(0, baseline_frames / fps, color='gray', alpha=0.2)
        axis.axhline(0, color='black', linewidth=0.5)
        axis.set_ylabel(name, rotation=0, ha='right', va='center', fontsize=8)
    axes[0].set_title('Change from the person\'s own baseline (gray area). Not a lie indicator.')
    axes[-1].set_xlabel('seconds')
    figure.tight_layout()
    figure.savefig(os.path.join(out_dir, 'timeline.png'), dpi=110)
    plt.close(figure)

    cap = cv2.VideoCapture(video_path)
    size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    out = cv2.VideoWriter(os.path.join(out_dir, 'annotated.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), fps, size)
    scale = size[1] / 720
    for i, box in enumerate(boxes):
        ret, frame = cap.read()
        if not ret:
            break
        if box:
            cv2.rectangle(frame, box[:2], box[2:], (200, 200, 200), max(1, round(2 * scale)))
        top = sorted(((abs(v[i]), name, v[i]) for name, v in deviations.items() if not np.isnan(v[i])), reverse=True)[:3]
        title = 'BASELINE' if i < baseline_frames else 'Largest changes vs baseline'
        lines = [title] + ([] if i < baseline_frames else [f'{name} {value:+.1f}' for _, name, value in top])
        for n, line in enumerate(lines):
            cv2.putText(frame, line, (round(20 * scale), round((40 + 34 * n) * scale)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8 * scale, (255, 255, 255), max(1, round(2 * scale)), cv2.LINE_AA)
        out.write(frame)
    cap.release()
    out.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('video')
    parser.add_argument('--baseline', type=float, default=10.0,
                        help='segundos iniciais usados como referência da própria pessoa (padrão: 10)')
    args = parser.parse_args()

    fps, rows, boxes = extract(args.video)
    baseline_frames = round(args.baseline * fps)
    if baseline_frames <= 0 or baseline_frames >= len(rows):
        raise SystemExit(f"--baseline precisa ser maior que 0 e menor que a duração do vídeo ({len(rows) / fps:.1f} s).")

    series, blinks = build_series(fps, rows)
    window = max(1, round(fps))
    deviations = {name: sg.deviation_from_baseline(smooth(series[name], window), baseline_frames, minimum)
                  for name, minimum in COMPARED.items()}
    # Sinais nunca detectados (por exemplo, mãos fora do quadro) não entram no gráfico
    deviations = {name: v for name, v in deviations.items() if not np.isnan(v).all()}
    if not deviations:
        raise SystemExit("Nenhum rosto ou corpo detectado no trecho de referência.")

    summary = {
        'video': os.path.basename(args.video),
        'seconds': round(len(rows) / fps, 2),
        'baseline_seconds': args.baseline,
        'frames_with_face_percent': round(100 * sum(box is not None for box in boxes) / len(rows), 1),
        'blinks': blinks,
        'signals_not_detected': [name for name in COMPARED if name not in deviations],
        'warning': 'Behavioral signals only. They do not show whether someone is lying.',
    }
    out_dir = os.path.join(ROOT, 'outputs', os.path.splitext(os.path.basename(args.video))[0])
    save_outputs(args.video, out_dir, fps, series, deviations, boxes, baseline_frames, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Resultados em", out_dir)


if __name__ == '__main__':
    main()
